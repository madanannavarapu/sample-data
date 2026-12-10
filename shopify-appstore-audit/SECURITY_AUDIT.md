# SECURITY AUDIT — NiaDat Compliance Engine

**Scope:** `compliance-engine/`, `shopify-orchestrator/`, deployment configuration.
**Method:** source review + nginx routing analysis + dependency inspection. No production traffic was sent; no data was modified.
**Secrets policy:** locations are cited; values are withheld everywhere.

---

## 1. Summary

| Severity | Count |
|---|---|
| CRITICAL | 7 |
| HIGH | 6 |
| MEDIUM | 7 |
| LOW | 4 |

Two of the critical findings (S-01, S-02) are sufficient on their own to justify removing the app from the App Store independent of 2.2.1. They are also reportable security defects toward merchants, because the affected systems hold live Admin API tokens and customer personal data.

---

## 2. CRITICAL

### S-01 — Unauthenticated disclosure of Shopify access and refresh tokens
**Severity:** CRITICAL · **Req:** 3.1

**Location:** `shopify-orchestrator/server/routes/auth.ts:136-147`
**Reachable at:** `GET https://niadat.com/auth/token?shop=<any-installed-shop>.myshopify.com`

```ts
router.get('/auth/token', async (req, res) => {
  const shop = req.query.shop as string;
  ...
  res.json({ shop, access_token: shopRecord.accessToken,
             refresh_token: shopRecord.refreshToken, ... });
});
```

No authentication, no session validation, no rate limit. Any party who knows or guesses a shop domain receives a live Admin API token and its refresh token.

**Reproduction (safe, non-destructive):** send the request with any shop domain known to be installed; observe a JSON body containing `access_token`. Do not log the value.

**Impact:** full read of that merchant's customer and order data (`read_customers`, `read_orders`), and the ability to write customers (`write_customers`). Persistent access via the returned refresh token.

**Correction:** delete the endpoint. Tokens must never be returned to a client. If an internal consumer needs the token, it belongs server-side behind a service credential.

**Verification:** `grep -rn "access_token" server/routes` returns no HTTP-response path outside the OAuth exchange; endpoint returns 404.

---

### S-02 — `?shop=` is an authentication bypass for the entire orchestrator API
**Severity:** CRITICAL · **Req:** 1.1.1, 2.2.*

**Location:** `shopify-orchestrator/server/middleware/validate-session.ts:29-59`

```ts
const shop = req.query.shop as string;
...
const shopRecord = await prisma.shop.findUnique({ where: { myshopifyDomain: shop } });
if (!shopRecord || !shopRecord.accessToken) return res.status(401)...
(req as any).shop = shop;
next();
```

The middleware never verifies an App Bridge session token. The JWT branch (`:9-27`) only accepts tokens signed with the app's own `JWT_SECRET`. Every ordinary embedded request therefore authorises purely on a query parameter — `GET /orchestrator/api/dsr?shop=victim.myshopify.com` returns that shop's DSRs (names, emails) to any caller on the internet.

**Client-side confirmation:** `frontend/src/api/shopify.ts:11-15` appends `shop=` to every request; `fetchJson` sends the App Bridge token in `Authorization`, but the server ignores it and uses the query parameter.

**Reproduction:** request any `/orchestrator/api/*` route with a known installed domain and no `Authorization` header.

**Impact:** cross-tenant read (and, for POST routes, write) of every installed merchant's data: consent records with emails, IPs and user agents; DSR records; app inventory.

**Correction:** verify the App Bridge session token on every request (`jwt.verify(token, API_SECRET, { audience: API_KEY })`, check `dest` sanity, extract shop from `dest`), and derive the shop exclusively from the token. Remove the `?shop=` branch entirely.

**Verification:** an unauthenticated request with only `?shop=` returns 401.

---

### S-03 — Tokens in query strings, and an unauthenticated endpoint that accepts them
**Severity:** CRITICAL · **Req:** 3.1

**Locations:**
- `shopify-orchestrator/server/routes/auth.ts:118-126` — after OAuth, calls
  `POST ${COMPLIANCE_ENGINE_URL}/webhooks/shopify/register-webhooks?shop=…&access_token=…&refresh_token=…`
- `compliance-engine/backend/routers/webhooks.py:360-391` — that endpoint is **unauthenticated** and, given `shop` + `access_token`, upserts them into `connector_connections` for `DEFAULT_ORG`.

