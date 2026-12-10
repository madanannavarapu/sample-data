# Fix D — Option 1 token ownership + W3/W4 protections (PROPOSAL — not applied)

**Decision recorded:** the **orchestrator owns** Shopify tokens; the **engine consumes** them.
**State:** proposal only. No file on the server has been changed. Every diff below is against the current VPS source.

---

## Why each change exists

| # | Change | Trigger |
|---|---|---|
| **P1** | Delete the backend's legacy OAuth callback pair | It is the **W3** writer that replaces `metadata` wholesale (losing `scope`) and overwrites tokens. It has **never been called** — 0 hits in 219,948 lines of nginx history, and neither frontend references it. The orchestrator owns the install flow now. **Deletion, not a patch.** |
| **P2** | Authenticate + harden the token-delivery endpoint | `POST /webhooks/shopify/register-webhooks` has **no auth at all** (no `Depends`, no shared secret, no HMAC) and is reachable at `https://niadat.com/api/webhooks/shopify/register-webhooks` and `…/webhooks/shopify/register-webhooks`. Anyone can overwrite the engine's stored Shopify credentials and trigger outbound Shopify calls with an attacker-supplied token. Option 1 makes this endpoint the credential channel, so it must be authenticated, org/shop-bound, and metadata-preserving. |
| **P3** | Orchestrator delivers refreshed tokens to the engine | The orchestrator owns the tokens but never tells the engine after a refresh — the engine's copy goes stale within 6 h. This is the actual desync. |
| **P4** | Auth failure must be explicit, never "0 results" | `_graphql` returns `None` on 401; `list_webhooks` maps that to `[]`; `register_webhooks` maps it to `[]`. The result is `HTTP 200 {"registered":0,"total":0}` on a hard auth failure — exactly the "empty response treated as success" the brief forbids. |
| **P5** | Remove the engine's 6 h cron | Last step. Two refreshers on one app+shop guarantees one of them 401s forever. |

---

## P1 — delete the dead legacy OAuth callback (W3)

`backend/routers/webhooks.py` — remove `shopify_authorize` (l.112-123) and `shopify_callback` (l.125-229).
Evidence it is dead: `GET /api/webhooks/shopify/oauth*` → **0 hits** in the full nginx log; no reference in
`compliance-ui/src` or the orchestrator frontend; the orchestrator performs the exchange itself in
`server/routes/auth.ts`.

```diff
--- a/backend/routers/webhooks.py
+++ b/backend/routers/webhooks.py
@@ -108,124 +108,6 @@
-# Platform-specific endpoints (for OAuth callbacks, etc.)
-
-@router.get("/shopify/authorize")
-def shopify_authorize(shop: str = "compliance-engine-test-store"):
-    if not config.shopify_client_id:
-        raise HTTPException(status_code=500, detail="Shopify client ID not configured")
-    print(f"[shopify] OAuth starting for shop: {shop}")
-    params = urlencode({
-        "client_id": config.shopify_client_id,
-        "scope": "read_customers,write_customers,read_orders",
-        "redirect_uri": f"{config.backend_url}/webhooks/shopify/callback",
-    })
-    return RedirectResponse(url=f"https://{shop}.myshopify.com/admin/oauth/authorize?{params}")
-
-
-@router.get("/shopify/callback")
-def shopify_callback(request: Request, code: str = "", shop: str = "", hmac: str = "", error: str = ""):
-    """Handle Shopify OAuth callback — exchange code for access token."""
-    ...  # ~100 lines: token exchange + ON CONFLICT upsert of connector_connections
-         # (this is W3: overwrites access_token/refresh_token AND replaces metadata)
```

Keep `shopify_status` (l.231) — it is the engine's own health view and reads `connector_connections` directly.

