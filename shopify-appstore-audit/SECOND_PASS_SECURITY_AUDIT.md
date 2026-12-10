# SECOND-PASS SECURITY AUDIT — previously unread areas

**Scope:** the eight named routers, the eight `*_validation` routers, their data-access layers, and all 22 `DEFAULT_ORG` call sites.
**Method:** source read against the deployed `/api/openapi.json` (354 operations) so every "reachable" claim is a fact about production, not just about the repo.
**New findings:** S-27 … S-40 (14). Register delta in `UPDATED_FINDINGS_REGISTER.md`.

---

## 1. Method and limits

For each area the same five questions were asked: *is it mounted; does any endpoint require auth; what data does it touch; does it make outbound requests; what happens to what it returns.*

Limits stated up front, because they bound every verdict below:

1. **No runtime testing.** No request was sent to a data-returning endpoint. "Reachable" is derived from the deployed OpenAPI spec plus source; "returns PII" is derived from the source's return statement, not from an observed response.
2. **No database access.** Table names and query shapes are read from code. Row counts, tenant populations and actual contents are unknown.
3. **No auth model was exercised.** "No auth dependency" means no `Depends(require_*)` on the handler. A router-level dependency added at mount time would not appear in the handler and would invalidate the claim — checked: `main.py` mounts routers plainly (`app.include_router(x)`), with no `dependencies=[...]` argument.
4. **Shared-helper blind spot.** `db`/`supabase` helpers contain no tenant filter of their own, so isolation depends entirely on each handler's `WHERE` clause. Handlers that pass `org_id` from a request parameter are reported as IDOR regardless of what the helper does.

---

## 2. Summary table

| # | Area | Ops | Auth deps | Mounted | Data | Egress | Verdict |
|---|---|---|---|---|---|---|---|
| 1 | `file_intelligence` | 2 | 0 | yes | none persisted | no | **M** — unauthenticated 50 MB upload, no decompression limit (S-33) |
| 2 | `exports` | 16 | 15 | yes | org-scoped reports | no | **OK except one** — `badge` is public by design; the other 15 carry auth |
| 3 | `lead_intelligence` | 9 | 0 | yes | prospect PII (own dataset) | **yes** | **H** — full prospect DB read + write + outbound scanning, unauthenticated (S-32) |
| 4 | `regulatory_feed` | 7 | 0 | yes | regulation rows, pipeline logs | **yes** (RSS) + LLM | **H** — unauthenticated DB writes, outbound fetch, and paid LLM calls (S-40) |
| 5 | `chrome_extension` | 3 | 0 | yes | **none** — stateless placeholder | no | **L** — no persistence, no PII stored (S-39 note) |
| 6 | `local_audit` | 2 | 0 | yes | **none** — computes and returns | no | **L** — stateless; no write path despite the name (S-39 note) |
| 7 | `network_scanner` | 1 | 0 | yes | none | **yes** (raw socket + httpx) | **H** — arbitrary host:443 connect, error oracle (S-31) |
| 8 | `email_inbound` | 1 | 0 | **no** | would write `email_drafts` | no | **L** — dead code; not mounted (S-38). Original S-18 downgraded M→L |
| 9 | 8 `*_validation` routers | 69 | 0 | yes | **none** — pure computation | no | **L** — no DB, no network, no stored state (S-39 note) |
| 10 | `DEFAULT_ORG` call sites | — | — | 22 sites in 2 files | hardcoded single tenant | no | **H** — 19 in `webhooks.py`, 3 in `debug.py` (S-08) |

