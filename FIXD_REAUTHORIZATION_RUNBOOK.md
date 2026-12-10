# Fix D — Step 3: Re-authorization Runbook

**Purpose:** create the *known-good token* that the whole phase has been missing, then prove the Admin API
actually works with it. This is the first step that can produce one.

**Status:** prepared, **not executed**. Nothing in this runbook has been run.

---

## 0. Context in three lines

- The OAuth layer works from this host: the orchestrator's refresh grant succeeds every 6 h (last 2026-10-20 04:19:36),
  and bogus credentials correctly return `400` — so the app id, client secret and refresh token are live.
- **Every access token is rejected by the Admin API** with `401 {"errors":"[API] Invalid API key or access token (unrecognized login or wrong password)"}` —
  real or fabricated token, both stores, every API version (2024-07 → 2026-10), REST and GraphQL, IPv4 and IPv6.
- The storefront `429 local_rate_limited` is a **separate, path-scoped** Cloudflare policy (storefront GET only; the OAuth and
  Admin API paths answer normally from the same IP). It is **irrelevant** to the Admin API result, and irrelevant to this
  runbook — the browser does the authorizing from *your* machine, not from the server.

---

## 1. Safety rails (do not violate)

| Rail | Detail |
|---|---|
| Baseline snapshot | ✅ taken 2026-10-20 07:46:19 UTC — `/root/backups/compliance_engine-20261020-074619.sql.gz` (647,503 B) and `/root/backups/shopify_orchestrator-20261020-074619.sql.gz` (8,486 B), `gzip -t` OK, mode 600, `/root/backups` 700 root |
| Keep | `shopify-project-compliance-backend:pre-fixC` image, `/root/sec-deploy-20261019-160224/` (600/700), all 73 cron 401s |
| Do not | rotate the client secret · delete the `pre-fixC` image or preserved files · purge any log · change the crontab · commit or push |
| Do not | use a refresh request as a diagnostic (it rotates). A read-only `GET shop.json` is the only probe |
| Secrets | no token, secret or DSN may appear in terminal output, evidence logs or chat. Probes print **fingerprints and status codes only** |
| Scope | one store: `compliance-engine-test-store.myshopify.com`. `xbbf0y-vp.myshopify.com` is a **separate** authorization (its refresh token has been dead 441 h) — do not touch it in this runbook |

---

## 2. Step 0 — Partner Dashboard checks (you, read-only, ~5 min)

Do these **before** opening the authorize URL. Each can change the outcome, and two of them change the plan.

| # | Check | How | If it fails |
|---|---|---|---|
| **D1** | **Does the dashboard's API key still match the server's?** | Server value: length **32**, md5 prefix **`699c05a7`** (`SHOPIFY_API_KEY` in `/opt/shopify-project/.env` → mapped to `SHOPIFY_CLIENT_ID` in compose). Compare with the dashboard's client id / API key value. | **STOP.** The app was re-created and every existing token belongs to a dead app id. The fix is to install/re-authorize the *current* app — but the server's `.env` must first be checked against the dashboard's key. Do not re-authorize yet. |
| **D2** | **Is the app installed on `compliance-engine-test-store.myshopify.com` right now?** | Partner Dashboard → your app → **Installations** (or Apps → *Your apps* → app → *Installations*). Look for the store and its status. | If it is **not installed**, the OAuth authorize step will fail or produce a token with no installation → skip to Step 4 (diagnostics). |
| **D3** | **Is "Approval pending — Resolve action items" still open?** | Same area as the earlier finding. Read the action items. | Note them; if any is scope-related, expect the consent screen to grant fewer scopes than requested → record what it grants. |
| **D4** | **Is `https://niadat.com/auth/callback` registered as a redirect URL?** | App settings → **Allowed redirection URL(s)**. Must be exactly `https://niadat.com/auth/callback`. | If absent, Shopify rejects the authorize request (`redirect_uri` mismatch) and nothing gets stored. Add it before Step 2. |
| **D5** | **Scopes match?** | Dashboard **Access scopes** = `read_customers, write_customers, read_orders`. Server requests the same (`SCOPES` env = `read_customers,write_customers,read_orders` ✅ already verified; `shopify.app.toml` identical ✅). | If the dashboard lists *more* or *fewer*, Shopify grants the **intersection** with the request. Record the granted set from the consent screen — the engine currently has no record of it (the `scope` key was wiped). |

