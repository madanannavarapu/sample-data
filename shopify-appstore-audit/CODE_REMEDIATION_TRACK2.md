# CODE REMEDIATION — TRACK 2 (partial)

**Date:** 2026-11-04
**Scope:** the four highest-severity root causes from the findings register.
**Status:** fixed **locally** — **not deployed**. Production is still protected only by the nginx containment.

> **Deployment is a separate decision.** Nothing in this document is live. The running backend is unchanged.

---

## 1. `routers/debug.py` — DELETED

| | |
|---|---|
| **Was** | `GET /debug/state`, no authentication, returned consent records and DSR requests for a hardcoded organisation `00000000-0000-0000-0000-000000000001` |
| **Problem** | Unauthenticated PII disclosure. `DEFAULT_ORG` fallback meant no tenant context was ever required. |
| **Callers** | None. No frontend reference anywhere in `compliance-ui/src`. |
| **Fix** | File removed; `main.py` import (line 78) and `include_router` (line 232) removed. |
| **Why deletion, not auth** | Dead endpoint in production. Securing dead code leaves dead code. |

Verification: `/debug/state` is absent from the generated OpenAPI document; `tests/test_tenant_isolation.py::test_debug_state_is_gone` fails if it returns.

---

## 2. `routers/widget.py` — unauth write and stats leak

| Endpoint | Before | Fix |
|---|---|---|
| `PUT /widget/config/{org_id}` | **No auth.** Any caller could overwrite any organisation's banner config. | **Deleted.** The frontend writes through the authenticated `PUT /consent/widget/{org_id}` (`consent.py:145`), and the embeddable `consent.js` never calls this method. Duplicate write path with no guard. |
| `GET /widget/stats/{org_id}` | **No auth.** Consent statistics for any org. | **Secured** — `Depends(get_current_user)` plus `token_org == path org_id`, mirroring `consent.py`. Kept because it has no duplicate. |
| `GET /widget/config/{org_id}` | Public `SELECT *` | **Kept public** — `consent.js:68` needs it on merchant storefronts. Column list narrowed to `primary_color, text_color, bg_color, position, categories` so a future column cannot leak by default. |
| `POST /widget/consent`, `GET /widget/js/{org_id}` | Public | Unchanged. Public by design. |

Note: `consent.py`'s `_load_widget_config` also uses `SELECT *`, but it builds its response from **named fields**, so extra columns never reach the wire. Left alone deliberately.

---

## 3. `routers/connectors.py` — S-34 exfiltration chain (rewritten)

The original bug was not only missing auth. **Every endpoint took `org_id` as a query parameter and trusted it.** Adding a JWT alone would have left a cross-tenant IDOR, because a valid user could still pass another tenant's `org_id`.

| Endpoint | Before | After |
|---|---|---|
| `GET /webhook/configs` | unauth + arbitrary `org_id` → **webhook URLs and signing secrets of any tenant** | auth, org from JWT |
| `POST /webhook/configs` | unauth write to any org | auth, org from JWT |
| `PATCH /webhook/configs/{id}` | unauth, any config id | auth + ownership check |
| `DELETE /webhook/configs/{id}` | unauth, any config id | auth + ownership check |
| `POST /webhook/emit` | unauth exfil primitive | auth, org from JWT |
| `POST /webhook/slack/alert`, `/jira/ticket`, `/zendesk/ticket` | unauth outbound dispatch | auth, org from JWT |
| `POST /webhook/shopify/scan` | unauth scan of any org's store | auth, org from JWT |
| `GET /webhook/logs` | unauth log read, any org | auth, org from JWT |
| `POST /webhook/test` | unauth connector construction | auth |
| `POST /webhook/slack/command` | public | **stays public** — Slack calls it server-to-server, carries no org context |

### Design

One guard, used everywhere:

```python
def _org(user: dict) -> str:
    """The one place org scoping is decided. Never trust a query parameter."""
    org = user.get("organization_id")
    if not org:
        raise HTTPException(status_code=400, detail="Organization required")
    return str(org)
```

One ownership check for `config_id` routes:

```python
def _owned_config(supabase, config_id: str, org: str) -> dict:
    resp = supabase.table("connector_configs").select("*").eq("id", config_id).execute()
    if not resp.data or str(resp.data[0]["organization_id"]) != org:
        raise HTTPException(status_code=404, detail="Config not found")
```

Returns **404, not 403**, so a caller cannot probe which config ids exist in other tenants.

`org_id` was removed from every signature. A caller can no longer name a tenant at all.

---

## 4. `routers/webhooks.py` — `DEFAULT_ORG` removed from every request path

### The mapping already existed

`connector_connections(org_id, platform, metadata->>'shop_domain')`. The OAuth callback (`webhooks.py`, `/shopify/callback`) already writes that row with the org bound by a **signed, 10-minute `state` JWT**. No new table, no new mapping service — `DEFAULT_ORG` was only ever a *fallback for a missing row*. The fix was to delete the fallback.

### What changed