**Impact:** (a) both tokens are written to nginx access logs, application logs and any proxy in the path; (b) any anonymous caller can overwrite the stored Shopify credential, replacing the legitimate connection with their own shop/token — a credential-injection attack that would redirect all Shopify reads to an attacker-controlled store.

**Reproduction (safe):** inspect nginx access log format in `nginx.conf` (default combined log includes the full query string). Do not replay with a real token.

**Correction:** pass credentials in a body over an authenticated channel; require a shared service secret or mTLS between orchestrator and backend; never log query strings on `/webhooks/*`; rotate the token that has already been transmitted this way.

**Verification:** grep for `access_token` in URL construction returns nothing; endpoint rejects unauthenticated calls.

---

### S-04 — Live Shopify client secret and database password hardcoded in source
**Severity:** CRITICAL · **Req:** 3.1

**Locations:**
- `compliance-engine/backend/refresh_shopify_token.py:27` — `client_secret` literal (value withheld).
- `compliance-engine/backend/refresh_shopify_token.py:5` — PostgreSQL password literal.
- `compliance-engine/backend/seed_regulations.py:4` — PostgreSQL password literal.

**Context:** `.omo/plans/shopify-credential-exposure-fix.md` (2026-10-19) already lists this secret as compromised and proposes rotation. The secret is **still present** in the source tree at audit time. The plan also documents prior token exposure in the `register-webhooks` query string (S-03) — also still present.

**Impact:** anyone with repository or filesystem access can issue OAuth token exchanges and refresh-token grants for the app. Combined with S-03's logged tokens, the practical compromise is total.

**Correction:** rotate `SHOPIFY_API_SECRET`, invalidate existing refresh tokens, move to environment variables, purge history, and add a pre-commit secret scan (gitleaks/trufflehog). Treat the current trees as public.

**Verification:** `grep -rn "shpss_"` returns nothing; `git status` shows no `.env` tracked; rotation confirmed in Partner Dashboard.

---

### S-05 — Unauthenticated personal-data endpoint
**Severity:** CRITICAL · **Req:** 3.1, protected customer data

**Location:** `compliance-engine/backend/routers/debug.py` (entire file)

```python
router = APIRouter(prefix="/debug")
DEFAULT_ORG = "00000000-0000-0000-0000-000000000001"

@router.get("/state")
def get_state():
    consents_result = get_consents(DEFAULT_ORG, limit=100)
    dsrs_result = get_dsr_requests(DEFAULT_ORG, limit=100)
    return {...}
```

**Reachable at:** `GET https://niadat.com/api/debug/state` (nginx `location /api/` strips the prefix).

Returns up to 100 consent records (email, IP address, user agent, consent history) and 100 DSR records (email, request type, status) with no authentication.

**Impact:** direct PII disclosure to the open internet, on a privacy-compliance product. This is the kind of finding that becomes a breach notification.

**Correction:** delete the module and its router registration (`main.py:78`, `:233`).

**Verification:** route returns 404.

---

### S-06 — Unauthenticated server-side request forgery
**Severity:** CRITICAL

**Locations:**
- `compliance-engine/backend/routers/deep_scan.py:16-44` — `POST /deep-scan/scan`, no auth dependency.
- `compliance-engine/backend/services/site_fetch.py` — fetches any URL, no host validation.
- `compliance-engine/backend/services/deep_scanner.py`, `browser_fallback.py` — Playwright navigation, no host validation.
- **`url_guard.py` does not exist anywhere in the repository** (verified by recursive search). The previously raised "url_guard" concern is not fixed; the module was never added.

**Reachable at:** `POST https://niadat.com/api/deep-scan/scan` with `{"url": "http://db:5432/"}` or `http://compliance-backend:8000/health`.

**Impact:** the backend container shares a Docker network with `db`, `orchestrator-db`, `compliance-backend` and `shopify-orchestrator` (`docker-compose.yml`). An unauthenticated external caller can drive a headless browser and an HTTP client against internal services — database probing, metadata endpoints, internal admin routes — and can consume unbounded compute via repeated scans.

**Correction:** require authentication; enforce an egress allowlist (block RFC1918, link-local `169.254.0.0/16`, loopback, and the Docker service names); resolve DNS and validate the resolved IP, not just the hostname; disable `BROWSER_FALLBACK_ENABLED` / `BROWSER_INTERACT_ENABLED` (currently `"1"` in `docker-compose.yml:52-53`) unless strictly needed.