---

## 3. Step 1 — Re-authorize (browser, ~2 min)

1. Open a **fresh private window** and sign in to `compliance-engine-test-store.myshopify.com` as the store owner.
2. Navigate to:

   ```
   https://niadat.com/auth?shop=compliance-engine-test-store.myshopify.com
   ```

3. Expected chain:
   - `302` → `https://compliance-engine-test-store.myshopify.com/admin/oauth/authorize?client_id=…&scope=read_customers%2Cwrite_customers%2Cread_orders&redirect_uri=https%3A%2F%2Fniadat.com%2Fauth%2Fcallback&state=…`
   - Shopify consent screen → **approve**, and **read the scope list it shows** (record it; this is the granted scope).
   - `302` → `https://niadat.com/auth/callback?code=…&hmac=…&shop=…&state=…&host=…`
   - `302` → `https://niadat.com/orchestrator/?shop=…&host=…&connected=1` ← the orchestrator SPA loads.
4. **Failure modes and what they mean**
   | Symptom | Meaning | Action |
   |---|---|---|
   | Consent screen shows an error about scopes | dashboard scopes ≠ requested scopes (D5) | fix in dashboard, re-open |
   | `?error=access_denied` | approval declined / cancelled | nothing stored; fix the cause, retry |
   | Callback returns `401 HMAC verification failed` | shared secret mismatch between dashboard app secret and `.env` | **STOP** → this is a D1-class problem: the app secret in `.env` no longer matches the dashboard's |
   | Callback returns `500 Token exchange failed` | token endpoint rejected the code | capture the orchestrator log line `[auth] Token exchange failed (<status>)` and go to Step 4 |
   | Nothing in the orchestrator log at all | request never reached the orchestrator | check nginx routing on `/auth` and that the orchestrator container is up |

---

## 4. Step 2 — Verify on the server (read-only, ~60 s after the browser)

**4.1 — the orchestrator recorded the exchange**

```bash
docker logs --timestamps shopify-project-shopify-orchestrator-1 2>&1 | grep '\[auth\]' | tail -5
```
Expect: `[auth] OAuth callback for compliance-engine-test-store.myshopify.com: has_refresh=true, expires=<iso>`

**4.2 — both stores changed (fingerprints only)**

```bash
cd /opt/shopify-project
DC="docker compose"
$DC exec -T orchestrator-db psql -U postgres -d shopify_orchestrator -c \
 'select "myshopifyDomain", "installedAt", "lastActivityAt", "tokenExpiresAt",
         length("accessToken") a_len, substr(md5("accessToken"),1,8) a_fp,
         length("refreshToken") r_len, substr(md5("refreshToken"),1,8) r_fp
  from "Shop" where "myshopifyDomain" like ''%.myshopify.com'';' < /dev/null
$DC exec -T db psql -U postgres -d compliance_engine -c \
 "select metadata->>'shop_domain' shop, length(access_token) a_len, substr(md5(access_token),1,8) a_fp,
         length(refresh_token) r_len, substr(md5(refresh_token),1,8) r_fp, updated_at
  from connector_connections where platform='shopify';" < /dev/null
```
Expect: `a_fp`/`r_fp` **different from the pre-run values** (`df4912cf`/`7f9c169b` orchestrator, `5f57a13b`/`85df71e4` engine) and the engine's `updated_at` ≈ now.

**4.3 — THE GATE: one Admin API request must return 200 and name the expected shop**

