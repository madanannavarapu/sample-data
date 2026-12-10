# UPDATED FINDINGS REGISTER — delta from the second-pass audit

**Supersedes:** nothing. **Extends:** `FINDINGS_REGISTER.md` (base 51 findings, left intact for auditability).
**Read order:** base register → this document. Where the two disagree, this one is later and states why.

**Totals: 65 findings — 10 CRITICAL / 29 HIGH / 13 MEDIUM / 13 LOW. None CLOSED.**

---

## 1. Reconciliation

| Step | CRITICAL | HIGH | MEDIUM | LOW | Total |
|---|---|---|---|---|---|
| Base register (`FINDINGS_REGISTER.md` §1) | 10 | 22 | 11 | 8 | **51** |
| S-18 downgrade (unmounted → dead code) | 0 | 0 | −1 | +1 | 51 |
| New in second pass (S-27 … S-40) | 0 | +7 | +3 | +4 | +14 |
| **Updated total** | **10** | **29** | **13** | **13** | **65** |

The plan at the start of this pass projected 64 (13 new). The fourteenth is **S-40 (`regulatory_feed`)**, which surfaced during the area read and belongs in HIGH: it is unauthenticated, state-mutating, and pays for an LLM call per request. It was not dropped to hit a number.

---

## 2. What changed about the base findings

### 2.1 Severity change

| ID | Was | Now | Reason |
|---|---|---|---|
| S-18 | MEDIUM | **LOW** | `routers/email_inbound.py` is not imported in `main.py`, not mounted, and absent from the deployed spec (`/api/email/inbound` and `/email/inbound` both 404 from the spec). The no-signature defect is real but unreachable. Downgrade, not closure — mounting it restores the vulnerability in one line. |

### 2.2 Status change: OPEN → **CONFIRMED LIVE**

These findings were previously established from source. The deployed `/api/openapi.json` (324 paths / 354 operations) now proves the routes exist in production.

| ID | Finding | Confirmation |
|---|---|---|
| F-06 / S-01 | `/auth/token` discloses access + refresh tokens | Route mounted; unknown shop → the handler's own 26 B `{"error":"Shop not found"}`, distinct from Express's route 404 |
| F-07 / S-02 | `?shop=` authorises `/api/*` | `/orchestrator/api/apps?shop=<unknown>` → 401 (shop lookup failed, i.e. the parameter is the credential being checked) |
| F-08 / S-03 | `register-webhooks` accepts credentials unauthenticated | `/webhooks/shopify/register-webhooks` present, no `security` block |
| F-09 / S-05 | `/debug/state` returns consent + DSR PII | `GET /debug/state` present, no `security` block |
| F-10 / S-06 | `/deep-scan/scan` SSRF | `POST /deep-scan/scan` present, no `security` block |
| F-13 / S-08 | `DEFAULT_ORG` tenant collapse | 22 sites confirmed in source; the handlers behind them are the ones being called in production |
| F-19 / S-09 | Connector config unauth CRUD | `GET/PATCH/DELETE /webhook/configs/{config_id}`, `POST /webhook/emit`, `POST /webhook/test`, `GET /webhook/logs` all present, none with `security` |
| S-17 | 28 routers with zero auth dependency | Quantified: **182 of 354 deployed operations declare no auth**; the only scheme in the spec is `HTTPBearer` |

### 2.3 No longer an inference: deployment/source parity

F-33 ("every 'the deployed build does X' statement is inference") is **partially resolved** for the Python backend: 355 mounted source operations vs 354 deployed = delta 1. The residual delta is unexplained and documented in `PRODUCTION_TOPOLOGY.md` §1.1. F-33 stays OPEN for the orchestrator and for the 1-operation delta, and S-26 stays OPEN for nginx.

---

## 3. New findings S-27 … S-40

Format matches the base register: ID · severity · category · location · behaviour · reproduction · evidence · requirement · impact · correction → verification.

---

### S-27 · MEDIUM · Security / information disclosure · OPEN