**Verification:** `curl -X POST .../api/deep-scan/scan -d '{"url":"http://127.0.0.1:8000/health"}'` returns 400/403.

---

### S-07 — Cross-tenant credential fallback
**Severity:** CRITICAL · **Req:** protected customer data

**Location:** `compliance-engine/backend/services/shopify_admin.py:34-59`

```python
result = db.table("connector_connections").select("access_token") \
    .eq("platform","shopify").eq("metadata->>'shop_domain'", shop_domain).limit(1).execute()
if not rows:
    result = db.table("connector_connections").select("access_token, metadata") \
        .eq("platform","shopify").limit(1).execute()   # <-- no domain filter
...
return rows[0].get("access_token")
```

When no connection matches the requested domain, the function returns the token of the **first** Shopify connection in the table, without checking which shop it belongs to.

**Impact:** a request nominally for shop A is served with shop B's Admin API token. Customer data returned would belong to the wrong merchant. This is a data-protection incident waiting for a trigger.

**Correction:** remove the fallback. No token unless the domain matches exactly. Return `None` and log a scoped miss.

**Verification:** unit test asserting `_get_access_token("unknown.myshopify.com") is None` when another shop is connected. (A test currently asserts the opposite — `tests/test_shopify_admin.py:79` `test_fallback_to_any_shopify_connection`.)

---

## 3. HIGH

### S-08 — Single-org collapse of all merchant data
**Location:** `compliance-engine/backend/routers/webhooks.py:711`, `routers/debug.py:7`; 22 `DEFAULT_ORG` usages across the backend.

Every Shopify connection, webhook event, consent record and DSR from every installing merchant is written under one hardcoded organisation UUID. The OAuth `state` binds an `org_id` (`webhooks.py:117-145`) but the write path discards it in favour of `DEFAULT_ORG` (`:376`, `:382-386`).

**Impact:** no tenant isolation for the Shopify data path. One merchant's customer records are visible to any other authenticated user of the platform.

**Correction:** carry the bound `org_id` from the validated state through to persistence; add a scope check on every read.

### S-09 — Broken authorisation in `connectors`
**Location:** `compliance-engine/backend/routers/connectors.py:20-45`
`GET /webhook/configs?org_id=<any>` and `POST /webhook/configs?org_id=<any>` are unauthenticated and take the organisation from the query string. `config_json` is returned verbatim. Whether it contains secrets for Slack/Shopify connectors is **UNVERIFIED**, but the endpoint is an unauthenticated cross-org read and write either way.
**Correction:** require auth, derive `org_id` from the token, and redact secret fields on read.

### S-10 — Webhook signature validation is structurally broken in the orchestrator
**Location:** `shopify-orchestrator/server/index.ts:33` applies `express.raw()` to `/webhooks`; `routes/webhooks.ts:9` then does `JSON.stringify(req.body)` where `req.body` is a `Buffer`. The serialised form is `{"type":"Buffer","data":[...]}`, not the raw payload, so `shopify.webhooks.validate` cannot match the HMAC.
**Impact:** orchestrator webhooks are rejected (401) or mis-verified; inventory ingestion via `bulk_operations/finish` never fires.
**Correction:** pass the Buffer directly as `rawBody`; do not stringify. Add a test with a signed fixture.

### S-11 — Uninstall cleanup is incomplete (data-retention breach)
**Locations:** `shopify-orchestrator/server/routes/webhooks.ts:42-50` deletes only `prisma.app`; `shopify.app.toml:52` routes `app/uninstalled` to `/webhooks/shopify/uninstall` (Python), so this handler is dead code anyway.
Consent records, DSR records (with emails), findings, permissions, scores, evidence, incidents, negotiations and agent executions are retained indefinitely.
**Impact:** contradicts the published privacy policy ("delete all store-specific data within 30 days", `main.py:426`) and Requirement 3.1.
**Correction:** implement a single uninstall routine that purges every shop-scoped table, invoked from the URI that is actually registered.

### S-12 — GDPR redact leaves customer payloads behind
**Location:** `compliance-engine/backend/routers/webhooks.py:604-617` anonymises `dsr_requests`, `consent_records`, `activity_logs`. It does **not** touch `webhook_events`, which stores full customer payloads (`:452-458`, including email and name) and is the table populated by the sync path.
**Impact:** a "completed" erasure leaves the customer's name and email in the database. This is a compliance failure in the app's own core promise.
**Correction:** enumerate every table holding customer identifiers and erase all of them; assert completeness in a test.