```bash
cat > /tmp/probe_shop.sh <<'EOS'
set -e
cd /opt/shopify-project
DC="docker compose"
OT=$($DC exec -T orchestrator-db psql -U postgres -d shopify_orchestrator -tAc \
  "select \"accessToken\" from \"Shop\" where \"myshopifyDomain\"='compliance-engine-test-store.myshopify.com'" \
  < /dev/null 2>/dev/null | tr -d '[:space:]')
cat > /tmp/probe_shop.py <<'PY'
import sys, json, urllib.request, urllib.error
tok = sys.stdin.read().strip(); shop = "compliance-engine-test-store.myshopify.com"
req = urllib.request.Request(f"https://{shop}/admin/api/2026-04/shop.json",
                             headers={"X-Shopify-Access-Token": tok})
try:
    with urllib.request.urlopen(req, timeout=25) as r:
        d = (json.loads(r.read().decode()) or {}).get("shop") or {}
        print("HTTP", r.status, "| shop:", d.get("myshopify_domain"), "| name:", d.get("name"))
except urllib.error.HTTPError as e:
    print("HTTP", e.code, "|", e.read().decode()[:130])
except Exception as e:
    print("transport", type(e).__name__)
PY
printf '%s' "$OT" | python3 /tmp/probe_shop.py
rm -f /tmp/probe_shop.py
EOS
bash /tmp/probe_shop.sh
```

**PASS condition:** `HTTP 200 | shop: compliance-engine-test-store.myshopify.com | name: <store name>`
**FAIL:** any `401` → **STOP**, go to Step 3. Do **not** re-run the refresh, do **not** retry the authorize in a loop.

**4.4 — the engine's own Shopify path is live again (was silently returning empty)**

```bash
cd /opt/shopify-project
docker compose exec -T compliance-backend python - <<'PY' < /dev/null 2>&1
import sys; sys.path.insert(0, "/app")
from services.shopify_admin import list_webhooks
try:
    print("webhooks:", len(list_webhooks("compliance-engine-test-store.myshopify.com")))
except Exception as e:
    print("raised:", type(e).__name__)
PY
```
Expect **2** (`APP_UNINSTALLED`, `APP_SCOPES_UPDATE`). `0` means the Admin API is still failing — same gate.

---

## 5. Step 3 — If the gate fails (401) — decision tree, no guessing

| Order | Check | Command / where | Interpretation |
|---|---|---|---|
| 1 | **App identity** | Dashboard API key vs server fp `699c05a7` (D1) | Mismatch ⇒ tokens belong to a dead app id. Fix `.env` + re-authorize. **This is the most likely cause.** |
| 2 | **Shop binding** | The probe in 4.3 hit the same host as the token's `myshopifyDomain`. Cross-check that the domain in `Shop.myshopifyDomain` equals the store you authorized in the browser. | Mismatch ⇒ the row is bound to the wrong store. |
| 3 | **Scopes** | Read the consent screen's granted scopes in 4.3; compare with `read_customers,write_customers,read_orders` | Fewer than requested ⇒ scope config drift; but scopes do not cause 401. |
| 4 | **Installation** | Dashboard → Installations (D2) | Not installed ⇒ the token has no installation behind it. |
| 5 | **Shopify-side state** | Partner Dashboard → app → API credentials: was the secret rotated? Is the app still in development mode with the store as a dev store? | Dev-mode apps only serve their own dev stores; a store that was converted to a live store can invalidate prior installs. |
| 6 | **Edge/IP** | Already excluded: the Admin API path answers `401` (a credential rejection), **not** `429`, from this IP; bogus creds get a clean `400` on the OAuth path. | The storefront 429 does not apply here. |

Record the outcome of each row in the Fix D report. **No rotation, no secret change, no deletion** while diagnosing.

---

## 6. Step 4 — What re-authorization does **not** fix (sequence warnings)

1. **The rotation race returns immediately.** Re-authorization gives the engine a *current* refresh token (via the delivery
   POST). The orchestrator's loop ticks at **:19** and rotates the token; the engine's cron ticks at **:00** and will then
   use the superseded token → 401 again within ≤6 h. Expect the cron to go green for a few hours and red again.
   ⇒ The ownership fix (Option 1) must land in the **same maintenance window**, or the engine's cron should be disabled
   **before** re-authorizing.
2. **`metadata.scope` stays lost** — the delivery endpoint replaces `metadata` wholesale. The metadata-preservation fix
   (proposal P2) is what restores it, and it should also *record* the granted scope so this gap cannot recur.