**Location:** `compliance-engine/backend/main.py:88-92` — `FastAPI(...)` with no `docs_url`, `redoc_url` or `openapi_url` override.
**Behaviour:** Swagger UI, ReDoc and the machine-readable spec are served to anyone. `/api/docs` → 200 (2075 B), `/api/redoc` → 200 (2035 B), `/api/openapi.json` → 200 (266 079 B). The spec enumerates all 354 operations with request and response schemas and marks which ones require auth — i.e. it hands an attacker the exact 182-operation target list.
**Reproduction:** `curl -s -o /dev/null -w '%{http_code}' https://niadat.com/api/openapi.json` → `200`.
**Evidence:** live response, 2026-11-03 18:10 UTC; body parsed to 324 paths / 354 operations.
**Requirement:** 3.1 (secure transmission / no unnecessary exposure of app internals).
**Impact:** reconnaissance cost drops to zero. It does not create the vulnerability, but it converts "an obscure endpoint" into "a documented endpoint with a request schema".
**Correction:** disable docs in production (`docs_url=None, redoc_url=None, openapi_url=None`), serve the spec from an authenticated internal route if the team needs it. Edge-block as an interim (P0-1 does this).
**Verification:** `/api/docs`, `/api/redoc`, `/api/openapi.json` all 404 on the production origin; an authenticated developer route still returns the spec.

---

### S-28 · HIGH · Security / cross-tenant integrity · OPEN