**The headline:** of the ten areas, six are genuinely benign (exports-then-badge, chrome_extension, local_audit, the validation routers, email_inbound, plus `grc-dashboard`'s zeroed branch). The other four are live unauthenticated primitives, and two of them — `lead_intelligence` and `lightweight_connectors`, which sits outside this list — are the most damaging things on the host after `/auth/token`.

---

## 3. Area-by-area

### 3.1 `file_intelligence` (S-33, MEDIUM)

`routers/file_intelligence.py:29-85`, `services/file_intelligence.py:78-92`.

- `POST /file-intelligence/analyze` takes `UploadFile`, no auth, `MAX_FILE_SIZE = 50 * 1024 * 1024` (`:14`).
- Extension allowlist is `{.pdf, .docx, .doc}` (`:13`) — checked against the **filename**, not the content type or magic bytes.
- The service parses with a PDF/DOCX library and returns `extracted_text_preview`.
- **No persistence:** nothing is written to disk or DB; the tempfile is per-request. So this is not a data-exposure finding.
- **No decompression guard:** a DOCX is a zip. A small upload can expand to an arbitrarily large document and the parse runs to completion. There is no page count, no uncompressed-size cap, no timeout.

Verdict: **DoS / cost**, not disclosure. Severity MEDIUM. Two requests (one large PDF, one zip bomb) against a single-worker uvicorn will exhaust the process. Note that `.doc` (legacy binary) is in the allowlist but the parser is the modern one — that path may fail, which is a functional bug, not a security one.

### 3.2 `exports` (OK except the badge)

`routers/exports.py`, 16 operations, 15 carrying `Depends(require_*)`.

The one without: `GET /exports/badge/{domain}.svg` (`scan_badge`). It is intentionally public — it is an embeddable SVG proof-of-scan. Score is caller-supplied with bounds `ge=0, le=100`.

Residual issue (LOW, not registered separately): the badge certifies nothing, yet is presented as a compliance artefact on third-party pages. That is F-17's problem (arbitrary score) crossed with a public asset. Mentioned here so it is not mistaken for an unreviewed endpoint.

Verdict: **the only area in this pass that already follows the correct pattern.** The 15-of-16 ratio is the model the other routers should be brought to (§5.7 of `CONTAINMENT_PLAN.md`).

### 3.3 `lead_intelligence` (S-32, HIGH)

`routers/lead_intelligence.py`, 9 operations, **all unauthenticated**, all `async def` with no dependency.

| Operation | Effect |
|---|---|
| `GET /lead-intel/stores` | Paginated read of the entire prospect database, filterable by country/niche/risk |
| `GET /lead-intel/stores/{store_id}` | Full lead detail — domain, contact data, scan results |
| `POST /lead-intel/stores` | Insert a lead |
| `POST /lead-intel/discover/tranco` | Bulk-import top sites by Tranco rank |
| `POST /lead-intel/discover/google` | Outbound discovery |
| `POST /lead-intel/scan/{store_id}` | **Outbound HTTP to an attacker-chosen store** |
| `POST /lead-intel/scan/bulk` | Same, in bulk |
| `POST /lead-intel/pipeline/run` | Full discovery + scan + score pipeline |

Three distinct problems, and they compound:

1. **Disclosure of NiaDat's own lead dataset.** Prospect domains and contact emails are returned in bulk, paginated at 200/page. This is not merchant data — it is data NiaDat collected about third parties, and it is not scoped to any tenant because there is no tenant.
2. **An unauthenticated outbound primitive.** `scan_store` resolves the domain and fetches it. That is a second SSRF, independent of `/deep-scan/scan`. Blocking `deep-scan` at the edge (P0-1) does not block this one.
3. **Writes + cost.** `stores` and `discover` write rows; `pipeline/run` will fetch and scan at scale on a single request.

The `?domain=` parameter on the scan path also accepts a full URL host from the caller, so the scan target is caller-controlled (`S-32` includes the SSRF aspect — the checkpoint noted it as `?domain=` SSRF).

**Blocked at P0-1** by the `^~ /api/lead-intel/` rule. Still a HIGH finding: the code must not exist, because edge blocking is one config edit from being removed.

### 3.4 `regulatory_feed` (S-40, HIGH — new in this pass)

`routers/regulatory_feed.py`, 7 operations, **all unauthenticated**.

| Operation | Effect |
|---|---|
| `POST /ingest-regulation` | Runs the full pipeline: fetch all regulatory RSS feeds, parse, **call the LLM**, write regulation + change + insight rows |
| `POST /ingest-regulation/manual` | Takes `regulator`, `title`, `content` from the caller and runs the same pipeline on it |
| `POST /detect-change` | Compares caller-supplied content against a stored regulation, logs a change |
| `POST /extract-insights` | LLM extraction on caller-supplied text |
| (3 more) | Feed read/status |

Why this is HIGH and not MEDIUM:

- **Caller-controlled input reaches the LLM and the regulation store.** `ingest-regulation/manual` lets anyone author a "regulation" that lands in the same tables the compliance engine reads to score merchants. That is integrity of the compliance output itself — the product's only reason to exist.
- **Cost.** Every unauthenticated call to `extract-insights` is a paid model call. `ingest-regulation` fans out across multiple feeds and calls the model per item.
- **Egress.** The pipeline fetches configured feed URLs. Not caller-controlled (the feed list is in code/config), so this is not an SSRF — but it does mean an unauthenticated caller can trigger outbound traffic on demand.

Verdict: **boundary enforcement missing on a state-mutating, cost-incurring, correctness-critical path.** Not blocked by P0-1's list; add `^~ /api/ingest-regulation` and `= /api/extract-insights`, `= /api/detect-change` to the containment block list before the next deploy.

### 3.5 `chrome_extension` (LOW)

`routers/chrome_extension.py:74, :120, :129`.

- `POST /chrome-extension/report` accepts a structured compliance report and **returns a computed summary. It stores nothing** — the comment says "stores it for analysis", the code only `print()`s.
- `GET /chrome-extension/reports` returns `{"reports": [], "message": "..."}` — a hardcoded empty list.
- `GET /chrome-extension/health` returns a static body.

Verdict: **no data exposure, no persistence, no egress.** The defect is that a feature claimed as "stores reports" does not store anything — that is `F-…`-class feature-provenance, already covered by the base audit's provenance findings. Registered only as a note under S-39 so the area is not left silently unexamined.

Two lesser observations: the `print()` calls echo `report.domain` to stdout (low-value, non-personal), and the endpoint accepts arbitrarily large JSON bodies without a size cap — same DoS class as S-33 but much smaller surface.

### 3.6 `local_audit` (LOW)

`routers/local_audit.py:27-81`.

- `POST /local-audit/upload` accepts a hostname, domain and a list of audit signals; maps control IDs to assessment question IDs; returns `auto_answers`.
- **Nothing is written.** The docstring implies ingestion from a customer-run script, and the handler computes a response. There is no `INSERT`.
- `GET /local-audit/health` is static.

Verdict: **stateless.** The security concern is not disclosure but *provenance*: an unauthenticated caller can post "all controls passed" and receive back `auto_answers` marked `"yes"` for eight security controls. If any client ever persists that response as audit evidence, the compliance record is attacker-authored. Nothing in the repo connects it to persistence — so this is a latent risk, not an active one. Registered under S-39.

### 3.7 `network_scanner` (S-31, HIGH)

`routers/network_scanner.py:12-15`, `services/network_scanner.py:76, :104`.

- `POST /network-scanner/scan` takes `{"domain": "..."}`, no auth.
- `_check_ssl` calls `socket.create_connection((domain, 443))` — **raw TCP to an arbitrary host and a fixed port**.
- `_check_security_headers` calls httpx against the same host.
- The response returns: whether the connect succeeded, the TLS protocol, issuer, expiry, days remaining, the `error` string, and the full header set.

Three defects:

1. **Port-scanner primitive.** The port is fixed at 443, but the *connect result and error string* are returned. That is an oracle: `ECONNREFUSED` vs `timeout` vs `SSL error` distinguishes "host exists, nothing on 443" from "nothing there". Iterating it enumerates the internal network from inside the trust boundary — `db:5432` answers differently from a closed port, and the distinction is leaked.
2. **No host validation at all.** No RFC1918/loopback/link-local rejection. `127.0.0.1`, `169.254.169.254`, `db`, `orchestrator-db` are all accepted.
3. **Blocking calls inside `async def`.** `socket.create_connection` is synchronous. A single request blocks the event loop for the connect timeout, for every concurrent user. That turns an unauthenticated request into a whole-service stall — a cheaper DoS than S-33.

Verdict: **HIGH.** Smells like a utility that was written for a cron job and mounted as a public API.

### 3.8 `email_inbound` (S-38, LOW — downgraded from S-18 MEDIUM)

`routers/email_inbound.py:11-61`.

- Not imported, not mounted (`main.py` has no `email_inbound` reference; only self-references exist in the file).
- Not in the deployed OpenAPI spec — confirmed: `/api/email/inbound` and `/email/inbound` are both absent.
- The code would write attacker-controlled `sender`, `subject`, `body_text`, `body_html` and the raw payload into `email_drafts` with no signature verification.

**This is the one correction in this pass that changes a previously reported finding.** S-18 was registered MEDIUM on the assumption it was reachable. It is not. Downgraded to LOW: dead code, not an exposure. The reasoning is preserved here so the register change is auditable rather than silent.

It is not *closed*, because mounting it restores the vulnerability in one line. The fix is deletion.

### 3.9 The eight `*_validation` routers (LOW, no new exposure)

`au_privacy`, `ccpa`, `dpdp`, `gdpr`, `lgpd`, `pdpa`, `pipeda`, `uk_gdpr` — 69 operations total, 0 auth dependencies.

All eight: **zero DB access, zero network access, zero file writes.** They are pure functions over request bodies — a regulation-specific rule engine returning a score and a list of findings.

Verdict: **not a security finding.** They are compute-only, which makes them a cost/DoS surface (unauthenticated CPU) but not a disclosure or injection surface. The reason they matter is different: they are 69 of the 182 "unauthenticated" operations, so any blanket auth fix will either skip them deliberately or break the public demo that presumably uses them. That distinction must be made explicitly in the allowlist, not left to whoever writes the middleware.

### 3.10 `DEFAULT_ORG` — all 22 call sites (S-08, HIGH)

| File | Sites | Effect |
|---|---|---|
| `routers/webhooks.py` | 19 | Every Shopify webhook handler writes into one hardcoded organisation regardless of which shop sent it |
| `routers/debug.py` | 3 | The debug endpoint reads consent + DSR from that organisation |

Both DB-dependency and org are hardcoded; there is no code path by which a second merchant gets their own organisation through these handlers. Consequence: **webhook-driven data for every installed merchant is merged into a single tenant**, and `/debug/state` reads it back unauthenticated.

This is the finding that makes every other data-isolation finding academic — with one organisation, there is nothing to isolate *between*, and a merchant's dashboard either shows everyone's data or nobody's. It is also why F-13 (tenant collapse) is HIGH rather than MEDIUM.

**One suspicion disproved in this pass:** the `/grc-dashboard` endpoint was suspected of leaking another tenant's data when `org_id` is `None`. Read of `routers/dashboard.py`: the builder branches on `if org_id` and returns zeroed structures otherwise. Unauthenticated callers get zeros, not another org's rows. Recorded as S-36 (LOW, negative result) so the suspicion is not re-raised.

---

## 4. Cross-cutting: the four egress primitives

Found across this pass and the earlier one. Each is an independent way to make the server issue a request chosen by an unauthenticated caller:

| Primitive | Guard | Blocked at P0-1 |
|---|---|---|
| `POST /deep-scan/scan` (Playwright + httpx) | none | yes |
| `POST /network-scanner/scan` (socket + httpx) | none | yes |
| `POST /lead-intel/scan` (httpx, also persists) | none | yes |
| `POST /lightweight-connectors/fetch` (httpx **with server-side credentials**) | none | yes |

The fourth is the worst: the outbound request carries credentials the server holds (`routers/lightweight_connectors.py`; the caller's `api_key` field is accepted and ignored). Blocked at P0-1 by `^~ /api/lightweight-connectors/`.

**Containment note:** four separate blocks is four chances to leave one out. The code fix should be one shared guard (`services/http_guard.py` or equivalent) used by all four — one deny list, one test, four call sites. That is also the smallest diff.

---

## 5. What this pass did not cover

Stated so the next auditor does not assume completeness:

| Not covered | Why |
|---|---|
| `dsr`, `consent`, `public_scan`, `scan_unified`, `report`, `traceability`, `automation_coverage`, `notifications`, `activity_logs`, `organization`, `invitations`, `auth` | Outside the assignment's named areas; several are already in the base audit |
| Actual response bodies for any endpoint | Deliberate — no PII was retrieved |
| Runtime behaviour of the validation routers under load | Compute-only, cost is obvious from the code |
| `lead_intelligence/` package internals (discovery, scanner, scoring, tasks) | Read at the call boundary; internals not traced line by line |
| Frontend consumption of any of these | Out of scope |
| Whether any of these endpoints appears in a merchant-facing UI | Out of scope; the reachability claim does not depend on it |

---

## 6. Register delta from this pass

| ID | Severity | One line |
|---|---|---|
| S-27 | MEDIUM | Public Swagger/ReDoc/OpenAPI enumerate the unauth surface |
| S-28 | HIGH | `PUT /widget/config/{org_id}` unauthenticated cross-tenant write |
| S-29 | LOW | `GET /widget/stats/{org_id}` unauthenticated |
| S-30 | HIGH | `lightweight-connectors` fetch uses server-held credentials, caller's `api_key` ignored |
| S-31 | HIGH | `network-scanner` unauthenticated socket + httpx, no host guard, blocks the event loop |
| S-32 | HIGH | `lead-intel` 9 unauthenticated ops: prospect PII read/write + outbound scan |
| S-33 | MEDIUM | `file-intelligence` 50 MB unauthenticated upload, no decompression limit |
| S-34 | HIGH | Connector config CRUD + `emit` + `test` + `logs` unauthenticated; `emit` triggers outbound delivery to caller-named targets |
| S-35 | HIGH | `GET /audit-status?org_id=` unauthenticated IDOR |
| S-36 | LOW | `grc-dashboard` unauth — **negative result**, returns zeros |
| S-37 | MEDIUM | Stripe webhook verification skipped when the secret is unset (fail-open) |
| S-38 | LOW | `email_inbound` unmounted — **downgrade of S-18** |
| S-39 | LOW | Unmounted routers / stateless routers: dead or inert code (connections, score_history, chrome_extension, local_audit, validation routers) |
| S-40 | HIGH | `regulatory_feed` unauthenticated DB writes, RSS egress, paid LLM calls, caller-authored regulations |

Full detail, reproduction and correction for each in `UPDATED_FINDINGS_REGISTER.md`.