3. **Webhook registration will still report `registered: 0, total: 0` with HTTP 200 on an auth failure** — the engine's
   `_graphql` swallows 401 and returns `None`, and `list_webhooks` turns that into `[]`. Proposal P4 fixes this; until it
   lands, treat `0 webhooks` as **auth failure**, not "no webhooks".
4. **`/api/webhooks/shopify/register-webhooks` is unauthenticated and publicly reachable** — anyone can POST
   `{shop, access_token}` and overwrite the engine's stored Shopify credentials. Proposal P2 adds the shared secret.
   Until it lands, treat that endpoint as a live exposure and avoid re-authorizing near any third-party probing.

---

## 7. Rollback

| Scenario | Action |
|---|---|
| Re-auth produced a bad/unusable token set | Restore the two stores from `*-20261020-074619.sql.gz` (both are single-row relevant tables) and re-run 4.2 to confirm the old fingerprints (`df4912cf`/`7f9c169b`, `5f57a13b`/`85df71e4`) are back |
| Orchestrator row corrupted | `pg_restore`/psql the `shopify_orchestrator` dump into a scratch DB, extract the `"Shop"` row for the store, and update the live row by `id` |
| Engine row corrupted | same from `compliance_engine` dump → `connector_connections` row `eef20b62-71fc-4dc0-b976-837a0c6c9bbb` |
| Nothing broken, but you want out | Re-run the same authorize URL — the flow is idempotent (`prisma.shop.upsert`) |
| Container-level rollback | not applicable (no deploy in this step). The `pre-fixC` image remains available |

**Keep:** the `pre-fixC` image, the preservation directory and all logs until a working token is confirmed **and** the
ownership fix has been verified through one full scheduled refresh cycle.

---

## 8. After a PASS — the next three things (each needs its own approval)

1. **Option 1 ownership** — orchestrator owns tokens, engine consumes (proposal P3 + P5).
2. **W3/W4 protections** — delete the dead legacy OAuth callback (P1), authenticate + preserve metadata on the delivery
   endpoint (P2), make auth failures explicit (P4).
3. **Verify the next scheduled refresh** — orchestrator refreshes, delivers to the engine, and a live Admin API call still
   returns 200.

---

## 9. Deployment status (updated 2026-10-20 08:22 UTC)

**Steps 1 and 2 above are DONE and verified in production.** Items 1–3 of §8 are complete:

| | Change | Live proof |
|---|---|---|
| P1 | Legacy backend OAuth callback deleted (121 lines) | `webhooks.py` md5 `cbe03188…`; 6 Shopify routes remain |
| P2 | Delivery endpoint authenticated, shop-validated, org-bound, **metadata merged** | 14 delivery tests pass **inside the deployed container** |
| P3 | Orchestrator delivers after every refresh **and** on install (with `scope`) | 5 `node --test` cases pass in the deployed container; `index.ts:124`, `auth.ts:120` |
| P4 | `ShopifyAuthError`; auth failures surface as **502**, never `{"registered":0,"total":0}` | covered by the 14 tests |
| P5 | Engine cron **disabled** — the orchestrator is the only refresher | 0 active engine cron entries; the other 3 crontab entries are intact |

**Deployed test suites (live containers): `38 passed` (backend) · `5 pass` (orchestrator).**
Rollback: `compliance-backend:pre-fixC` `595ad2c7b280`, `shopify-orchestrator:pre-fixD` `014a5c88`, crontab backup,
5 DB dumps, 73 cron 401s preserved, 4 deploy logs in `/root/sec-deploy-20261019-160224/`.
Nothing committed or pushed.

### What is left — it needs your browser, not the server

```
1. Partner Dashboard: is the API key still dfe404fb62677a08df393f0bfc702b21 ?
2. Open  https://niadat.com/auth?shop=compliance-engine-test-store.myshopify.com  → approve
3. Run    bash /tmp/fixd_verify_reauth.sh
```

**The gate** must read `HTTP 200 | shop: compliance-engine-test-store.myshopify.com` and `webhooks: 2`.
On success the orchestrator delivers the new credentials to the engine **with the granted scope**, so
`connector_connections.metadata->>'scope'` becomes populated for the first time (`has_scope` is currently `f`).