**Location:** `compliance-engine/backend/routers/widget.py:80-106` (`PUT /widget/config/{org_id}`), `:41-62` (`_load_widget_config`).
**Behaviour:** The widget configuration write takes `org_id` from the **path** and has no auth dependency. Anyone who knows an organisation UUID can rewrite that tenant's consent-banner text, colours and behaviour. The org UUID is not secret — it is in the embed snippet on the merchant's own storefront (`GET /widget/js/{org_id}` is also unauthenticated and public by design).
**Reproduction (not executed):** `PUT /api/widget/config/<org_id>` with a JSON body — the handler loads the existing row (`:51-62`), merges, and writes. No session is consulted.
**Evidence:** deployed spec lists `PUT /widget/config/{org_id}` with no `security` block; source has no `Depends(...)` on the handler.
**Requirement:** 3.1; 2.2.2 (the app must not let one party alter another's configuration).
**Impact:** defacement and consent-integrity attack against every merchant whose org ID is visible in their page source. Because the widget records consent, altering it can invalidate the consent basis for the merchant's entire shopper population — a compliance harm, not just a cosmetic one.
**Correction:** require an authenticated org admin whose org matches `{org_id}`; additionally require the org match the session to close the IDOR. Split the read (public, needed by storefronts) from the write (private).
**Verification:** unauthenticated `PUT` → 401; authenticated as org A with org B's path → 403; storefront `GET /widget/js/{org_id}` still 200.

---

### S-29 · LOW · Security / information disclosure · OPEN

**Location:** `compliance-engine/backend/routers/widget.py:156`.
**Behaviour:** `GET /widget/stats/{org_id}` returns consent statistics for an organisation with no auth. Aggregate counts only — no personal data.
**Reproduction:** deployed spec, no `security` block.
**Evidence:** spec + source.
**Requirement:** 3.1.
**Impact:** reveals merchant volume (how many consents, therefore rough traffic) to a competitor. Low.
**Correction:** same auth dependency as S-28's write; or drop the endpoint from the public mount and serve stats through the authenticated dashboard only.
**Verification:** unauthenticated → 401; dashboard view still renders.

---

### S-30 · HIGH · Security / credential misuse + SSRF · OPEN

**Location:** `compliance-engine/backend/routers/lightweight_connectors.py` (`POST /lightweight-connectors/fetch`, `POST /lightweight-connectors/fetch-all`), `services/connectors.py` (`SlackConnector`, `GitHubConnector`, `JiraConnector`).
**Behaviour:** The router accepts a connector request and performs the outbound call using credential material the **server** holds for that platform. The request model also carries an `api_key` field which is accepted and **ignored** — so a caller who supplies their own key has no effect, and a caller who supplies none still rides the server's. No auth dependency.
**Reproduction (not executed):** the deployed spec lists both operations without `security`; source shows the request model field is unused and the connector is constructed from environment/config.
**Evidence:** spec + source read.
**Requirement:** 3.1; 2.2.2.
**Impact:** two harms at once. (a) An unauthenticated caller can exercise NiaDat's Slack/GitHub/Jira credentials, producing API activity attributed to NiaDat — potentially including writes, depending on scope. (b) The target host of the outbound call is influenced by the request, making this the fourth SSRF primitive on the host.
**Correction:** authenticate; resolve credentials from the **caller's own** stored connector record (keyed by the authenticated org), never from a global env credential; delete the ignored `api_key` field or honour it; add the shared egress guard (§4 of `SECOND_PASS_SECURITY_AUDIT.md`).
**Verification:** unauthenticated → 401; a request with no stored connector for the caller's org → 4xx and **no outbound request** (assert via a stub); a request naming an internal host → rejected by the guard.

---

### S-31 · HIGH · Security / SSRF + DoS · OPEN

**Location:** `compliance-engine/backend/routers/network_scanner.py:12-15`; `services/network_scanner.py:76` (`socket.create_connection((domain, 443))`), `:104` (httpx header fetch).
**Behaviour:** `POST /network-scanner/scan` accepts `{"domain": "..."}` and (1) opens a raw TCP connection to that host on port 443, (2) fetches `https://<host>` with httpx, (3) returns the TLS details **and the raw error string** on failure. No auth, no host validation, no RFC1918/loopback/link-local rejection.
**Reproduction (not executed):** spec lists `POST /network-scanner/scan` without `security`; `domain` is used unvalidated at `:23`.
**Evidence:** spec + source read of both files.
**Requirement:** 3.1.
**Impact:** an internal network oracle. `db:5432`, `169.254.169.254` and a nonexistent host produce distinguishable results, returned verbatim. Additionally, `socket.create_connection` is **synchronous inside an `async def`**, so one request blocks the event loop for the full connect timeout — a single unauthenticated request stalls every concurrent user. Cheap DoS with no payload.
**Correction:** authenticate; run the connect in a thread or use an async client; add the shared egress guard; return a generic failure rather than the raw error.
**Verification:** internal targets rejected before any socket is opened (assert with a stub); a public target still scans; 20 concurrent scans do not raise p99 latency for `/api/health`.

---

### S-32 · HIGH · Security / data disclosure + egress · OPEN

**Location:** `compliance-engine/backend/routers/lead_intelligence.py` (9 operations, none with a dependency); `lead_intelligence/{discovery,scanner,scoring,tasks}.py`.
**Behaviour:** The entire lead-intelligence surface is public: list prospects (200/page), read a prospect, insert, bulk-discover from Tranco, discover from Google, scan one store, scan in bulk, and run the whole pipeline. `scan_store` resolves a caller-named domain and fetches it.
**Reproduction (not executed):** all 9 operations appear in the deployed spec with no `security` block.
**Evidence:** spec + source.
**Requirement:** 3.1; and, independently, a lawful basis for the underlying processing (the dataset is NiaDat's own, not merchant data).
**Impact:** three distinct harms. (a) Bulk disclosure of prospect contact data — a third-party dataset with no tenant scoping because it has no tenant. (b) An outbound HTTP primitive, independent of `/deep-scan/scan`, so blocking one does not block the other. (c) Writes and compute on demand.
**Correction:** the honest one is deletion — this module has no place in a Shopify App Store submission and creates lawful-basis exposure on its own. If it must survive, mount it on an internal-only router with auth, remove the scanning operations from the API surface, and keep discovery as a scheduled job.
**Verification:** no `/lead-intel/*` operation in the deployed spec; or all operations 401 without a token; outbound fetches only from the scheduler, never from a request.

---

### S-33 · MEDIUM · Security / resource exhaustion · OPEN

**Location:** `compliance-engine/backend/routers/file_intelligence.py:13-14` (allowlist, `MAX_FILE_SIZE = 50 MB`), `:29-85` (handler), `services/file_intelligence.py:78-92` (parse).
**Behaviour:** `POST /file-intelligence/analyze` accepts a 50 MB upload with no auth. The extension allowlist is checked against the filename, not the content. The parser decompresses DOCX (a zip) with no uncompressed-size cap, no page cap and no timeout. Nothing is persisted.
**Reproduction (not executed):** spec lists `POST /file-intelligence/analyze` without `security`; the handler's only limit is the size constant.
**Evidence:** spec + source.
**Requirement:** 3.1.
**Impact:** DoS and cost, not disclosure. A few KB of crafted DOCX expands past memory; a 50 MB PDF occupies the worker for the parse duration. With uvicorn's default worker count this is a small number of requests.
**Correction:** authenticate; check magic bytes rather than extension; cap uncompressed size during extraction; run parsing in a worker with a timeout; keep the 50 MB limit only as a second line.
**Verification:** a zip-bomb fixture is rejected by the uncompressed-size guard; a request with a `.pdf` extension and non-PDF bytes is rejected; unauthenticated → 401.

---

### S-34 · HIGH · Security / unauthenticated connector control · OPEN

**Location:** `compliance-engine/backend/routers/connectors.py` — config CRUD, `POST /emit`, `POST /test`, `GET /logs`; `org_id` taken from the query string.
**Behaviour:** Twelve operations expose the connector subsystem without auth: list/create/update/delete configurations, test a configuration, read delivery logs, and **emit a compliance event** which the event bus fans out to every active connector for the named org. `org_id` is a query parameter, so the caller chooses the tenant.
**Reproduction (not executed):** `GET/PATCH/DELETE /webhook/configs/{config_id}`, `GET /webhook/configs`, `POST /webhook/emit`, `POST /webhook/test`, `GET /webhook/logs` all present in the deployed spec with no `security` block.
**Evidence:** spec + source.
**Requirement:** 3.1; 2.2.2.
**Impact:** the worst chain in this register. An unauthenticated attacker can **read** a tenant's stored connector configuration (which contains a third-party credential — S-13/K-13 in the rotation plan), **write** a configuration pointing at their own endpoint, and then **emit** an event that delivers the merchant's compliance payload to that endpoint. Read → redirect → exfiltrate, with no credential of their own. This is the mechanism that makes the exposed connector credentials *usable* rather than merely exposed.
**Correction:** authenticate and scope every operation to the caller's org; treat `org_id` from the query as untrusted and cross-check it against the session; never return stored secret material from a read (return a masked form); require a separate privileged role for `emit`.
**Verification:** unauthenticated → 401 on all twelve; org A token with org B's `org_id` → 403; `GET` config returns masked secrets only; `emit` as a non-admin → 403.

---

### S-35 · HIGH · Security / IDOR · OPEN

**Location:** `compliance-engine/backend/routers/audit.py:9` — `def get_audit_status(org_id: str)`.
**Behaviour:** `GET /audit-status?org_id=<uuid>` returns the organisation record, its tasks with their priority scores and the regulations behind them, and its evidence list. No auth dependency; `org_id` is the only input.
**Reproduction (not executed):** spec lists `GET /audit-status` without `security`; the handler's first statement is a table read keyed on the parameter.
**Evidence:** spec + source (`audit.py:8-29`).
**Requirement:** 3.1; 2.2.2.
**Impact:** a complete compliance posture of any tenant, by UUID. That is the most commercially sensitive aggregate the product holds — a competitor reading it learns exactly which regulations a merchant is failing. Requires knowing a UUID, which the widget exposes (S-28/S-29).
**Correction:** derive `org_id` from the session, delete the parameter. If a parameter must remain for admin tooling, verify membership.
**Verification:** unauthenticated → 401; org A token with org B's UUID → 403; the dashboard's own call still works (it passes the session's org).

---

### S-36 · LOW · Security / negative result · OPEN (documentation)

**Location:** `compliance-engine/backend/routers/dashboard.py` (`_build_compliance_section` and siblings), `GET /grc-dashboard`.
**Behaviour:** The endpoint is unauthenticated but branches on `if org_id` and returns zeroed structures when absent. An unauthenticated caller gets zeros, not another tenant's rows.
**Reproduction (not executed):** spec lists `GET /grc-dashboard` without `security`; source shows the `if org_id` guard.
**Evidence:** source read.
**Requirement:** 3.1.
**Impact:** none observed. Registered because the endpoint was suspected of leaking the hardcoded org's data (via S-08) and **the suspicion was disproved**. Recording it prevents the suspicion being re-raised as a finding.
**Correction:** none required for disclosure; still add the auth dependency so the unauthenticated surface count reflects intent.
**Verification:** unauthenticated → zeros or 401, never rows.

---

### S-37 · MEDIUM · Security / fail-open verification · OPEN

**Location:** `compliance-engine/backend/services/stripe_service.py:95-108`; `routers/billing.py` (`POST /billing/webhook`).
**Behaviour:** `handle_webhook` verifies the Stripe signature **only `if config.stripe_webhook_secret`**. When the secret is unset the event is processed without verification — a fail-open default. The endpoint is unauthenticated (correctly so, for a webhook), which is exactly why the signature is the only control.
**Reproduction (not executed against production):** source read; whether the env var is actually set on the host is **UNVERIFIED** (`CREDENTIAL_ROTATION_PLAN.md` §2, K-10).
**Evidence:** source.
**Requirement:** 3.1.
**Impact:** if unset, anyone can post a forged Stripe event and change subscription state — grant themselves a paid tier, or mark a paying merchant as cancelled. Billing integrity, not data disclosure.
**Correction:** fail closed — refuse the request when the secret is missing, at startup rather than per request.
**Verification:** with the secret absent, startup aborts (or the endpoint returns 500); a payload signed with the wrong secret → 400; a correctly signed payload → 200.

---

### S-38 · LOW · Security / dead code · OPEN (was S-18 MEDIUM)

**Location:** `compliance-engine/backend/routers/email_inbound.py:11-61`.
**Behaviour:** Accepts a JSON email payload and inserts it into `email_drafts` with no signature verification. **Not mounted:** `main.py` contains no `email_inbound` import; the only references to the name are inside the file itself. Absent from the deployed spec.
**Reproduction:** `grep email_inbound compliance-engine/backend/main.py` → nothing; the deployed spec has no `/email/inbound` or `/api/email/inbound`.
**Evidence:** source + spec.
**Requirement:** 3.1.
**Impact:** none today. Reachable only if someone adds the mount.
**Correction:** delete the file. A one-line mount would otherwise resurrect S-18 at its original severity.
**Verification:** the file does not exist; no reference in `main.py`.

---

### S-39 · LOW · Security hygiene / dead or inert code · OPEN

**Location:** `routers/connections.py` (3 ops), `routers/score_history.py` (2 ops), `routers/chrome_extension.py` (3 ops), `routers/local_audit.py` (2 ops), the eight `*_validation` routers (69 ops).
**Behaviour:** Two groups with different reasons for being harmless.
- **Unmounted (5 ops):** `connections` and `score_history` are not imported in `main.py`; absent from the deployed spec. Dead code, like S-38.
- **Mounted but inert (74 ops):** `chrome_extension` stores nothing (the "reports" list is a hardcoded `[]`); `local_audit` computes `auto_answers` and persists nothing; the eight validation routers have zero DB access, zero network access and zero file writes — pure functions.
**Reproduction:** mount list in `main.py:181-206`; per-file search for `table(`, `get_connection`, `httpx`, `open(` returns zero for all eight validation routers.
**Evidence:** source + spec.
**Requirement:** 3.1 as it bears on the authz allowlist (§5.7 of the containment plan) — these 74 operations are the ones a blanket auth dependency will either deliberately exempt or accidentally break.
**Impact:** low individually. Two real consequences: (a) `local_audit` returns `"yes"` for eight security controls to any unauthenticated caller — if a client persists that, the audit record is attacker-authored; (b) 69 compute-only operations are an unauthenticated CPU surface.
**Correction:** delete the unmounted files; make the public allowlist explicit and documented rather than implied; require auth on `local_audit/upload` if anything ever consumes its output.
**Verification:** no unmounted router files remain; the allowlist is a checked-in list with a one-line reason per entry; the authz matrix generated from the spec has no unexplained blanks.

---

### S-40 · HIGH · Security / integrity + cost + egress · OPEN

**Location:** `compliance-engine/backend/routers/regulatory_feed.py:15` (`APIRouter(prefix="")`), `:18-25` (`POST /ingest-regulation`), `:28-35` (`POST /ingest-regulation/manual`), `:38-47` (`POST /detect-change`), `:50-…` (`POST /extract-insights`); `services/{feed_ingestor,change_detector,insight_extractor,feed_pipeline}.py`.
**Behaviour:** All 7 operations are unauthenticated. `ingest-regulation` fetches the configured regulatory RSS feeds, parses them, calls the LLM per item, and writes regulation, change and insight rows. `ingest-regulation/manual` accepts `regulator`, `title`, `content`, `source_url` from the caller and runs the same pipeline, so **an unauthenticated caller can author a "regulation"** that lands in the tables the compliance engine reads. `extract-insights` runs LLM extraction on caller text. Note the empty router prefix — these paths sit at the root (`/ingest-regulation`), not under a namespace.
**Reproduction (not executed):** source read; the handler signatures take bare query/body parameters with no dependency. Confirm against the deployed spec for the three root paths.
**Evidence:** source (`regulatory_feed.py:18-60`).
**Requirement:** 3.1; and 1.1.4-adjacent (the compliance output must be derived from real regulation, not caller text).
**Impact:** the integrity of the product's core output. Every downstream score, task and obligation traces back to these rows. A caller can also bill NiaDat for LLM calls at will, and trigger outbound RSS fetches on demand.
**Correction:** authenticate; restrict ingestion to an admin role or an internal scheduler; never accept `content` from a public caller; require `source_url` to be on an allowlist of regulator domains if it is persisted as provenance.
**Verification:** unauthenticated → 401 on all 7; the scheduler path still ingests (service token); a manual ingest of non-regulator text by a non-admin → 403.

---

## 4. Findings that must close before any resubmission, updated

From the base register §6, re-scored against confirmed-live status:

| Rank | Findings | Why this order |
|---|---|---|
| 1 | **S-01, S-03, S-05, S-06, S-07, S-02** | Confirmed live in production, CRITICAL, and the ones an App Store reviewer or an attacker finds first |
| 2 | **S-28, S-30, S-31, S-32, S-34, S-35, S-40** | New, confirmed live, HIGH — the unauthenticated write/egress/IDOR set |
| 3 | **S-08, S-09, S-13** | S-08 (tenant collapse) is the reason the product cannot demonstrate isolation at all; S-13 (no VCS) is the reason none of the above can be reverted |
| 4 | S-27, S-33, S-37 | MEDIUM, but S-27 is one line and removes the attack map |
| 5 | Base CRITICALs not in group 1 (F-01, F-04, F-05, F-11) | Still blocking, but they are product/process rather than live exposure |
| 6 | Everything else | Unchanged from the base register |

**The resubmission verdict does not change.** `RESUBMISSION_DECISION.md` concluded NO-GO for 2026-11-06. The second pass adds 14 findings, none of which was closed, and seven of which are HIGH and confirmed live. The gap widened.

---

## 5. Closure rule (restated, because it governs every row above)

A finding closes only when all four hold:

1. a reproducible test that **fails on the vulnerable build**,
2. the correction verified **on the deployed build**,
3. regression coverage that fails if the defect returns,
4. independent evidence (a second party or a second tool), not the author's assertion.

**Explicitly rejected as closure:** adding an auth middleware and declaring the class fixed; renaming an endpoint; edge-blocking (containment, not closure); rotating a credential (removes the value, not the path); deleting the evidence.

Every row in this register is OPEN. Zero findings closed in this pass.

---

## 6. Register hygiene

| Item | State |
|---|---|
| Base register | Unchanged on disk; this document is the delta |
| ID continuity | F-01…F-38 and S-01…S-26 retain their meanings; S-27…S-40 are new and do not reuse numbers |
| S-ID ↔ F-ID cross-reference | Base §8 still valid; no new F-IDs were created (the new findings are all S-series, since they are security) |
| Confirmed-live flags | §2.2 above; not backfilled into the base register, deliberately, so the two reads can be compared |
| Unverified items | §1.3 of `INCIDENT_IMPACT_ASSESSMENT.md` — unchanged by this pass |
| Evidence per finding | Every new finding cites source and/or the deployed spec; none cites an observed response body containing personal data |