### S-13 — No version control on either Shopify repository
**Location:** workspace root. `git ls-files` → 30 files, all from an unrelated Vedic astrology project; `origin` → `madanannavarapu/vedic-astrology`. No nested `.git` in `compliance-engine/`, `shopify-orchestrator/`, `woocommerce-plugin/`.
**Impact:** no audit trail, no reproducible build, no way to identify the reviewed commit, no way to diff a fix, no secret-scanning history. Undermines every other assurance claim, including this audit's.
**Correction:** initialise repositories (or restore them from the VPS), commit the exact submitted tree, tag it, and record the tag in the submission.

---

## 4. MEDIUM

| ID | Finding | Location | Note |
|---|---|---|---|
| S-14 | CORS reflects any origin with credentials | `shopify-orchestrator/server/index.ts:28` `cors({ origin: true, credentials: true })` | Any site can issue credentialed requests to the orchestrator; combined with S-02, an attacker page can read merchant data if a session cookie is present |
| S-15 | `.env` with live secrets in a OneDrive-synced folder; orchestrator image copies it | `shopify-orchestrator/.env`, `Dockerfile` `COPY . .`, no `.dockerignore` in that directory (only `compliance-engine/.dockerignore` exists) | Secrets baked into the image layer and replicated by cloud sync |
| S-16 | OAuth `state` verification is conditional | `routes/auth.ts:58-65` `if (state && storedState)` | A callback without the state cookie performs no CSRF check; `shop` is also not validated as `*.myshopify.com`, and is interpolated into the authorize URL (`:22`) |
| S-17 | 28 routers expose all endpoints with no auth dependency | `audit`, `connectors`, `debug`, `deep_scan`, `exports`, `public_scan`, `scan_unified`, `traceability`, `widget`, all 8 `*_validation` routers, `lead_intelligence`, `regulatory_feed`, `file_intelligence`, `local_audit`, `network_scanner`, `chrome_extension`, `automation_coverage`, `email_inbound`, `report` | Several are public by design (scan, widget); several are not (`exports`, `connectors`, `traceability`, `lead_intelligence`). Per-endpoint data exposure is UNVERIFIED |
| S-18 | Inbound email webhook unauthenticated | `routers/email_inbound.py:11-30` | No signature check; writes attacker-controlled content to `email_drafts` |
| S-19 | Test-store default in production routes | `routers/webhooks.py:149`, `:165` default `shop="compliance-engine-test-store"` | Test scaffolding reachable in production |
| S-20 | `webhookSubscriptionCreate` registered only for `app/*` topics | `services/shopify_admin.py:260-269` | Manifest (`shopify.app.toml:31-53`) declares `orders/*` and `customers/*` subscriptions that this client neither creates nor can create without protected-data approval — manifest and code disagree |

## 5. LOW

| ID | Finding | Location |
|---|---|---|
| S-21 | CSP allows `'unsafe-inline'` and `'unsafe-eval'` | `compliance-engine/backend/main.py:159` |
| S-22 | `frame-ancestors 'none'` + `X-Frame-Options: DENY` on the Python app | `main.py:164`, `:169` — correct for a standalone site, incompatible with any embedded surface corralled through `/api`; documents an unresolved architectural split |
| S-23 | JWT fallback secret when env missing | `shopify-orchestrator/server/routes/auth.ts:10` `'orchestrator-dev-secret-change-in-prod'` |
| S-24 | Rate limiting can be globally disabled by environment | `main.py:128` `enabled=not os.environ.get("DISABLE_RATE_LIMITING")` |

---

## 6. Re-audit of previously flagged concerns

| Concern | Status | Evidence |
|---|---|---|
| `url_guard.py` | **UNRESOLVED — file does not exist** | recursive search returns nothing |
| Egress proxy for scanners | **ABSENT** | no proxy configuration; `site_fetch.py` uses `httpx` directly |
| Browser sandbox configuration | **UNRESOLVED** | Playwright installed in image (`Dockerfile:24`), `BROWSER_*_ENABLED=1`, no host allowlist |
| Unauthenticated deep-scan routes | **UNRESOLVED** | `routers/deep_scan.py` has no auth dependency (S-06) |
| Connector authentication | **UNRESOLVED** | `routers/connectors.py` takes `org_id` from query, no auth (S-09) |
| Connector token leakage | **UNRESOLVED at source** | `config_json` returned verbatim to unauthenticated callers (S-09) |
| Token in URL / log leak | **UNRESOLVED** | `auth.ts:118-126` unchanged (S-03) |
| Hardcoded client secret | **UNRESOLVED despite a written fix plan dated 2026-10-19** | `refresh_shopify_token.py:27` (S-04) |