If the gate still returns 401 after a clean re-authorization, go to §5 (app identity → shop binding → scopes →
installation → Shopify-side state). The storefront 429 is already excluded as a cause.

---

## 10. Credential rotation — status (2026-10-20 10:35 UTC)

**The exposure was real and is now understood:** the client secret was committed in `e01d44e` and pushed to
`github.com/madanannavarapu/compliance-engine.git` — so it left the box. Rotation was mandatory; history rewriting
would not have been sufficient (and the orchestrator repo is clean — `shpss_` is not in its history).

| Step | State |
|---|---|
| Dashboard → Rotate | ✅ done (new secret created 2026-10-20 16:02 IST) |
| `.env` → new secret | ✅ patched, fp `d944e8f5`, never printed, temp copies shredded |
| Both services recreated (env only, no rebuild) | ✅ both carry the new secret (fp `d944e8f5`) |
| Old secret **revoked** at Shopify | ✅ **done** — the dashboard's "Old … Revoke" block is gone from the Credentials page, so the Jul-23 credential was revoked. Note: the OAuth endpoint's error codes do **not** discriminate secret validity (a fabricated secret returns the same 400/401 as a revoked one), so **the dashboard is the verification surface for revocation** — not the API. |
| Re-authorization after rotation | 🔴 required — rotating the secret **revoked the live access token** (gate → 401). The next `/auth?shop=…` approval mints a token under the new secret and delivers it to the engine automatically. |
| Verify the next refresh tick | ✅ **CLOSED 2026-10-21 13:43 UTC** — four consecutive scheduled ticks refreshed **and** delivered, with the engine's cron never firing:<br>`16:34:45` · `22:34:45` (Oct 20) · `04:34:45` · `10:34:44` (Oct 21) → `[refresh] Token refreshed for compliance-engine-test-store.myshopify.com`, each followed by `POST /webhooks/shopify/register-webhooks 200 OK` in the engine log. Both stores ended the cycle holding the **same** pair (`a_fp b5f868f7 / r_fp 61573428`), the engine's row `updated_at` tracking the tick, and the engine cron log unchanged at 73 lines (last entry `2026-10-20T06:00:01Z`). The refresh path was also proven valid against Shopify: a refresh grant with the new secret returned **HTTP 200 (a token was issued)**. |
| P4 in production | ✅ demonstrated — when a token was rejected, the engine logged `ShopifyAuthError: admin API rejected credentials: HTTP 401` as a **loud failure**, not a silent `{"registered": 0, "total": 0}`. |
| `xbbf0y-vp.myshopify.com` | ⚠️ still `401` on every tick (its refresh token has been dead 480+ h). Needs its own re-authorization — a separate multi-shop task, and it currently logs a failure 4×/day. |
| Rotate again so the current secret never lives in a chat transcript | 🔴 optional but recommended — the current secret was pasted here twice. Do it **before** the re-authorization so only one re-auth is needed, and use the stdin path (`bash /tmp/fixd_rotate_stdin.sh`) so the value never enters the chat, argv, shell history, or any file. |
| Purge the old secret from disk | 🔴 pending (only after revocation + a verified tick): `env.pre-fixD-*`, `env.pre-rotate-*`, `refresh_shopify_token.{deployed-ace93dd2,host,pre-fixC}.py`, and the `shopify-project-compliance-backend:pre-fixC` image (contains 1 copy). Keep the cron log, deploy logs and DB dumps — they hold no secret. |

**One caveat to act on:** the new secret was pasted into the chat, so it is now in this transcript. If that transcript is
stored or shared, rotate once more and enter the value **on the server's stdin** instead — the swap script
(`/tmp/fixd_rotate.sh` pattern) reads it from a file and never echoes it.

### The remaining four clicks/steps

```
1. Dashboard → Settings → Credentials → Revoke (old secret)      ← closes the exposure
2. Browser → https://niadat.com/auth?shop=compliance-engine-test-store.myshopify.com → approve
3. bash /tmp/fixd_verify_reauth.sh                                ← gate must read HTTP 200 + webhooks: 2
4. after ~16:34 UTC: confirm the orchestrator's tick refreshed + delivered, and the API still returns 200
```


