# FINDINGS REGISTER — NiaDat Compliance Engine

**Consolidated register of all findings from this audit.**
Audit date: 2026-11-03 · Scope: `compliance-engine/`, `shopify-orchestrator/`, `woocommerce-plugin/`, deployment configuration.
Cross-references: `SECURITY_AUDIT.md` (S-series detail), `REQUIREMENT_MATRIX.md`, `FEATURE_PROVENANCE.md`.

**ID scheme.** `F-nn` = functional, policy or submission finding. `S-nn` = security finding. Where one defect has both dimensions it appears **once**, with both IDs, to prevent double-counting.

**Status vocabulary.** `OPEN` — defect present in the current tree. `OPEN-PLAN` — a written remediation plan exists and was not applied. `UNVERIFIED` — evidence unavailable (Partner Dashboard, production host, live store). `CLOSED` — fix observed and verified. **No finding is CLOSED.**

---

## 1. Register summary

| Severity | Count | Blocking a 2.2.1 resubmission? |
|---|---|---|
| CRITICAL | 10 | Yes — each independently disqualifying |
| HIGH | 22 | Yes — a reviewer will hit at least four of them |
| MEDIUM | 11 | No individually; several compound the 2.2.1 finding |
| LOW | 8 | No |
| **Total** | **51** | |