| Site | Endpoint | Before | After |
|---|---|---|---|
| `_firewall_check` | `POST /webhooks/{platform}` | unconnected shop → firewall log on Default Org | `_org_for_shop()`; **returns without logging** when the shop has no owner |
| `register-webhooks` | `POST /webhooks/shopify/register-webhooks` | **no auth**, `shop` + `access_token` as **query params**, writes a connection on Default Org | `require_org_admin`, org from JWT, resolves the shop from the caller's **own** connection. Token write path **deleted** |
| `shopify_sync` | `POST /webhooks/shopify/sync` | **no auth**, pulls 50 customers + 50 orders into Default Org | `require_org_admin`, org from JWT, every `webhook_events` row and firewall log tagged with it |
| `DEFAULT_ORG` constant | — | defined at line 711, *after* every function using it | moved to line 22, documented as migration-tooling-only |
| `_get_access_token` (`services/shopify_admin.py`) | every Shopify Admin API call | on shop mismatch, fell back to the **first** Shopify connection in the table — another tenant's token | returns `None`; callers fail closed |
| `/stripe/authorize`, `/stripe/callback` | — | no `state`, writes to Default Org | **left as-is — out of scope by decision**, documented as open CRITICAL |
| `/shopify/unmigrated`, `/migrate-connection` | — | migration tooling for Default Org rows | **kept** — admin-only, self-org-only. They are now the *only* readers of `DEFAULT_ORG` |

### Why `register-webhooks` lost its write path

The OAuth callback already writes the connection (and validates HMAC). The query-parameter write path let **any unauthenticated caller**:

1. attach an arbitrary shop's `access_token` to the app, and
2. select which shop the app would then act on.

It also put a live Shopify access token in a request line, which nginx and Cloudflare log. Removing it costs nothing: no frontend or internal caller used it (`/shopify/callback` calls the `register_webhooks` service directly).

### Production data: no migration needed

| | |
|---|---|
| Shopify connections | **1** — `compliance-engine-test-store.myshopify.com`, on Default Org since 2026-08-31 |
| Default Org rows | `webhook_events` 37, `consent_records` 9, `dsr_requests` 2, `activity_logs` 4 |
| `connector_configs` | 0 |
| Stripe connections | 0 |

That single connection already carries an explicit `org_id`, so it keeps working unchanged. All rows are test-store data — no paying merchant was ever mapped to Default Org.

---

## 5. Verification

| Check | Result |
|---|---|
| `py -m py_compile main.py routers/webhooks.py routers/widget.py routers/connectors.py services/shopify_admin.py` | OK |
| `py -c "import main"` | app imports, 76 routes |
| Generated OpenAPI: `/debug/state` | **absent** |
| Generated OpenAPI: `PUT /widget/config/{org_id}` | **absent** |
| Generated OpenAPI: `GET /widget/stats/{org_id}` | `security=[HTTPBearer]` |
| Generated OpenAPI: `/webhook/configs`, `/webhook/emit`, `/webhook/logs` | `security=[HTTPBearer]` |
| Generated OpenAPI: `/webhook/slack/command` | `security=None` (intended) |
| Generated OpenAPI: `/webhooks/shopify/{register-webhooks,sync,unmigrated,migrate-connection}` | `security=[HTTPBearer]` |
| Generated OpenAPI: `register-webhooks` parameters | no `shop`, no `access_token` |
| Generated OpenAPI: `/webhooks/shopify/callback`, `/webhooks/{platform}` | `security=None` (HMAC-authenticated) |
| `DEFAULT_ORG` occurrences outside migration tooling + Stripe | **0** |
| `tests/test_tenant_isolation.py` | **14 passed** |
| Full suite | **147 passed, 7 failed** |

### The 7 failures are environmental, not regressions

All seven are `psycopg2.OperationalError` in `test_consent_service.py` and `test_dsr_service.py`. Nothing is listening on `localhost:5432` in this environment. They connect to a database; the changes here touch neither `consent_service` nor `dsr_service`. Starting PostgreSQL locally would clear them.

One test did change on purpose: `test_shopify_admin.py::TestGetAccessToken::test_fallback_to_any_shopify_connection` asserted the cross-tenant fallback. It is now `test_no_cross_tenant_fallback`, which asserts the opposite.

---

## 6. What is still open

| Item | Severity | Notes |
|---|---|---|
| `GET /webhooks/stripe/authorize` + `/stripe/callback` — no `state`, writes connection and customer records to Default Org, unauthenticated. Also broken independently: `redirect_uri` is `http://localhost:8000`, and it writes to `external_customers`, a table that **does not exist** in production | **CRITICAL** | Left open by explicit decision. Fix is either delete or bind with the same signed-state helper Shopify uses. |
| `webhooks.py:604-617` — incomplete redaction | HIGH | GDPR redact leaves fields behind |
| `?shop=` → Shopify session token, end to end | CRITICAL | The App Store 2.2.1 rejection cause |
| F-12 exact shop→token matching, fail closed | CRITICAL | **Partially addressed**: `_get_access_token` no longer falls back to another tenant. Session-token verification is still missing. |

## 7. Known, not fixed (pre-existing, unrelated)

`connectors.py` PATCH passes `"updated_at": "now()"` as a **string literal** into a timestamp column. This predates the audit and will likely raise a cast error at runtime. Left untouched deliberately — fixing it is a behaviour change outside this task's scope. Flagged so it is not mistaken for something the rewrite introduced.

## 8. Deploy notes

Not deployed. When deployment is approved:

```bash
# on the VPS
cd /opt/shopify-project/compliance-engine && git pull origin master
cd /opt/shopify-project
docker compose up -d --build compliance-backend
```

`--build compliance-backend` only. Do **not** touch the nginx service — the preserved evidence log lives in its container.

After deploy, the nginx rules for `/api/debug` and `/api/widget/config` become redundant (the routes no longer exist) but should be **kept** as defence in depth. They also still block `/api/webhooks/shopify/register-webhooks` calls that the new code would reject anyway.

**Note:** `compliance-engine/` is not tracked by the repository at the workspace root (`git status` reports nothing for it, consistent with finding F-05). There is no version-control safety net for these edits — review the diffs before any deploy.