**After removal:** `config.backend_url` / `RedirectResponse` / `urlencode` imports may become unused — drop only those
that actually become unused (verify with a grep, don't blanket-delete).

---

## P2 — authenticate + harden the token-delivery endpoint (W4)

New env var (one only, same convention as the existing `LEADS_SYNC_TOKEN` guard):
`SHOPIFY_TOKEN_DELIVERY_SECRET` in `/opt/shopify-project/.env`, injected into `compliance-backend` as
`SHOPIFY_TOKEN_DELIVERY_SECRET`. The orchestrator gets the same value as `SHOPIFY_TOKEN_DELIVERY_SECRET`.

```diff
--- a/backend/routers/webhooks.py
+++ b/backend/routers/webhooks.py
@@
 import re
+import hmac as hmac_lib
+import os
+
+_SHOP_DOMAIN_RE = re.compile(r"^[a-z0-9][a-z0-9-]*\.myshopify\.com$")
+
+
+def _require_token_delivery_auth(request: Request) -> None:
+    """Fail closed: only the orchestrator may deliver credentials."""
+    expected = os.getenv("SHOPIFY_TOKEN_DELIVERY_SECRET", "")
+    if not expected:
+        raise HTTPException(status_code=503, detail="token delivery not configured")
+    got = request.headers.get("X-Token-Delivery-Secret", "")
+    if not got or not hmac_lib.compare_digest(got, expected):
+        raise HTTPException(status_code=401, detail="invalid delivery credentials")
+
+
+def _require_shop_domain(shop: str) -> str:
+    """Shop must be a real myshopify domain; reject anything else (URL injection guard)."""
+    s = (shop or "").strip().lower()
+    if not _SHOP_DOMAIN_RE.match(s):
+        raise HTTPException(status_code=400, detail="invalid shop domain")
+    return s
+
+
 @router.post("/shopify/register-webhooks")
-def shopify_register_webhooks(body: RegisterWebhooksBody):
+def shopify_register_webhooks(request: Request, body: RegisterWebhooksBody):
     from services.shopify_admin import register_webhooks, list_webhooks
-    import json as _json
     from datetime import datetime, timezone
 
-    shop = body.shop
+    _require_token_delivery_auth(request)
+    shop = _require_shop_domain(body.shop)
     access_token = body.access_token
     refresh_token = body.refresh_token
+
+    if not access_token or not access_token.startswith("shpat_"):
+        raise HTTPException(status_code=400, detail="invalid access token format")
 
     db = get_db()
 
-    # Upsert connector_connections so _get_access_token() can find it.
-    existing = (
-        db.table("connector_connections")
-        .select("id")
-        .eq("org_id", DEFAULT_ORG)
-        .eq("platform", "shopify")
-        .eq("metadata->>'shop_domain'", shop)
-        .limit(1)
-        .execute()
-    )
+    # Org-bound: the engine owns exactly one org for Shopify connections.
+    existing = (
+        db.table("connector_connections")
+        .select("id, metadata")
+        .eq("org_id", DEFAULT_ORG)
+        .eq("platform", "shopify")
+        .eq("metadata->>'shop_domain'", shop)
+        .limit(1)
+        .execute()
+    )
+
+    # Metadata is MERGED, never replaced: scope and any future key survive a
+    # credential refresh. Previously this replaced metadata wholesale and
+    # silently dropped `scope`.
+    prior_meta = {}
+    if existing.data:
+        m = existing.data[0].get("metadata")
+        prior_meta = m if isinstance(m, dict) else (json.loads(m) if m else {})
+    meta = {**prior_meta, "shop_domain": shop}
+    if body.scope:
+        meta["scope"] = body.scope
+
     row = {
         "org_id": DEFAULT_ORG,
         "platform": "shopify",
         "access_token": access_token,
         "refresh_token": refresh_token,
-        "metadata": _json.dumps({"shop_domain": shop}),
+        "metadata": _json.dumps(meta),
         "updated_at": datetime.now(timezone.utc),
     }
     if existing.data:
         db.table("connector_connections").update(row).eq("id", existing.data[0]["id"]).execute()
     else:
         db.table("connector_connections").insert(row).execute()
 
-    registered = register_webhooks(shop, config.backend_url)
-    existing = list_webhooks(shop)
+    # Auth failure propagates (P4) — never "0 webhooks, HTTP 200".
+    registered = register_webhooks(shop, config.backend_url)
+    subs = list_webhooks(shop)
     return {
         "registered": len(registered),
-        "total": len(existing),
-        "webhooks": [{"topic": w.get("topic"), "address": w.get("address")} for w in existing],
+        "total": len(subs),
+        "webhooks": [{"topic": w.get("topic"), "address": w.get("address")} for w in subs],
     }
```

Also add `scope: str | None = None` to `RegisterWebhooksBody` so the **granted** scope is recorded (today it is lost).

> **Note on `RegisterWebhooksBody`:** Fix A already moved this endpoint from query-token auth to a JSON body — but it left
> the endpoint **unauthenticated**. P2 closes that.

---

## P3 — orchestrator delivers refreshed tokens to the engine

`shopify-orchestrator/server/index.ts` — after a successful refresh, push the new credentials:

```diff
--- a/server/index.ts
+++ b/server/index.ts
@@
         const data = await resp.json() as { access_token: string; refresh_token?: string; expires_in?: number };
         await prisma.shop.update({
           where: { id: shop.id },
           data: {
             accessToken: data.access_token,
             refreshToken: data.refresh_token || shop.refreshToken,
             tokenExpiresAt: data.expires_in ? new Date(Date.now() + data.expires_in * 1000) : shop.tokenExpiresAt,
             lastActivityAt: new Date(),
           },
         });
+
+        // The engine consumes tokens; it must receive every rotation or its
+        // copy goes stale within 6h. Failures are logged and retried on the
+        // next tick — never silently swallowed.
+        await deliverTokensToEngine(
+          shop.myshopifyDomain,
+          data.access_token,
+          data.refresh_token || shop.refreshToken,
+        );
 
         console.log(`[refresh] Token refreshed for ${shop.myshopifyDomain}`);
```

with a helper (new file `server/engine-client.ts`, or inline):

```ts
export async function deliverTokensToEngine(
  shop: string, accessToken: string, refreshToken: string,
): Promise<void> {
  const engineUrl = process.env.COMPLIANCE_ENGINE_URL || 'http://localhost:8000';
  const secret = process.env.SHOPIFY_TOKEN_DELIVERY_SECRET || '';
  if (!secret) { console.error('[delivery] SHOPIFY_TOKEN_DELIVERY_SECRET not set — engine not updated'); return; }
  const res = await fetch(`${engineUrl}/webhooks/shopify/register-webhooks`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-Token-Delivery-Secret': secret },
    body: JSON.stringify({ shop, access_token: accessToken, refresh_token: refreshToken }),
  });
  if (!res.ok) console.error(`[delivery] engine rejected token delivery for ${shop}: ${res.status}`);
}
```

And the same header on the **install** path (`server/routes/auth.ts`, the existing `fetch` to `register-webhooks`):

```diff
       await fetch(`${engineUrl}/webhooks/shopify/register-webhooks`, {
         method: 'POST',
-        headers: { 'Content-Type': 'application/json' },
+        headers: {
+          'Content-Type': 'application/json',
+          'X-Token-Delivery-Secret': process.env.SHOPIFY_TOKEN_DELIVERY_SECRET || '',
+        },
         body: JSON.stringify({
           shop,
           access_token: accessToken,
           ...(refreshToken ? { refresh_token: refreshToken } : {}),
         }),
       });
```

> **Ordering note:** the delivery POST also performs webhook registration against Shopify. If that call 401s, P4 makes it
> fail loudly — but the *credentials are already stored* at that point, which is the desired order (store first, then verify
> registration). The response body should therefore say `"credentials_stored": true` separately from the webhook result.

---

## P4 — make auth failure explicit (`services/shopify_admin.py`)

```diff
--- a/backend/services/shopify_admin.py
+++ b/backend/services/shopify_admin.py
@@
+class ShopifyAuthError(RuntimeError):
+    """Admin API rejected our credentials (401/403). Never silently 'no results'."""
+
+
 def _graphql(shop_domain: str, query: str, variables: dict | None = None) -> dict | None:
@@
     if resp.status_code != 200:
         print(f"[shopify] GraphQL HTTP {resp.status_code}")
+        if resp.status_code in (401, 403):
+            raise ShopifyAuthError(f"admin API rejected credentials: HTTP {resp.status_code}")
         return None
```

```diff
 def list_webhooks(shop_domain: str) -> list[dict]:
@@
     data = _graphql(shop_domain, query)
     if data is None:
-        return []
+        raise ShopifyAuthError("webhook listing failed — admin API call did not succeed")
```

```diff
 def register_webhooks(shop_domain: str, base_url: str) -> list[dict]:
@@
     registered = []
     for topic, address in topics:
         data = _graphql(shop_domain, mutation, {...})
+        # _graphql now raises on 401/403, so reaching here means the API call
+        # itself succeeded; a None result is a non-auth failure.
         result = (data or {}).get("webhookSubscriptionCreate") or {}
```

**Callers to update:** `routers/webhooks.py` (`shopify_register_webhooks`, `shopify_status`) must catch `ShopifyAuthError`
and return an explicit error shape, e.g. `{"status": "error", "reason": "admin_api_unauthorized"}` with **HTTP 502/503**, never
`{"registered": 0, "total": 0}`.

---

## P5 — remove the engine's cron (last step, after P3 is verified)

```diff
-0 */6 * * * cd /opt/shopify-project && docker compose exec -T compliance-backend python /app/refresh_shopify_token.py >> /var/log/shopify-token-refresh.log 2>&1
```
Keep the line **commented** in the crontab for one full cycle (rollback: uncomment), then remove it after the orchestrator's
refresh has been observed delivering to the engine successfully.

`backend/refresh_shopify_token.py` itself (the Fix C file) then becomes unused → **delete it** and its test
(`backend/tests/test_refresh_shopify_token.py`) only after P5 is confirmed — or keep the script as a manual
break-glass tool with a `--shop` argument. **Recommendation:** keep the script (it is now correct and tested) but leave it
**out of the crontab**, documented as a manual recovery tool.

---

## Tests to add (with the implementation)

| # | Test | Asserts |
|---|---|---|
| 1 | delivery endpoint without `X-Token-Delivery-Secret` | 401, **no DB write** |
| 2 | delivery endpoint with wrong secret | 401, no DB write |
| 3 | delivery endpoint with secret but `SHOPIFY_TOKEN_DELIVERY_SECRET` unset | 503, no DB write |
| 4 | delivery with `shop = "evil.com"` / `"x.myshopify.com.evil.com"` | 400, no DB write |
| 5 | delivery with a non-`shpat_` access token | 400, no DB write |
| 6 | delivery merges metadata | existing `scope` **survives**; `shop_domain` updated; `scope` refreshed when supplied |
| 7 | delivery is org-bound | row belongs to `DEFAULT_ORG`; no cross-org write |
| 8 | `_graphql` on 401 | raises `ShopifyAuthError` (not `None`) |
| 9 | `list_webhooks` when the API 401s | raises `ShopifyAuthError`; the route returns an explicit error, **not** `total: 0` |
| 10 | `register_webhooks` on 401 | route returns an explicit error, **not** `registered: 0, total: 0` |
| 11 | orchestrator `deliverTokensToEngine` | called after every successful refresh; secret header present; failure logged, not thrown |
| 12 | orchestrator refresh failure | **no** delivery call (never deliver a token the refresh did not produce) |

---

## Sequencing and rollback

| Step | Change | Rollback |
|---|---|---|
| 1 | P2 + P4 (engine: auth, metadata merge, explicit failures) + tests | revert files, rebuild |
| 2 | P3 (orchestrator delivery) + P2's secret in both `.env`s + orchestrator rebuild | revert files, restart orchestrator |
| 3 | **observe one orchestrator refresh tick** (`:19`) → delivery lands → engine fingerprints change | n/a (observational) |
| 4 | P5 (comment out the engine cron) | uncomment the crontab line |
| 5 | observe the next scheduled refresh → both stores agree → Admin API 200 | uncomment + re-deliver |

**Every step needs its own approval.** Nothing in this file has been applied.

---

## Open items carried forward (not part of this proposal)

- **Multi-shop**: the engine has 1 Shopify row, the orchestrator has 2 real stores. `xbbf0y-vp.myshopify.com` needs a **fresh
  authorization** (its refresh token has been dead 441 h) — that is a second re-auth, not a rotation, and it changes the
  shop-scoped cron semantics. **Do not touch shared cron behaviour until the ownership fix is in.**
- **Engine-side token observability**: `connector_connections` still has no expiry/version column, so the engine cannot reason
  about its own token's age. The delivery payload could carry `expires_at` — worth adding to the schema later, not now.
- **`api_version` is `2024-10`** in `shopify.app.toml` and the engine's `SHOPIFY_API_VERSION`. The 401s were proven
  version-independent (2024-07 → 2026-10 all 401), so this is **not** the current fault — but a retired version is a real
  future breakage. Verify against Shopify's supported versions before the next release.
- **Log hygiene (Fix D proper)**: nginx has 219,948 lines including `?code=` / `?id_token=` query strings and ~2,507 × 404 from
  external scanners; the engine's json-file log has no rotation cap. The response-body leak in the old refresh script is already
  fixed by Fix C.