**Correction to an earlier summary:** cross-tenant token fallback was listed as HIGH in `EXECUTIVE_VERDICT.md` §5 and as CRITICAL in `SECURITY_AUDIT.md`. Canonical severity is **CRITICAL** (it serves one merchant's Admin API token to a request for another merchant). This register supersedes both.

---

## 2. CRITICAL

### F-01 — The compliance engine does not read Shopify
- **Category:** product authenticity / policy
- **Requirement:** 2.2.1 (and the whole "Functionality" section)
- **Location:** `shopify-orchestrator/server/services/compliance-scanner.ts:126-133`; rules `:19-124`
- **Behaviour:** `runBuiltInComplianceScan` resolves the shop row, then loads `prisma.app.findMany({ where: { shopId: shop.id }, include: { permissions: true, events: true } })`. Every rule evaluates that array. No Shopify client is referenced anywhere in the file. A store with a live token and a store with no token produce identical output.
- **Reproduction:** with the app installed, delete `Shop.accessToken` and run `POST /api/compliance/scan`. Result is unchanged: same findings, same counts, HTTP 200. (Static proof: the token is never read on this path.)
- **Evidence:** the file imports `prisma` only (`:1`); repo-wide grep for `shopify.clients` in `server/services/` returns `bulk-operations.ts` exclusively.
- **Business impact:** this is the exact sentence in the pause notice. Resubmitting without changing it reproduces the rejection.
- **Correction:** rewrite the scan to source its inventory from the Admin API (`appInstallations` with the correct scope, plus `shop { appInstallations }` / theme / consent queries appropriate to each rule), persist the raw response, and derive findings from the persisted payload. Alternatively, drop the App Store submission (see `RESUBMISSION_DECISION.md`).
- **Verification:** install on a dev store with two known third-party apps installed; the scan must name them. Then uninstall one and re-scan; the finding must disappear. If output does not change, the requirement is not met.
- **Status:** OPEN

---

### F-04 — Admin API client pinned to retired version 2024-01
- **Category:** API compatibility / functional
- **Requirement:** supported-version policy (12 months); `REQUIREMENT_MATRIX.md` cross-cutting table
- **Location:** `compliance-engine/backend/services/shopify_admin.py:14` (`SHOPIFY_API_VERSION = "2024-01"`); asserted by `tests/test_shopify_admin.py:125`
- **Behaviour:** every GraphQL POST targets `/admin/api/2024-01/graphql.json`. Shopify supports each stable version for twelve months; 2024-01 left support in early 2025, over 20 months before this audit. `_graphql` swallows the failure and returns `None`; callers return `[]` or `False`.
- **Reproduction:** `curl https://<shop>.myshopify.com/admin/api/2024-01/graphql.json` with a valid token → unsupported-version response. (Not executed: no store or token available; the published support window is the proof.)
- **Evidence:** the version string appears in source, in the docstring `:7-9` ("verified against the live store (API 2024-01)"), and in the test assertion.
- **Business impact:** every customer read, order read, webhook registration, consent read and GDPR `customerDelete` is dead. Combined with F-01, *no* Shopify data reaches the product by any route.
- **Correction:** pin to a supported version (currently the 2026 release line), centralise it in one constant consumed by both backends, and add a CI check that fails 90 days before retirement.
- **Verification:** a live call against a dev store returns 200 and a non-null body; the test asserts a response shape, not a URL string.
- **Status:** OPEN

---

### F-05 — None of the three submission repositories is under version control
- **Category:** release integrity
- **Requirement:** 3.1 (data protection/accountability), and the submission-consistency expectation generally
- **Location:** workspace root. `git ls-files` → 30 files, all from an unrelated Vedic astrology project; `origin` → `madanannavarapu/vedic-astrology`. No `.git` inside `compliance-engine/`, `shopify-orchestrator/`, `woocommerce-plugin/`.
- **Behaviour:** the trees under review have no history, no branches, no tags, no remotes. There is no record of which code was submitted, in what order it changed, or what a fix touches.
- **Reproduction:** `git -C shopify-orchestrator log` → not a git repository.
- **Evidence:** tracked-file census above; recursive `.git` search returns nothing.
- **Business impact:** the reviewed commit is unrecoverable, so nobody — including Shopify — can prove the resubmitted build fixes the reviewed defect. Every consistency claim in this audit is bounded by this. It also means no secret scanning, no reviewable diff, no rollback.
- **Correction:** recover the trees from the VPS (`/opt/shopify-project`), initialise repositories, commit the exact deployed tree, tag it, push to origin, and record the tag in the submission.
- **Verification:** `git rev-parse <tag>` resolves, and its tree hash matches an archive of the deployed container contents.
- **Status:** OPEN

---

### F-06 / S-01 — Unauthenticated disclosure of live Shopify access and refresh tokens
- **Category:** security / authentication
- **Requirement:** 3.1; protected customer data
- **Location:** `shopify-orchestrator/server/routes/auth.ts:136-147`
- **Behaviour:** `GET /auth/token?shop=<domain>` looks up the `Shop` row and returns `access_token`, `refresh_token` and expiry in the JSON body. No auth, no session check, no rate limit.
- **Reproduction:** request the endpoint for any installed shop domain; the response contains a usable Admin API token. Safe non-destructive form: send it with a non-existent domain and observe the lookup path; do **not** log a real token.
- **Evidence:** handler body as cited; route mounted at `/` (`index.ts:47`) and reachable through `nginx.conf` `location /auth`.
- **Business impact:** full read of that merchant's customers and orders, write access to customers, and persistent access via the refresh token. This is a breach-notification-grade defect on a product that sells privacy compliance.
- **Correction:** delete the endpoint. Tokens never leave the server. Rotate every token that may have been issued through it.
- **Verification:** endpoint returns 404; grep shows no HTTP response path containing `accessToken`.
- **Status:** OPEN

---

### F-07 / S-02 — `?shop=` authenticates every `/api/*` request
- **Category:** security / authorisation, tenant isolation
- **Requirement:** 1.1.1; 2.2.*
- **Location:** `shopify-orchestrator/server/middleware/validate-session.ts:29-59`; client half at `frontend/src/api/shopify.ts:3-15`
- **Behaviour:** the middleware reads `req.query.shop`, loads the `Shop` row, and if a row with a non-empty `accessToken` exists, sets `req.shop` and calls `next()`. The App Bridge session token is never verified on this path — only `/api/auth/me` verifies one (`routes/auth.ts:212-228`). Any unauthenticated caller who knows or guesses a shop domain can read that shop's DSRs (names, emails), consent records (emails, IPs, user agents) and inventory, and can POST to mutating routes.
- **Reproduction:** `GET https://niadat.com/orchestrator/api/dsr?shop=<installed-domain>` with no `Authorization` header.
- **Evidence:** middleware body; client appends `shop=` to every request (`api/shopify.ts:11-15`); `jwt.verify` appears only in `routes/auth.ts`.
- **Business impact:** cross-tenant PII exposure to the open internet, on an app that stores customer data under a protected-data declaration.
- **Correction:** verify the session token on every request (`jwt.verify(token, API_SECRET, { audience: API_KEY })`), derive the shop from the token's `dest`, and delete the `?shop=` branch.
- **Verification:** an unauthenticated request carrying only `?shop=` returns 401 on every route; add a negative test per route.
- **Status:** OPEN

---

### F-08 / S-03 — Shopify credentials travel in query strings, and the receiver accepts them unauthenticated
- **Category:** security / credential handling
- **Requirement:** 3.1
- **Location:** sender `shopify-orchestrator/server/routes/auth.ts:118-126`; receiver `compliance-engine/backend/routers/webhooks.py:360-391`
- **Behaviour:** after OAuth, the orchestrator calls `${COMPLIANCE_ENGINE_URL}/webhooks/shopify/register-webhooks?shop=…&access_token=…&refresh_token=…`. The receiver requires no authentication and, on receiving `shop` + `access_token`, upserts them into `connector_connections` under `DEFAULT_ORG`.
- **Reproduction:** (a) inspect the nginx access log format in `nginx.conf` — the default combined format records the full query string, so tokens are on disk; (b) `POST` the endpoint with any `shop`/`access_token` pair and observe the credential being overwritten. Do not execute (b) against a live token.
- **Evidence:** both call sites; `.omo/plans/shopify-credential-exposure-fix.md:23-24` already lists these as HIGH.
- **Business impact:** tokens persisted in logs and proxies, plus a credential-injection primitive — an attacker can replace the stored connection with their own store, redirecting all subsequent Shopify reads.
- **Correction:** POST credentials in a body over an authenticated channel (shared service secret or mTLS), purge existing logs, rotate both tokens.
- **Verification:** no `access_token` in URL construction anywhere; endpoint rejects unauthenticated calls; log sample contains no token.
- **Status:** OPEN-PLAN (plan dated 2026-10-19, never applied)

---

### F-09 / S-05 — Unauthenticated endpoint returns consent and DSR personal data
- **Category:** security / data protection
- **Requirement:** 3.1; protected customer data
- **Location:** `compliance-engine/backend/routers/debug.py` (whole file, 22 lines); registered at `main.py:78`, `:233`
- **Behaviour:** `GET /debug/state` returns up to 100 consent records (email, IP address, user agent, history) and 100 DSR records (email, type, status) for `DEFAULT_ORG`. No auth dependency.
- **Reproduction:** `GET https://niadat.com/api/debug/state` — nginx routes `/api/` to this backend with the prefix stripped.
- **Evidence:** file contents; router inventory shows `debug` with 1 endpoint and 0 auth dependencies.
- **Business impact:** direct PII disclosure to the open internet. Reportable.
- **Correction:** delete the router and its registration.
- **Verification:** route returns 404.
- **Status:** OPEN

---

### F-10 / S-06 — Unauthenticated SSRF with no URL guard
- **Category:** security / infrastructure
- **Requirement:** 3.1
- **Location:** `compliance-engine/backend/routers/deep_scan.py:16-44`; `services/site_fetch.py` (whole file); `services/deep_scanner.py`; `services/browser_fallback.py`. **`url_guard.py` does not exist** (recursive search).
- **Behaviour:** `POST /deep-scan/scan` accepts any `url`, then drives `httpx` and a Playwright Chromium instance at it. No scheme check, no host allowlist, no private-range block, no DNS-resolution check.
- **Reproduction:** `POST /api/deep-scan/scan {"url":"http://compliance-backend:8000/health"}` or `http://db:5432/`. Not executed against production.
- **Evidence:** the three service files contain zero references to `localhost`, `127.0.0.1`, `169.254`, `ip_address`, `is_private` or any allowlist. `docker-compose.yml` places this container on the same bridge network as both databases and both app containers. `BROWSER_FALLBACK_ENABLED`/`BROWSER_INTERACT_ENABLED` are `1` (`:52-53`).
- **Business impact:** an anonymous internet caller can probe internal services and metadata endpoints, and can burn unbounded CPU with repeated scans.
- **Correction:** require auth; egress allowlist blocking RFC1918, link-local and loopback; validate the **resolved** IP; disable the browser flags unless required; add a per-caller quota.
- **Verification:** requests to `127.0.0.1`, `169.254.169.254` and `db` return 400/403; unit test with a fake resolver.
- **Status:** OPEN

---

### F-11 / S-04 — Live Shopify client secret and database password committed in source
- **Category:** security / secrets
- **Requirement:** 3.1
- **Location:** `compliance-engine/backend/refresh_shopify_token.py:27` (client secret), `:5` (PostgreSQL password); `compliance-engine/backend/seed_regulations.py:4` (PostgreSQL password)
- **Behaviour:** literal credentials in tracked-equivalent source. Values are withheld from every report in this directory.
- **Reproduction:** read the cited lines. Do not copy the values into any tooling, ticket or transcript.
- **Evidence:** grep for `shpss_` and `password\s*=\s*'…'` returns these files. `.omo/plans/shopify-credential-exposure-fix.md:26` already lists them; the plan was never applied.
- **Business impact:** anyone with filesystem or sync access (the tree sits in a OneDrive-synced folder) can perform OAuth token exchanges and refresh grants for the app.
- **Correction:** rotate `SHOPIFY_API_SECRET` in the Partner Dashboard, invalidate refresh tokens, move to environment variables, purge history, add a pre-commit secret scanner.
- **Verification:** `grep -rn "shpss_"` empty; rotation confirmed in Partner Dashboard; scanner active in CI.
- **Status:** OPEN-PLAN

---

### F-12 / S-07 — Cross-tenant token fallback
- **Category:** security / tenant isolation
- **Requirement:** protected customer data
- **Location:** `compliance-engine/backend/services/shopify_admin.py:34-59`
- **Behaviour:** `_get_access_token(shop_domain)` first queries by `metadata->>'shop_domain'`. If no row matches, it queries `connector_connections WHERE platform='shopify' LIMIT 1` **with no domain filter** and returns that token. A request for shop A is served with shop B's credential.
- **Reproduction:** unit-level — call `_get_access_token("unknown.myshopify.com")` with one other shop connected; observe a token returned. The existing test `test_fallback_to_any_shopify_connection` (`tests/test_shopify_admin.py:79`) asserts this behaviour as correct.
- **Evidence:** the fallback branch as cited; the test that enshrines it.
- **Business impact:** customer data returned to the wrong merchant, and a wrong-merchant write on the `customerDelete` path. Data-protection incident with a trivial trigger.
- **Correction:** delete the fallback; return `None` and log a scoped miss. Invert the existing test to assert `None`.
- **Verification:** the inverted test passes; no code path returns a token without an exact domain match.
- **Status:** OPEN

---

## 3. HIGH

### F-02 — Inventory refresh requires an ungranted scope and can never return data
**Category:** functional / scope · **Req:** 2.2.1, 3.2
**Location:** `shopify-orchestrator/server/services/bulk-operations.ts:4-25` (query), `:32` (call), `:144-145` (inventory write); scope list at `shopify.app.toml:8`, `config.ts:10`, `docker-compose.yml:83`
**Behaviour:** the only Shopify-sourced inventory path issues `query { appInstallations(first: …) }`. That root requires the protected `read_apps` scope. The app requests `read_customers,write_customers,read_orders`. The call returns an error; `ingestAppInstallations` is never reached with real data.
**Reproduction:** run `POST /api/apps/refresh` on a dev store and capture the GraphQL error; then confirm `SELECT count(*) FROM "App"` is unchanged.
**Evidence:** query text vs scope list; the call is the sole `shopify.clients` usage in the backend apart from the webhook validator.
**Impact:** the flagship feature has no data supply. Every populated inventory seen to date came from `seed-demo.ts` or the manual form.
**Correction:** add `read_apps` **and justify it in the listing**, or replace the inventory with a source that does not need it (`appInstallations` is the only root that enumerates installed apps, so if the feature stays, the scope must). Then wire the ingest to a verified response.
**Verification:** refresh on a store with known apps produces rows whose names match the admin UI; removing an app removes the row.
**Status:** OPEN

### F-03 — Email/password registration fabricates a shop and issues a working JWT
**Category:** authentication / product authenticity · **Req:** 2.3.2, 2.2.1
**Location:** `shopify-orchestrator/server/routes/auth.ts:151-179`
**Behaviour:** `POST /api/auth/register` accepts email + password, creates a `Shop` with `myshopifyDomain: '<name>.webapp.local'` and `accessToken: 'web-token'`, creates a `User`, and returns a JWT. Every `/api/*` route then authorises that session.
**Reproduction:** register; call `/api/dashboard/score`; a full dashboard renders with no Shopify store.
**Evidence:** handler body; `JWT_SECRET`-signed token accepted by `validate-session.ts:9-27`.
**Impact:** a first-class "use this without Shopify" product surface, plus a login form a reviewer will find. This is the single most direct proof of the 2.2.1 finding.
**Correction:** delete the endpoint, the `User` model's non-Shopify path, `AuthPage`, and the `webapp.local` domain convention. If a non-Shopify edition is wanted, it must be a separate product with a separate listing decision.
**Verification:** route returns 404; no code path creates a `Shop` without an OAuth exchange.
**Status:** OPEN

### F-13 / S-08 — All merchant data collapses into one hardcoded organisation
**Category:** tenant isolation · **Req:** protected customer data
**Location:** `compliance-engine/backend/routers/webhooks.py:711` (`DEFAULT_ORG`), used at `:376`, `:382-386` and 20 other sites; `routers/debug.py:7`
**Behaviour:** OAuth state binds a real `org_id` (`:117-145`) and the callback validates it (`:132-145`), then the write path discards it and persists under `DEFAULT_ORG`. Every installing merchant shares one tenant.
**Reproduction:** connect two dev stores; both `connector_connections` rows carry the same `organization_id`.
**Evidence:** the `state` payload contains `org_id`; the persistence code does not reference it.
**Impact:** no isolation on the Shopify data path; one merchant's customers are visible to any authenticated user of the platform.
**Correction:** carry the validated `org_id` through to every write; scope every read by it.
**Verification:** two connected stores produce two distinct `organization_id` values; a read scoped to A returns nothing belonging to B.
**Status:** OPEN

### F-14 — Manual myshopify domain entry at `/install`
**Category:** policy / installation · **Req:** **2.3.1**
**Location:** `frontend/src/components/InstallPage.tsx:45-57` (TextField + help text), `:6-15` (`normalizeShop`), `:21-28` (redirect to `/auth?shop=`); route at `App.tsx:21`
**Behaviour:** the install page asks the merchant to type a store name or domain, normalises it to `*.myshopify.com`, and starts OAuth. Requirement 2.3.1 forbids exactly this.
**Reproduction:** open `https://niadat.com/orchestrator/install`.
**Evidence:** component source; the help text literally reads "e.g. mystore" or full domain.
**Impact:** independent, unambiguous violation — a second rejection reason queued behind 2.2.1.
**Correction:** delete the page and the route. Installation must begin from Shopify (App Store listing or `shopify app deploy` managed install link).
**Verification:** `/install` returns 404; no UI path accepts a merchant-typed domain.
**Status:** OPEN

### F-15 — DSR anonymisation, completion and notification are simulated
**Category:** functional / listing accuracy · **Req:** 1.1.4, 2.1.3, 4.3.3
**Location:** `shopify-orchestrator/server/services/dsr-service.ts:79-105`
**Behaviour:** `anonymize` writes a log line and a timestamp; `notifyCustomer` writes a log line and `notifiedAt`; `complete` sets status. No Shopify `customerDelete`/`customerUpdate`, no email dispatch, no record modification.
**Reproduction:** create a DSR, run "anonymize", then look up the customer in the store — unchanged.
**Evidence:** handlers contain `console.log` and `prisma.update` only; no transport import in the file.
**Impact:** the app reports an erasure it did not perform. On a privacy-compliance product this is both a false claim and a regulatory hazard for the merchant.
**Correction:** implement the erasure against the Admin API (or remove the feature from the UI and the listing), send real email, and make "completed" contingent on a verified provider response.
**Verification:** anonymise a test customer; the store record is gone/anonymised; the audit trail contains the API response.
**Status:** OPEN

### F-16 / S-11 / S-12 — Uninstall and redact retain personal data
**Category:** data protection · **Req:** 3.1; privacy-policy commitment (`main.py:426`); mandatory webhooks
**Location:** `shopify-orchestrator/server/routes/webhooks.ts:29-57` (dead handler, deletes `prisma.app` only); `shopify.app.toml:52` routes `app/uninstalled` to the Python handler; `compliance-engine/backend/routers/webhooks.py:604-617` (redact anonymises 3 tables), `:452-458` (`webhook_events` stores full customer payloads)
**Behaviour:** uninstall leaves `Shop.accessToken`, consent records, DSRs, findings, permissions, scores and evidence. Redact does not touch `webhook_events`.
**Reproduction:** uninstall a dev store, then query both databases for the domain.
**Evidence:** handler bodies; the orchestrator's uninstall URI is not the one in the manifest, so it never executes.
**Impact:** contradicts the published 30-day deletion commitment; a "completed" erasure leaves names and emails in the database.
**Correction:** one purge routine, invoked from the URI actually registered, enumerating every shop-scoped table; assert completeness in a test.
**Verification:** the query list in `FRESH_STORE_TEST_PLAN.md` §15 returns zero for every table.
**Status:** OPEN

### F-17 — Compliance score is arbitrary
**Category:** functional / listing accuracy · **Req:** 1.1.4
**Location:** `shopify-orchestrator/server/services/dashboard-service.ts:38-54`
**Behaviour:** the overall score is computed from constants and record counts (open findings, app totals), not from the four-pillar scoring engine's output, and not from any Shopify signal. A store with no inventory receives a score.
**Reproduction:** fresh shop row, no apps → `GET /api/dashboard/score` returns a numeric score.
**Evidence:** the formula's inputs are `apps.length`, `findings.length` and literals.
**Impact:** a headline metric that cannot be substantiated; a listing/screenshot claim that fails 1.1.4 if displayed as a compliance measurement.
**Correction:** derive the score from the scoring engine over real evidence, or label it as an onboarding progress indicator.
**Verification:** the score changes only when underlying evidence changes; a store with no data shows "not assessed", not a number.
**Status:** OPEN

### F-18 — Findings duplicate on every scan
**Category:** functional / data integrity · **Req:** 2.1.1
**Location:** `shopify-orchestrator/server/services/compliance-scanner.ts:154-163`
**Behaviour:** `prisma.complianceFinding.create` is called for every finding on every scan. There is no `upsert`, no dedupe key and no "resolve previous scan" step, so counts grow linearly with scan count.
**Reproduction:** run the scan three times on an unchanged shop; `SELECT count(*) FROM "ComplianceFinding"` triples.
**Evidence:** the create call sits inside a loop with no existence check; `ComplianceRule` is upserted two lines above, showing the pattern was available.
**Impact:** the dashboard's open-findings count and the derived score drift upward with no underlying change — a data-integrity defect a reviewer can trigger in ten seconds.
**Correction:** upsert findings on `(ruleId, appId)` and close findings not re-observed in the current scan.
**Verification:** three consecutive scans on unchanged data leave the count constant.
**Status:** OPEN

### F-19 / S-09 — Connector configuration readable and writable unauthenticated
**Category:** security / authorisation · **Req:** 3.1
**Location:** `compliance-engine/backend/routers/connectors.py:20-45`
**Behaviour:** `GET`/`POST /webhook/configs?org_id=<any>` take the organisation from the query string, require no auth, and return `config_json` verbatim.
**Reproduction:** request configs for an arbitrary `org_id`.
**Evidence:** router inventory: 12 endpoints, 0 auth dependencies. Whether `config_json` contains Slack/Shopify secrets is **UNVERIFIED**, but the read/write is unauthenticated either way.
**Impact:** cross-org configuration disclosure and tampering; potential credential exposure.
**Correction:** require auth, derive `org_id` from the token, redact secret fields on read.
**Verification:** unauthenticated request → 401; `org_id` in the query is ignored.
**Status:** OPEN

### F-20 — Session tokens are not verified; JWT lives in `localStorage`
**Category:** security / authentication · **Req:** **1.1.1**
**Location:** `shopify-orchestrator/frontend/src/api/shopify.ts:7-9`; `server/middleware/validate-session.ts:7-27`; the only `jwt.verify` for App Bridge tokens is `routes/auth.ts:212-228`
**Behaviour:** the client sends `Authorization: Bearer <App Bridge token>` but only `/api/auth/me` checks it. All other routes ignore it and use `?shop=` (F-07). Separately, the client stores an application JWT in `localStorage`, which 1.1.1 explicitly disallows as a session mechanism and which fails in incognito/third-party-blocked contexts.
**Reproduction:** open the app in incognito with third-party cookies blocked; observe degraded or absent session. Inspect `localStorage` for `auth_token`.
**Evidence:** client code; server middleware; requirement text.
**Impact:** independent 1.1.1 failure, plus the mechanism that makes F-07 possible.
**Correction:** verify the session token on every request; keep no auth material in storage; rely on App Bridge.
**Verification:** incognito run matches normal run; `localStorage` empty of tokens.
**Status:** OPEN

### F-21 — `write_customers` is requested and never used
**Category:** policy / scopes · **Req:** **3.2**
**Location:** `shopify.app.toml:8`; `docker-compose.yml:83`; `config.ts:10`
**Behaviour:** the scope is declared in three places. Repo-wide grep finds it only as a string in risk-classification arrays (`compliance.ts:685`, `app-graph.ts:5`, `compliance-agent.ts:12`), placeholder text (`AppInventory.tsx:218`) and demo seed data (`seed-demo.ts:38,60`). No `customerUpdate`, `customerCreate` or any write call exists in either backend.
**Reproduction:** ask the app to do anything that requires writing a customer; nothing exists.
**Evidence:** grep results above; the only customer mutation anywhere is `customerDelete` in `shopify_admin.py:222-238`, which is a GDPR-erasure call authorised by `write_customers`-adjacent scope semantics — verify before relying on this; if it does justify the scope, the justification must appear in the listing rather than being inferred.
**Impact:** a reviewer asking "why do you need write access to my customers?" has no answer. Scopes may be reduced at Shopify's discretion, and it signals the scope list was copied rather than derived.
**Correction:** remove `write_customers` unless the DSR erasure path demonstrably requires it; if it does, document the mapping in the listing and in `REQUIREMENT_MATRIX.md`.
**Verification:** the scope table in the listing matches the call inventory in both directions.
**Status:** OPEN

### F-22 — No remediation performs a Shopify write
**Category:** functional · **Req:** 2.1.4, 5.1.5
**Location:** `server/services/remediation.ts` (status updates); `theme-cleanup.ts:41` (`isPresent: true // We'd need theme API access`); `consent-service.ts` (134 lines, no transport); `dsr-service.ts`
**Behaviour:** every "fix" is a local status change. Repo-wide grep for `metafield`, `scriptTag`, `themeFilesUpsert` or asset writes across both backends returns a single interface name (`performance-scoring.ts:51`) — no write exists.
**Reproduction:** perform any remediation the UI offers; check the store — nothing changes.
**Evidence:** the grep above; `theme-cleanup.ts` imports the Shopify client at `:1-2` and never calls it, which is the pattern 2.2.1 describes.
**Impact:** an import that resembles an integration without any operation behind it; plus a storefront consent widget that is never delivered to the storefront.
**Correction:** implement the writes the features claim (theme app extension for consent, real asset removal, customer erasure), or remove the claims.
**Verification:** remediation produces an observable change in the store, with the API response in the audit trail.
**Status:** OPEN

### F-23 — API version drifts across four surfaces
**Category:** functional / maintainability · **Req:** supported-version policy
**Location:** `compliance-engine/.../shopify_admin.py:14` (`2024-01`), `shopify-orchestrator/server/shopify.ts:11` (`ApiVersion.October24`), `shopify.app.toml:17` (`2024-10`), `prisma/schema.prisma:29` (`@default("2024-10")`)
**Behaviour:** four independently maintained version declarations. The Python one is dead (F-04); the "API version compliance" feature then reads the Prisma column — which the app itself set — and reports compliance.
**Reproduction:** `GET /api/version-compliance` returns a pass derived from a self-written field.
**Evidence:** the four locations; `routes/compliance.ts:100-128`.
**Impact:** the app audits itself against its own assertion; version drift will recur at every release.
**Correction:** one constant per backend, generated from a single source, with a CI expiry check.
**Verification:** changing the constant changes every call site; CI fails near retirement.
**Status:** OPEN

### F-24 — Manifest declares subscriptions the code never creates and may not be allowed
**Category:** functional / policy · **Req:** 2.2.*; protected customer data
**Location:** `shopify.app.toml:31-53` (declares `orders/created`, `orders/cancelled`, `orders/fulfilled`, `customers/create`, `customers/update`); `shopify_admin.py:258-307` (`register_webhooks` creates `app/*` topics only)
**Behaviour:** manifest and code disagree. The orders/customers topics require protected-customer-data approval to receive; the code neither creates nor handles them beyond a generic `POST /webhooks/{platform}`.
**Reproduction:** compare the manifest topic list to the topics the client can create.
**Evidence:** both files as cited.
**Impact:** either the deliveries are rejected (feature silently absent) or data arrives that the app is not approved to hold. Reviewers compare manifest to behaviour.
**Correction:** align the manifest with implemented, approved topics; remove the rest.
**Verification:** a test delivery for each declared topic is accepted and handled; undeclared topics are not requested.
**Status:** OPEN

### F-25 — Standalone SPA ships alongside the embedded app
**Category:** policy / submission surface · **Req:** **2.2.2**
**Location:** `frontend/src/App.tsx:22` (`*` → `StandaloneApp`), `:55-162`; components `LandingPage.tsx`, `AuthPage.tsx`; route `/install`
**Behaviour:** the same bundle serves a marketing landing page, an email/password login and an install form, plus the embedded dashboard at `/dashboard`.
**Reproduction:** open `https://niadat.com/orchestrator/` with no `shop` — a standalone product renders.
**Evidence:** routing table; the components exist and are imported.
**Impact:** a reviewer sees a web app that happens to have a Shopify route. It corroborates the 2.2.1 judgement rather than contradicting it.
**Correction:** ship only the embedded surface; move marketing to the website and login to Shopify.
**Verification:** every `/orchestrator/*` path either renders inside the admin frame or redirects to install.
**Status:** OPEN

### F-26 — Two parallel Shopify integrations, neither canonical
**Category:** maintainability / consistency · **Req:** 2.1.4
**Location:** `shopify-orchestrator/` (Prisma models `Shop`/`App`/`ConsentRecord`/`DataSubjectRequest`) vs `compliance-engine/` (raw `connector_connections`/`webhook_events`/`consent_records`/`dsr_requests`)
**Behaviour:** two separate OAuth flows, two token stores, two uninstall handlers, two consent implementations, two DSR implementations, two API-version constants, different ID conventions (cuid vs uuid) and different normalisation.
**Reproduction:** connect one store; observe two `connector`/`Shop` records with independent tokens and independent expiry.
**Evidence:** file inventories of both trees; `nginx.conf` routing splits `/api/` and `/webhooks/` to Python while the embedded UI talks to the orchestrator.
**Impact:** every future fix must be applied twice; the two halves will diverge further; a reviewer encountering one will not see the other's behaviour.
**Correction:** choose one owner for the Shopify connection and make the other a client of it.
**Verification:** one token store, one OAuth flow, one uninstall routine.
**Status:** OPEN

### F-27 — The test suite cannot detect integration failure
**Category:** assurance · **Req:** n/a (methodology)
**Location:** `compliance-engine/backend/tests/test_shopify_admin.py:3` ("All tests mock httpx and database. No real Shopify API calls."), `:28-30` (`patch("services.shopify_admin.httpx")`), `:125` (asserts the retired URL)
**Behaviour:** the Shopify tests exercise request construction against a mocked transport. They pass while the client is dead. `test_shopify_oauth_state.py` and `test_dsr_shopify_deletion.py` follow the same pattern.
**Reproduction:** change `SHOPIFY_API_VERSION` to `1999-01`; the suite still passes.
**Evidence:** the module docstring states the limitation explicitly; the assertion pins the retired URL as correct.
**Impact:** green tests are being read as integration assurance. This is the mechanism by which a dead client was reported as connected.
**Correction:** keep the unit tests, add one recorded sandbox integration run per release (`HISTORICAL_FAILURE_ANALYSIS.md` G10), and make version support a CI check rather than a hardcoded assertion.
**Verification:** deliberately breaking the version or the auth header fails a test.
**Status:** OPEN

### F-28 — Manual inventory entry is a shipped production feature
**Category:** product authenticity · **Req:** 2.2.1, 1.1.4
**Location:** `server/routes/compliance.ts:662` (`POST /api/apps/custom`); UI at `AppInventory.tsx:218`
**Behaviour:** the merchant can type an app name and its scopes into a form; the app then audits the typed data and scores it as if observed.
**Reproduction:** add a fictitious app called "Oberlo" with `write_customers`; run the scan; a high-severity finding is produced about an app that may not exist.
**Evidence:** the route; the form's placeholder text.
**Impact:** the audit output is a function of merchant input, not store state. This is the second door that makes a Shopify-free demonstration possible, and it is the only functioning inventory path (F-02).
**Correction:** if a manual inventory is genuinely wanted (e.g. for shadow-IT tracking), label it explicitly as merchant-declared and never mix it with observed data in the same score.
**Verification:** observed and declared inventory are visually and numerically separable; the score states its basis.
**Status:** OPEN

### F-29 — Schema applied with `db push` at container start; no migrations
**Category:** reliability · **Req:** 2.1.1
**Location:** `shopify-orchestrator/package.json` — `"start": "prisma db push --skip-generate && tsx server/index.ts"`; no `prisma/migrations/` directory
**Behaviour:** every container start mutates the production schema to match the current Prisma schema, with no migration history and no rollback. A destructive change would apply silently on restart.
**Reproduction:** inspect the start script and the absence of `prisma/migrations`.
**Evidence:** as cited.
**Impact:** unreviewable schema changes in production; no way to reproduce the database state for an audit; a restart can drop data.
**Correction:** `prisma migrate deploy` with committed migrations.
**Verification:** migrations directory exists; container start applies no schema change.
**Status:** OPEN

### F-34 — Protected-customer-data declaration does not match the code
**Category:** policy / data protection · **Req:** protected customer data
**Location:** `compliance-engine/backend/services/shopify_admin.py:94-102` (comment states the Partners declaration covers Name + Email; the query returns these) vs `prisma/schema.prisma:360-377` and the consent tables, which persist `ipAddress` and `userAgent`
**Behaviour:** IP address and user agent are collected and stored; the code's own comment indicates the declaration covers only name and email.
**Reproduction:** read both locations; compare with the Partner Dashboard declaration (not accessible — **UNVERIFIED**).
**Evidence:** the comment is written in the source, which suggests the discrepancy was noticed and left.
**Impact:** collecting protected data beyond the approved declaration is a policy violation independent of 2.2.1, and a likely rejection reason on its own.
**Correction:** either stop persisting IP/user agent, or declare and obtain approval for them; delete retained values that were collected outside the declaration.
**Verification:** the declaration in the Partner Dashboard matches the field inventory of every table that stores customer-linked data.
**Status:** UNVERIFIED (declaration) / OPEN (field inventory)

---

### S-10 — Orchestrator webhook signature validation is structurally broken
- **Category:** security / webhook integrity
- **Requirement:** 2.1.1; mandatory-webhook behaviour
- **Location:** `shopify-orchestrator/server/index.ts:33` (`app.use('/webhooks', express.raw({ type: '*/*' }))`), `server/routes/webhooks.ts:9` and `:31`
- **Behaviour:** the raw-body middleware delivers a `Buffer`, then the handler calls `JSON.stringify(req.body)`. The serialised value is `{"type":"Buffer","data":[…]}`, never the transmitted payload, so `shopify.webhooks.validate` cannot reproduce the HMAC. Every delivery is rejected (401) or mis-verified.
- **Reproduction:** send a correctly signed webhook to `/webhooks/bulk_operations/finish`; observe rejection despite a valid signature.
- **Evidence:** the two call sites; the middleware ordering in `index.ts`.
- **Business impact:** the bulk-operations completion webhook never fires, so even if `appInstallations` were fixed (F-02) the ingest result would never be collected. It also means the only orchestrator-side webhook path is dead, which a reviewer testing uninstall would observe.
- **Correction:** pass the `Buffer` directly as `rawBody`; do not stringify. Add a test with a signed fixture.
- **Verification:** a signed fixture passes validation and an altered one fails.
- **Status:** OPEN

### S-25 — No durable access logs and no real client IP (added post-audit)
- **Category:** security / incident response · **Req:** 3.1
- **Location:** `shopify-orchestrator/nginx.conf` (no `log_format`, no `access_log`, no `set_real_ip_from`/`real_ip_header` — `$remote_addr` appears only in `proxy_set_header`); `docker-compose.yml:91-105` (no `logging:` driver, no log volume); Cloudflare proxying documented in `compliance-engine/AGENTS.md`
- **Behaviour:** nginx logs to container stdout under Docker's default `json-file` driver; container recreation destroys them. Because Cloudflare terminates the client connection and no real-IP module is configured, `$remote_addr` is a Cloudflare edge IP; the true client address exists only in `CF-Connecting-IP`/`X-Forwarded-For`, which nothing records.
- **Reproduction:** request any route, then `docker compose up -d --build`; the log line is gone. Inspect a log line's address field against a known client — it is not the client.
- **Evidence:** grep of `nginx.conf`; compose service definition; project documentation of Cloudflare proxying.
- **Impact:** "was the exposed endpoint accessed, and from where" cannot be answered — the fact that decides Shopify, contractual and DPDP notification obligations. The evidence needed to classify this as an incident rather than a latent defect does not persist.
- **Correction:** export current logs before any redeploy; enable and export Cloudflare request logs for the affected window; configure `real_ip` against Cloudflare's ranges; persistent log volume with rotation; retain ≥90 days.
- **Verification:** a request from a known address appears in retained logs with that address after a container restart and survives a rebuild.
- **Status:** OPEN

---

## 4. MEDIUM

| ID | Category | Location | Behaviour / reproduction | Requirement | Correction → verification | Status |
|---|---|---|---|---|---|---|
| F-32 | Assurance | no artefact on disk (workspace root `*.md` inspected) | No prior audit/readiness report survives, so the previous assurance cannot be re-examined; the only pre-submission Shopify document is a security fix plan | n/a | Retain every pre-submission review as a dated artefact in the repo → the next audit can diff against it | OPEN |
| S-26 | Release integrity | `docker-compose.yml:98-99` mounts `./nginx/nginx.conf` + `./nginx/html`; no `nginx/` directory exists in `shopify-orchestrator/`; audited config is `nginx.conf` at the tree root | The repo compose cannot start (Docker would create the mount source as a directory), so it is not the production compose. The routing table — and therefore every "reachable at `https://niadat.com/api/…`" claim — is inferred. Findings do not depend on it; blast radius does | n/a | Pull the deployed compose + nginx config from the VPS and diff → `docker compose config` resolves and the repo reproduces the deployed routes | OPEN |
| F-33 | Release integrity | `compliance-engine/AGENTS.md` (deploy via `git pull origin master` on `/opt/shopify-project/compliance-engine`) vs no git repo in that tree; no image digests; no host access | Submitted vs local vs deployed cannot be compared. Every "the deployed build does X" statement in this audit is inference from source + `nginx.conf` + `docker-compose.yml` | n/a | Record image digest + commit tag per deploy → a deploy log that can be reconciled | UNVERIFIED |
| S-14 | Security | `server/index.ts:28` | `cors({ origin: true, credentials: true })` reflects any origin; combined with F-07 a hostile page can read merchant data when a session exists | 3.1 | Allowlist `https://niadat.com` and the admin origins → preflight from another origin fails | OPEN |
| S-15 | Security | `shopify-orchestrator/.env`; `Dockerfile` `COPY . .`; no `.dockerignore` in that directory (only `compliance-engine/.dockerignore` exists) | Live secrets are baked into the image layer and the tree is OneDrive-synced | 3.1 | Add `.dockerignore`, mount secrets at runtime, rebuild → `docker history` shows no secret layer | OPEN |
| S-16 | Security | `routes/auth.ts:58-65` (`if (state && storedState)`), `:22` (shop interpolated, not validated) | A callback without the state cookie performs no CSRF check; a non-`*.myshopify.com` value reaches the authorize URL | 3.1 | Require state unconditionally; assert the domain shape → a callback with no cookie is rejected | OPEN |
| S-17 | Security | 28 routers with zero auth dependencies: `audit`, `connectors`, `debug`, `deep_scan`, `exports`, `public_scan`, `scan_unified`, `traceability`, `widget`, all 8 `*_validation` routers, `lead_intelligence`, `regulatory_feed`, `file_intelligence`, `local_audit`, `network_scanner`, `chrome_extension`, `automation_coverage`, `email_inbound`, `report` | Several are public by design (scan, widget); several are not (`exports`, `connectors`, `traceability`, `lead_intelligence`). Per-endpoint data exposure **UNVERIFIED** | 3.1 | Classify each router public/private with a reason; add the dependency to the private set → a generated authz matrix with no unexplained blanks | OPEN |
| S-18 | Security | `routers/email_inbound.py:11-30` | No signature verification; attacker-controlled content written to `email_drafts` | 3.1 | Verify a provider signature → unsigned POST rejected | OPEN |
| S-19 | Security | `routers/webhooks.py:149`, `:165` | Default `shop="compliance-engine-test-store"` in production routes | 2.2.* | Remove the defaults; require the parameter → request without `shop` returns 400 | OPEN |
| F-30 | Release integrity | `shopify-orchestrator/frontend/dist/` (2026-10-01) vs source (2026-10-18) | The checked-in build artifact predates the source by 17 days. The Dockerfile rebuilds at image build time, so the deployed bundle is neither the local `dist` nor provably the current source | n/a | Do not commit build output; build in the image; record the bundle hash → bundle hash matches the build log | OPEN |
| F-31 | Documentation | `shopify_admin.py:7-9` ("verified against the live store (API 2024-01)"); `frontend/index.html` ("Requirement 2.2.3 … must precede"); `compliance-engine/AGENTS.md` deploy section | Comments assert facts contradicted by the code or the environment (the API version is retired; the deploy command targets a tree with no git). Comments are being read as evidence | n/a | Comments state intent, not verification; verification lives in the test suite → a grep for "verified" in source returns no unsupported claims | OPEN |

## 5. LOW

| ID | Category | Location | Behaviour | Requirement | Correction → verification | Status |
|---|---|---|---|---|---|---|
| S-21 | Security | `compliance-engine/backend/main.py:159` | CSP allows `'unsafe-inline'` and `'unsafe-eval'` | 3.1 | Remove both; move inline scripts to files → CSP header has no unsafe directives | OPEN |
| S-22 | Architecture | `main.py:164`, `:169` | `frame-ancestors 'none'` + `X-Frame-Options: DENY` on the Python app — correct for a standalone site, incompatible with an embedded surface routed through `/api` | 2.2.2 | Decide the embedding boundary and align the headers → the embedded surface is framable by the admin, nothing else | OPEN |
| S-23 | Security | `server/routes/auth.ts:10` | `JWT_SECRET` falls back to `'orchestrator-dev-secret-change-in-prod'`; a missing env var silently yields forgeable tokens | 3.1 | Fail fast when unset → startup aborts without the secret | OPEN |
| S-24 | Security | `main.py:128` | Rate limiting disabled whenever `DISABLE_RATE_LIMITING` is set | 3.1 | Remove the switch from production builds → setting it has no effect | OPEN |
| F-35 | Packaging | `shopify.app.toml:3`, `:56-57` | `embedded = true` at top level and `[pos] embedded = false`; ambiguous app-type declaration | 2.2.2 | Declare one app type → manifest lint passes | OPEN |
| F-36 | Security hygiene | `shopify.app.toml:12-15` | `http://localhost:3000/auth/callback` is a registered redirect URL in the shipped manifest | 3.1 | Restrict to HTTPS production URLs; use CLI tunnels for dev → manifest contains no localhost origin | OPEN |
| F-37 | Documentation | `woocommerce-plugin/` (2 files) | The same consent widget is distributed to WooCommerce via `https://niadat.com/widget/js/` + an Org ID. Not a defect against Shopify, but it is the clearest evidence that the consent product was designed platform-independently | — | If the App Store is the goal, Shopify must become the primary integration rather than a second embedding of the same widget | OPEN (context) |
| F-38 | Functional | `server/services/dashboard-service.ts:66-111` | The dashboard checklist is 15 hardcoded items, identical for every merchant | 1.1.4 | Derive from the scan → a store with no apps shows an empty checklist | OPEN |

---

## 6. Findings that must be closed before a resubmission could be considered

**Gate 1 — the 2.2.1 gate (not satisfiable by patching):** F-01, F-02, F-03, F-28, F-25, F-22, F-19, F-26.

**Gate 2 — the definiteness gate (a reviewer will find these in the first ten minutes):** F-14, F-20, F-21, F-17, F-15, F-07, F-06, F-08.

**Gate 3 — the data-protection gate (reportable, not merely rejectable):** F-09, F-10, F-11, F-12, F-13, F-16, F-34.

**Gate 4 — the accountability gate:** F-05, F-32, F-33, F-27, F-29.

Every one of Gates 1-3 contains at least one finding that is fatal on its own. No combination of Gate 4 improvements substitutes for closing Gate 1.

---

## 7. Register hygiene

- No finding in this register is CLOSED. Nothing was fixed during this audit, by design.
- `S-nn` findings are detailed in `SECURITY_AUDIT.md`; `F-nn` policy verdicts map to `REQUIREMENT_MATRIX.md`; provenance classifications map to `FEATURE_PROVENANCE.md`.
- Where the earlier reports assigned different severities to the same defect (F-12/S-07; F-16/S-11/S-12), this register's severity is canonical.
- Findings marked UNVERIFIED require Partner Dashboard or production-host access, which was not available. They are not softened assessments; they are missing evidence.

---

## 8. Security ID cross-reference

Every `S-nn` ID used anywhere in this audit resolves here. Where an `S` finding is the security face of an `F` finding, the register row is the `F` one and the severity below matches it.

| S-ID | Register row | Severity | Note |
|---|---|---|---|
| S-01 | F-06 | CRITICAL | Token disclosure endpoint |
| S-02 | F-07 | CRITICAL | `?shop=` auth bypass |
| S-03 | F-08 | CRITICAL | Credentials in query strings |
| S-04 | F-11 | CRITICAL | Hardcoded secret + DB password |
| S-05 | F-09 | CRITICAL | Unauthenticated PII endpoint |
| S-06 | F-10 | CRITICAL | Unauthenticated SSRF |
| S-07 | F-12 | CRITICAL | Cross-tenant token fallback |
| S-08 | F-13 | HIGH | `DEFAULT_ORG` tenant collapse |
| S-09 | F-19 | HIGH | Unauthenticated connector config |
| S-10 | S-10 | HIGH | Broken webhook HMAC (own row, §3) |
| S-11 | F-16 | HIGH | Uninstall retains data |
| S-12 | F-16 | HIGH | Redact leaves `webhook_events` |
| S-13 | F-05 | CRITICAL | No version control |
| S-14 | S-14 | MEDIUM | CORS reflects any origin |
| S-15 | S-15 | MEDIUM | `.env` baked into image |
| S-16 | S-16 | MEDIUM | Conditional OAuth state check |
| S-17 | S-17 | MEDIUM | 28 routers without auth dependency |
| S-18 | S-18 | MEDIUM | Unauthenticated inbound email |
| S-19 | S-19 | MEDIUM | Test-store defaults in production |
| S-20 | F-24 | HIGH | Subscriptions declared but never created |
| S-21 | S-21 | LOW | CSP unsafe-inline/eval |
| S-22 | S-22 | LOW | `frame-ancestors 'none'` split |
| S-23 | S-23 | LOW | JWT fallback dev secret |
| S-24 | S-24 | LOW | Rate-limit kill switch |
| S-25 | S-25 | HIGH | No durable access logs / no real client IP (post-audit) |
| S-26 | S-26 | MEDIUM | Repo compose cannot be production compose (post-audit) |