The fix plan in `.omo/plans/shopify-credential-exposure-fix.md` describes exactly two of the findings above (token in query string, hardcoded secret). Neither was applied. That is documented evidence of a remediation process that produces plans but not changes.

---

## 7. Post-audit additions (2026-11-03)

Two findings added after the main pass, while re-checking the logging and deployment configuration for the containment plan. They are listed here rather than renumbered into the sections above so the original pass stays auditable.

### S-25 — No durable access logs, and no real client IP
**Severity:** HIGH · **Req:** 3.1; incident-response capability

**Locations:** `shopify-orchestrator/nginx.conf` — no `log_format`, no `access_log`, no `set_real_ip_from` / `real_ip_header` (verified by grep; `$remote_addr` appears only in `proxy_set_header`). `shopify-orchestrator/docker-compose.yml:91-105` — no `logging:` driver and no log volume for the nginx service. Cloudflare proxying is documented in `compliance-engine/AGENTS.md`.

**Behaviour:** nginx writes to container stdout, which Docker stores with the default `json-file` driver in the container's own directory. Recreating the container (`docker compose up -d --build`, a restart with a new image, or `docker compose down`) discards them. Because Cloudflare terminates the client connection and nginx has no real-IP module configured, `$remote_addr` is a **Cloudflare edge IP** — the actual client address exists only in `CF-Connecting-IP` / `X-Forwarded-For`, which nothing logs.

**Impact:** for the four credential and PII exposures, the question "was this endpoint accessed, and from where?" **cannot be answered from origin logs.** That is precisely the fact that determines Shopify, contractual and DPDP notification obligations. The evidence needed to decide whether this is an incident or a latent defect does not currently persist.

**Correction:** export the current logs before any redeploy; enable and export Cloudflare's request logs for the affected window; configure `real_ip` against Cloudflare's published ranges; move to a `json-file` driver with rotation plus a mounted volume, or ship to a log store; retain at least 90 days.

**Verification:** a request from a known address appears in retained logs with that address after a container restart, and logs survive a `docker compose up -d --build`.

**Status:** OPEN

### S-26 — The local compose file cannot be the production compose file; deployed nginx config is unverified
**Severity:** MEDIUM

**Location:** `shopify-orchestrator/docker-compose.yml:98-99` mounts `./nginx/nginx.conf` and `./nginx/html`. **No `nginx/` directory exists in `shopify-orchestrator/`** (verified). The configuration this audit read is `shopify-orchestrator/nginx.conf`.

**Behaviour:** run from this tree, Docker would create `./nginx/nginx.conf` as an empty *directory* and fail the bind mount. The compose file and nginx config in the repository therefore are not the ones running on the VPS.

**Impact:** the routing table in `FEATURE_PROVENANCE.md` §0 — `/api/` → compliance-backend, `/orchestrator/` → orchestrator, `/webhooks/` → compliance-backend — is **inferred, not verified**. Every "reachable at `https://niadat.com/api/…`" line in this report depends on it. The findings themselves do not: each affected router is unauthenticated in code regardless of which prefix or port exposes it. But the exact public URL, and therefore the blast radius of S-05/S-06/S-09, is unconfirmed.

**Correction:** copy the deployed compose and nginx config off the VPS into version control and diff them against the repository.

**Verification:** `docker compose config` resolves in the repo, and the repo's nginx config reproduces the deployed routes exactly.

**Status:** OPEN

---

## 8. What is actually good

Listed so remediation does not discard it:

- `frame-ancestors https://*.myshopify.com https://admin.shopify.com` on the orchestrator (`index.ts:21-27`).
- App Bridge CDN script correctly placed with the API-key meta tag (`frontend/index.html`).
- `expiring: 1` offline token exchange plus a refresh loop with expiry maths (`auth.ts:75`, `index.ts:84-128`).
- HMAC verification implemented and compared with `hmac.compare_digest` on the Python OAuth callback (`webhooks.py:203-222`).
- HMAC verification fails closed when no secret is configured (`connectors/adapters/shopify.py:20-27`).
- GraphQL-only Admin API client with correct pagination and money/consent mapping (`shopify_admin.py`).
