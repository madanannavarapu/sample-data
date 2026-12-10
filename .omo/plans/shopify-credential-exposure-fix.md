# Security Fix Plan — Shopify credential exposure (query-string → log leak)

Status: **AUTHORIZED = A only.** Do NOT implement B/C/D. Do NOT rotate credentials.
Do NOT purge logs. Do NOT deploy/rebuild until the diff is reviewed.

## Incident summary
`register-webhooks` transmitted the live Shopify **access_token** and **refresh_token** in the
URL query string; uvicorn's access log recorded them. The same tokens also appeared in an earlier
assistant output (this conversation).

Evidence (read-only, 2026-10-19):
- `compliance-backend` container json log: `distinct_access=2 distinct_refresh=2` → the live token
  pair AND the previous pair are on disk.
- nginx log: `0` stored `shpat_/shprt_` (register-webhooks is internal-only, never traverses nginx);
  contains 15 `auth/callback?code=` + 94 `id_token=` (Shopify-issued, short-lived, low).
- `refresh_shopify_token.py:27` — `client_secret` hardcoded in source.
- `/tmp/phase2c-new.py` (1 token value); `/root/backups/gate1-.../project.env` (secret; expected backup).
- Docker log driver `json-file` with **no rotation cap** (nginx json log already 54 MB).

## Exposure inventory — every secret-in-URL code path
| # | Location | Leak | Sev |
|---|----------|------|-----|
| 1 | `shopify-orchestrator/server/routes/auth.ts:120-125` | `URLSearchParams({shop, access_token, refresh_token})` → `POST /webhooks/shopify/register-webhooks?<params>` | HIGH |
| 2 | `compliance-engine/backend/routers/webhooks.py:273-277` | handler binds `shop/access_token/refresh_token` as query params | HIGH |
| 3 | `compliance-engine/backend/main.py:309` | `_check_sync_token` query fallback (`?token=`); `X-Sync-Token` header path already exists | MED |
| 4 | `compliance-engine/backend/refresh_shopify_token.py:27` | hardcoded `client_secret`; DB password hardcoded `:5` | MED |

Frontend: 0 secrets in URLs. No other `/opt/shopify-project` file injects tokens into a URL.
Root cause: orchestrator→backend hand-off of the freshly-exchanged token uses the query string;
backend accepts it there. The token must travel once (separate DBs), but not in the URL.

## Deploy topology (confirmed)
- Build source = `/opt/shopify-project/{shopify-orchestrator,compliance-engine}` (host file md5 == running container md5).
- orchestrator: Dockerfile `COPY . .` + `vite build`; server runs `tsx server/index.ts` (no tsc) → auth.ts edit needs image rebuild.
- compliance-backend: code baked in image, no volume mounts → needs `docker compose up --build --no-deps compliance-backend`.
- **Windows `compliance-engine` is a DIVERGENT revision** (register-webhooks at line 360, has bigcommerce/woocommerce, lacks the deployed Phase1/2 patches). Fix goes to the VPS tree; local branch needs the same fix/merge separately.

## Fix plan (in required order)

### P1 — A: stop the primary leak  ← AUTHORIZED
- `auth.ts`: send `{shop, access_token, refresh_token}` as a JSON POST **body**; drop `URLSearchParams`.
- `webhooks.py`: replace the 3 scalar query params with one Pydantic `RegisterWebhooksBody`; drop the
  `else: raise HTTPException(400 ...)` read path (pydantic → 422 on missing fields). `BaseModel` already imported.
- Verification: pytest regression — POST JSON body → 200; POST query-only → 422; assert no credential in the request URL.

### P2 — C: token-refresh safety
- Remove hardcoded `client_secret`/DB password → `os.getenv("SHOPIFY_API_SECRET")` / `os.getenv("DB_PASSWORD_URLENC")`
  (both keys already exist in `.env` — confirmed).
- **Fix the unscoped refresh**: `SELECT ... WHERE platform='shopify' LIMIT 1` is not shop-safe; make it shop-scoped
  and keep a `updated_at` optimistic guard. The `rowcount==0` "concurrent update" message is currently misleading.

### P3 — B: remove the `?token=` fallback
- Migrate the external Google Apps Script caller (`leads_sheet_sync.gs`) to `X-Sync-Token` and verify.
- Only then delete `or request.query_params.get("token","")` in `main.py:309`.

### P4 — D: log/artifact hygiene
- Preserve evidence to a restricted location before purging; purge the compliance-backend json log.
- Add bounded rotation to compose for all services:
  `logging: {driver: json-file, options: {max-size: "10m", max-file: "3"}}`.
- `Remove-Item` session leftovers (`/tmp/phase2c-new.py`, other `/tmp/*.sh|py`); `chmod 600` backup `project.env`.

## Rotate after transport fix is deployed + verified (do not do now)
1. Re-run OAuth for a fresh access+refresh pair; verify the **old** access token is rejected.
2. Rotate `SHOPIFY_API_SECRET` in the Partner dashboard → update `.env` + refresh script.
3. Regenerate `LEADS_SYNC_TOKEN` → update caller.
4. Retest: read-only Admin API call + webhook delivery + HMAC signature validation.

## Precautions
- Treat exposed Shopify tokens + the earlier-exposed app secret as **compromised** regardless of log removal.
- Non-negotiable: multi-shop refresh query must stay shop-scoped (`LIMIT 1` across all shops is unsafe).
- No credential values printed in any command, chat, or report.

## Out of scope / not yet authorized
- B, C, D; log purge; credential rotation; image rebuild/deploy.
