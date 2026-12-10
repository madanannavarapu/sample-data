# Web Application Investigation Capability Audit — NiaDat (compliance-engine)

**Date:** 2026-11-06  
**Scope:** Audit only. No source code, configuration, dependencies, schema, deployment, or service changes.  
**Repository root (NiaDat project):** `compliance-engine/` (git repo `New OpenCode Project/compliance-engine`)  
**Primary subject:** NiaDat website/compliance scanner and evidence infrastructure.

---

## 1. Executive verdict

NiaDat is currently a **website compliance scanner and GRC platform**, not a general web-application investigation platform. Its strongest verified capabilities are: static HTML compliance analysis, Playwright consent/tracker observation, basic HTTP security-header and TLS checks, domain ownership gating for deep scans, scan history/evidence records, and alerting on score drops. It does **not** implement authenticated crawling, API/GraphQL discovery, JavaScript bundle/endpoint extraction, SBOM/dependency scanning, source-code analysis, or historical diffing of scan artifacts beyond score/issue lists.

The existing scanner is **sufficient for its original compliance-scanning purpose** but **insufficient** for the broader investigation goals in this audit. The most important missing capability is **authenticated application and API intelligence** (login/session-aware crawling plus structured endpoint/schema capture). The safest first external tool to test is **Katana** in passive/list-only mode behind NiaDat's existing ownership and scope gates; **JSluice** is a close second for JavaScript endpoint extraction. REA should be used as a **complementary reverse-engineering/evidence interpreter**, not as an automatic scanner or legal decision engine.

---

## 2. Verified current NiaDat architecture

### 2.1 Entry points and routers

Verified in `backend/main.py`:

- Router mounts include `public_scan_router` (`/scan`), `deep_scan_router` (`/deep-scan`), `scan_unified_router` (`/scan`), `network_scanner_router` (`/network-scanner`), `evidence` routers, `consent`, `pii_scan`, etc. (`backend/main.py` lines 46, 65, 67, 82, 83, 201, 220, 237, 238).
- Health endpoint `/health` (`backend/main.py` line 260).
- Internal cron guards `_require_internal_access` restrict `/internal/*` to `127.0.0.1`, `::1`, `localhost` (`backend/main.py` lines 277–282).

### 2.2 Public URL scanner

- File: `backend/routers/public_scan.py`
- Router prefix: `/scan` (`backend/routers/public_scan.py` line 19).
- Key functions:
  - `public_scan()` — main passive scan endpoint.
  - `verify_scan()` — verification/rescan flow.
  - `claim_site()`, `verify_site()` — domain ownership claim/verify.
  - `fetch_page_with_fallback()` — HTTP fetch with browser fallback.
  - `collect_scan_pages()` — homepage + privacy/legal page discovery.
  - `analyze_pages()` — compliance indicator extraction.
  - `attach_evidence()` — evidence attribution to issues/passes (line 296).
  - `calculate_*_score()` — regional scoring.
- It fetches HTML, discovers privacy/legal pages, analyses compliance indicators, and returns scored issues with evidence URLs/excerpts/method/timestamp.

### 2.3 Deep/browser scanner

- File: `backend/services/deep_scanner.py`
- Key function: `run_deep_scan(url, timeout_seconds=45)` (line 106).
- Architecture: dual pass (pre-consent and post-consent), network request interception, consent banner clicking, cookie/storage capture, diff, signal generation.
- Playwright Chromium launched with `--no-sandbox`, `--disable-dev-shm-usage`, `--disable-blink-features=AutomationControlled` (lines 135–141).
- Browser fallback: `backend/services/browser_fallback.py` (`browser_observe()`, `_observe()`, `_interact_consent()`) is observation-only, disabled unless `BROWSER_FALLBACK_ENABLED=1` (lines 97–99, 340–355). It never clicks unless `BROWSER_INTERACT_ENABLED=1` (lines 101–102).

### 2.4 Cookie and consent detection

- File: `backend/services/cookie_consent.py`
- Key function: `detect_cookie_consent(html, visible_text, observations=None)` (line 165).
- Static indicators only: CMP scripts, banner text in banner-like elements, tag managers, own widget.
- Behavioural observations can be supplied; `pass` is deliberately impossible unless `pass_allowed(PECR_RULE_ID)` returns true, which is currently false (`backend/services/legal_rules.py` should be checked; cookie_consent imports it). This is an intentional safety gate.
- `backend/services/browser_fallback.py` classifies accept/reject/manage controls and can prefer reject.

### 2.5 Network request interception and third-party detection

- Deep scanner `on_request()` captures request URL, domain, resource type, tracker classification against `TRACKER_DOMAINS` (lines 157–173).
- Browser fallback collects request URLs and scrubs to tracker hosts only (`scrub_tracker_urls`, lines 134–147).
- Third-party attribution is limited to a hardcoded tracker-domain map (`TRACKER_DOMAINS`, lines 18–53). It does not identify arbitrary third-party APIs, vendors, or data flows beyond that list.

### 2.6 JavaScript and endpoint discovery

- **Absent.** No JS bundle parsing, source-map handling, dynamic import tracing, or endpoint extraction. Static HTML analysis only. `website_scraper.py` parses links/forms/text; no JS AST or fetch/XHR discovery.
- `fetch_privacy_page`/`fetch_legal_pages` (imported in `collect_scan_pages`) discover legal pages only.

### 2.7 Authentication/session handling

- NiaDat has its own app auth (`backend/services/auth_service.py`, `backend/routers/auth.py`), JWT, RBAC. This is for the NiaDat product, not for scanning target applications.
- Target scanning has **no authenticated crawling**. Deep scans use an anonymous Playwright context. Unified scan ownership gate (`_check_ownership`) verifies domain ownership but does not provide credentials/session to scan account areas (`backend/routers/scan_unified.py` lines 43–81).

### 2.8 API discovery and inspection

- **Absent** as an investigation capability. `backend/routers/public_scan.py` does not discover REST/GraphQL/WebSocket endpoints. Network scanner only checks TLS/headers on a domain.
- `backend/routers/network_scanner.py` exposes `/network-scanner/scan` for SSL/headers only.

### 2.9 REA integration

- **Absent.** No references to REA in `compliance-engine` code (grep found none). REA is available in this agent environment as an MCP toolset, but it is not integrated into NiaDat.

### 2.10 Evidence collection, storage, provenance, hashing

- Evidence router: `backend/routers/evidence.py`.
- Uploads files to Supabase Storage, SHA-256 hashes (`file_hash = hashlib.sha256(content).hexdigest()`, lines 62, 172), versioning (`evidence_versions`), review workflow, metadata, last-tested timestamps.
- Scan evidence is lighter-weight: `attach_evidence()` attaches `urls`, `excerpt`, `method`, `scanned_at` to each issue/pass (lines 319–333). Deep scanner signals include `evidence` arrays with source/type/value/timestamp.
- Evidence provenance for scans: method (`SCAN_METHOD_STATIC`), scanned_at, URLs. No tool version, capture hash of raw response, or reproducibility token. No immutable evidence store for raw HTTP responses/bodies.

### 2.11 Reports and exports

- `backend/routers/exports.py`, `backend/services/export_service.py`, `backend/routers/reports.py`, `report.py`, PDF generator. Evidence: export endpoints and PDF generation exist. Not audited in depth; no evidence of investigation-report templates for web app architecture.

### 2.12 Existing security scanning

- Network scanner: TLS validity/protocol, HSTS, CSP, X-Frame-Options, X-Content-Type-Options, X-XSS-Protection, referrer/permissions policy (`services/network_scanner.py`).
- PII scan router/service (`routers/pii_scan.py`, services presidio) for Shopify data.
- No active vulnerability scanning (no Nuclei/ZAP/Burp integration). Passive only.

### 2.13 Background workers and job orchestration

- Unified scan uses `threading.Thread` daemon workers (`backend/routers/scan_unified.py` lines 323–334).
- Jobs queue: `backend/jobs/queue.py`, `worker.py` (SQLite-based).
- Lead intelligence tasks: `backend/lead_intelligence/tasks.py` with Celery-like? Actually functions called by cron.
- No distributed worker/isolation for external tools. No queue for Playwright-heavy scans beyond semaphore.

### 2.14 SSRF protections, outbound restrictions, scope enforcement

- **Not implemented for target scanning.** `site_fetch.fetch_site()` uses `httpx.AsyncClient(..., follow_redirects=True)` with no IP/hostname validation (lines 84–86). No DNS resolution check, no private/loopback/link-local/metadata blocking, no redirect host validation.
- Deep scanner navigates Playwright to user URL without URL validation beyond scheme (lines 117–121).
- Ownership gate for deep scans checks domain claim but does not validate URL safety (`_check_ownership`, lines 43–81).
- Internal endpoints protected by client host only. No outbound allowlist.

### 2.15 Comparison/historical scan functionality

- Scan history endpoint (`/scan/history`) lists recent scans with score/issue counts (`scan_unified.py` lines 411–463).
- `_emit_scan_alerts` compares last two scans for score drops and new critical issues (lines 1107+).
- No structured diff of endpoints/scripts/vendors/cookies/headers/schemas. Evidence database stores issues as JSONB; comparison is ad hoc and not normalized.

---

## 3. Capability comparison matrix

Legend: ✅ implemented/strong, ◐ partial/limited, ❌ absent/not applicable.

| Capability | NiaDat current | Katana | httpx (PD) | JSluice | ZAP | Burp Community | WhatWeb | GAU | Nuclei | Syft | Trivy | Semgrep/CodeQL | CodeCharta | REA |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Technology fingerprinting | ◐ (static patterns/CMP/tracker maps) | ❌ | ◐ (status/title/tech via probes) | ❌ | ◐ (passive) | ◐ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ◐ |
| URL discovery | ◐ (homepage + legal pages) | ✅ | ◐ | ❌ | ◐ (spider) | ◐ | ❌ | ✅ (historical) | ❌ | ❌ | ❌ | ❌ | ❌ | ◐ |
| JS bundle/source-map discovery | ❌ | ✅ (links/assets) | ❌ | ✅ | ◐ | ◐ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ (reverse eng) |
| Endpoint extraction (REST/GraphQL/WS) | ❌ | ✅ | ❌ | ✅ | ✅ (OpenAPI/GraphQL) | ✅ | ❌ | ◐ (URLs only) | ◐ (templates) | ❌ | ❌ | ◐ (source) | ❌ | ✅ (static) |
| Authenticated crawling | ❌ | ✅ (recorded flows) | ❌ | ❌ | ✅ (auth contexts) | ✅ | ❌ | ❌ | ◐ (auth) | ❌ | ❌ | ❌ | ❌ | ◐ |
| Browser behaviour | ✅ (Playwright consent/tracker) | ✅ (headless) | ❌ | ❌ | ◐ (AJAX spider) | ◐ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ◐ |
| Network behaviour | ◐ (requests/cookies/storage) | ◐ | ✅ (probing) | ❌ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ◐ |
| Third-party attribution | ◐ (hardcoded tracker map) | ◐ (links) | ◐ | ◐ (URLs/secrets) | ◐ | ◐ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ◐ |
| Consent behaviour | ✅ (pre/post diff) | ❌ | ❌ | ❌ | ◐ | ◐ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ◐ |
| API intelligence | ❌ | ◐ (discovery) | ◐ (probing) | ◐ (endpoints) | ✅ | ✅ | ❌ | ❌ | ◐ | ❌ | ❌ | ◐ | ❌ | ✅ (static/runtime evidence) |
| Architecture reconstruction | ❌ | ◐ | ❌ | ◐ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ◐ | ✅ (visualization) | ✅ |
| Security assessment | ◐ (headers/TLS/passive) | ❌ | ◐ | ❌ | ✅ | ✅ | ◐ | ❌ | ✅ | ❌ | ◐ | ✅ | ❌ | ◐ |
| Source analysis | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ | ◐ | ✅ |
| Software inventory/SBOM | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ | ◐ | ◐ | ❌ | ◐ |
| Change detection | ◐ (score/issues only) | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ◐ |
| Evidence provenance | ◐ (urls/excerpt/method/time) | ❌ | ❌ | ❌ | ◐ | ◐ | ❌ | ❌ | ◐ | ◐ | ◐ | ◐ | ◐ | ✅ (evidence-oriented) |

Important distinctions:
- **Static vs runtime:** NiaDat's consent conclusions are partly runtime (Playwright) but legal verdict is intentionally not a pass. Most tools above are either static (JSluice, Semgrep) or runtime (Katana browser, ZAP proxy).
- **Discovery vs verification:** Katana/GAU discover URLs; they do not prove accessibility, auth, or vulnerability.
- **Fingerprinting vs architecture:** WhatWeb/Wappalyzer-style fingerprinting identifies technologies; architecture reconstruction requires dependency and data-flow evidence (REA/CodeCharta/Semgrep).
- **Possible vs confirmed vulnerability:** Nuclei/ZAP produce candidates/findings; confirmation requires manual verification.
- **Third-party script vs data transmission:** Detecting a script does not prove personal data was transmitted; network request/response inspection is required.
- **Source vs runtime dependency:** Semgrep/CodeQL/Syft reason about source/build dependencies; Trivy can inspect runtime artifacts but not necessarily deployed runtime.

---

## 4. Critical gap A — Authenticated application intelligence

**Current state:** Absent for target apps.

Verified:
- `backend/services/deep_scanner.py` uses an anonymous Chromium context; no login flow, credential vault, or session reuse (lines 143–150).
- `backend/routers/scan_unified.py` ownership gate only checks domain verification; no auth context (`_check_ownership`, lines 43–81).
- `backend/services/browser_fallback.py` is observation-only and has no credential handling.

**Can NiaDat investigate login/registration/dashboards/checkout/profile/subscription/deletion/admin?** No. It can scan public pages and consent behaviour only.

**Katana recorded flows:** Katana supports headless crawling and can be given authentication via headers/cookies in CLI usage (not verified in this environment; marked unverified for exact flags). It does not itself perform credential management or MFA.

**ZAP authentication/session management:** ZAP supports authentication contexts, session management, and users, but configuration is manual and complex. It can complement but not replace a purpose-built authenticated Playwright flow.

**Gaps to close (no changes made):**
1. Secure credential storage and scoped test accounts.
2. Playwright login scripts / recorded flows per target.
3. Session cookie/token capture and reuse across crawl.
4. Navigation to protected routes and form interaction.
5. Evidence capture of authenticated states (screenshots, HAR, DOM snapshots) with redaction.
6. Explicit authorization and audit trail for admin-panel testing.

---

## 5. Critical gap B — API intelligence

**Current state:** Absent.

Verified:
- No REST/GraphQL/WebSocket discovery in `public_scan.py` or `deep_scanner.py`.
- `network_scanner.py` only probes TLS/headers.
- Deep scanner captures network requests but does not parse request/response schemas or identify API operations.

**Can NiaDat discover REST/GraphQL/OpenAPI/WebSockets/auth boundaries/versions/schemas/third-party APIs?** No.

**ZAP OpenAPI/GraphQL capabilities:** ZAP can import OpenAPI and GraphQL schemas and actively test endpoints. This can complement NiaDat, but it requires schema input or discovery and careful authorization. Burp Community has similar manual capabilities but is not automatable at scale and has licensing restrictions for CI.

**Gaps to close:**
1. Endpoint discovery from JS bundles, HTML, network traffic, and common paths.
2. OpenAPI/Swagger/GraphQL schema ingestion and validation.
3. WebSocket detection and message capture.
4. Method/parameter/auth observation and schema normalization.
5. Authorization boundary testing only with explicit approval and test accounts.

---

## 6. Critical gap C — Change intelligence

**Current state:** Partial.

Verified:
- `scan_unified.py` history endpoint returns score/issue counts (lines 411–463).
- `_emit_scan_alerts` compares last two scans for score drops and new critical issues (public_scan.py lines 1107+).
- `change_detector.py` hashes regulation content only, not scan artifacts.
- No normalized snapshot of endpoints, scripts, vendors, cookies, storage, headers, technologies, or schemas. No diff engine for scan artifacts.

**Can NiaDat compare scans for new/removed endpoints, JS bundles, vendors, connections, cookies/storage, consent behaviour, payloads, headers, technologies, API schemas?** No, except score/issues.

**Evidence database support:** `deep_scan_results` stores signals/issues as JSONB and timestamps, but there is no stable finding ID, snapshot hash, or normalized entity model. Historical comparisons would be unreliable without a canonical snapshot schema and deduplication.

---

## 7. Tool evaluation

### 7.1 Katana (ProjectDiscovery)
- Unique capability: fast, configurable web crawler with JavaScript rendering, scope control, output of URLs/endpoints/assets; supports headless and passive modes.
- NiaDat equivalent: No (only shallow legal-page discovery).
- Incremental value: High for URL/asset/endpoint discovery.
- Integration: local binary or isolated worker; CLI JSON output.
- Licence: MIT (ProjectDiscovery). Verify current repo licence before adoption.
- Risks: crawler traps, scope escape, resource exhaustion; must be constrained by scope/depth/rate.
- Decision: **Adopt/test first.**

### 7.2 httpx (ProjectDiscovery)
- Unique capability: HTTP probing, status/title/tech detection, TLS/certificate, CDN/WAF detection, batch probing.
- NiaDat equivalent: Partial (NetworkScanner covers TLS/headers on one domain).
- Incremental value: Medium; useful for characterizing discovered endpoints at scale.
- Integration: CLI/binary or library; JSON output.
- Licence: MIT.
- Risks: outbound probing; must respect scope/rate.
- Decision: **Defer** until Katana discovery is in place; then test as endpoint characterizer.

### 7.3 JSluice
- Unique capability: extraction of URLs, paths, secrets, and API endpoints from JavaScript.
- NiaDat equivalent: None.
- Incremental value: High for JS-heavy apps and hidden endpoints.
- Integration: Go binary; JSON output.
- Licence: MIT (BishopFox). Verify version/licence.
- Risks: malicious JS/source maps; must run in isolated worker and treat output as untrusted.
- Decision: **Adopt/test first.**

### 7.4 OWASP ZAP
- Unique capability: passive proxy inspection, spider, AJAX spider, OpenAPI/GraphQL import, auth contexts, active scanning.
- NiaDat equivalent: Partial passive network observation; no proxy/API testing.
- Incremental value: High for API security and passive inspection.
- Integration: Docker/daemon; API-driven.
- Licence: Apache 2.0.
- Risks: active scanning can impact targets; must be operator-approved and scoped.
- Decision: **Defer** active use; test passive proxy/API import capabilities first.

### 7.5 Burp Suite Community
- Unique capability: interactive proxy, manual testing, repeater, intruder (limited), extensions.
- NiaDat equivalent: None.
- Incremental value: Medium for manual analyst workflows.
- Integration: GUI/manual; not suitable for automated workers.
- Licence: PortSwigger freeware with restrictions (no CI/automation at scale; check current licence).
- Risks: manual-only, licensing constraints.
- Decision: **Reject** for automated pipeline; keep as analyst tooling outside NiaDat.

### 7.6 WhatWeb
- Unique capability: technology fingerprinting (CMS/frameworks/server).
- NiaDat equivalent: Partial (static patterns).
- Incremental value: Medium but overlapping with httpx/Wappalyzer-style detection.
- Integration: Ruby CLI.
- Licence: GPL (verify).
- Risks: maintenance/dependency (Ruby), fingerprint accuracy.
- Decision: **Defer**; evaluate Wappalyzer-style libraries or httpx tech detection first.

### 7.7 GAU (GetAllUrls)
- Unique capability: historical URL discovery from Wayback/Common Crawl/OTX.
- NiaDat equivalent: None.
- Incremental value: Medium for legacy/removed endpoints.
- Integration: Go CLI.
- Licence: MIT.
- Risks: historical URLs may be stale/out of scope; requires scope filtering.
- Decision: **Defer**; useful after core discovery pipeline exists.

### 7.8 Nuclei
- Unique capability: template-based vulnerability candidate detection.
- NiaDat equivalent: None (no active scanning).
- Incremental value: Medium/High for candidate detection.
- Integration: Go CLI; JSON output.
- Licence: MIT (ProjectDiscovery) with template licensing nuances.
- Risks: active probing; false positives; target impact; must never run automatically against arbitrary URLs.
- Decision: **Defer** active scanning; allow only controlled, authorized, rate-limited tests.

### 7.9 Syft
- Unique capability: SBOM generation from containers/filesystems/images.
- NiaDat equivalent: None.
- Incremental value: High only when source/artifacts are available.
- Integration: CLI; JSON/CycloneDX/SPDX.
- Licence: Apache 2.0.
- Risks: low (offline artifact analysis).
- Decision: **Defer** until source/artifact ingestion exists.

### 7.10 Trivy
- Unique capability: vulnerability scanning of containers/filesystems/dependencies.
- NiaDat equivalent: None.
- Incremental value: Medium/High for artifact security.
- Integration: CLI.
- Licence: Apache 2.0.
- Risks: offline DB updates; low runtime risk.
- Decision: **Defer** with Syft.

### 7.11 Semgrep / CodeQL
- Unique capability: static source-code security and quality analysis.
- NiaDat equivalent: None.
- Incremental value: High when customer source is available.
- Integration: Semgrep CLI (OSS) and CodeQL CLI (GitHub licence constraints).
- Licence: Semgrep OSS (LGPL? verify); CodeQL has licence restrictions for non-GitHub use.
- Risks: source access, compute cost, false positives.
- Decision: **Defer** Semgrep (OSS) for source-analysis module; reject CodeQL unless licence permits.

### 7.12 CodeCharta
- Unique capability: codebase visualization and metrics.
- NiaDat equivalent: None.
- Incremental value: Medium (visualization, not detection).
- Integration: Java/Node tooling.
- Licence: BSD-3 (verify).
- Risks: heavy dependency; visualization only.
- Decision: **Defer/Reject** for core pipeline; consider only for due-diligence reporting.

### 7.13 REA
- Unique capability: reverse engineering, decompilation, architecture reconstruction, evidence-based analysis.
- NiaDat equivalent: None.
- Incremental value: High for complex JS apps and technical due diligence.
- Integration: MCP toolset (already available in this environment) or standalone.
- Licence: verify repository/licence.
- Risks: can over-interpret; must not become legal determinations.
- Decision: **Adopt/test first** as complementary analysis layer.

### Overlap decisions
- Katana vs GoSpider: Katana has broader ProjectDiscovery ecosystem and JSON integration; GoSpider is redundant. Prefer Katana.
- WhatWeb vs Wappalyzer/httpx: prefer httpx tech detection or a lightweight library; WhatWeb adds Ruby dependency.
- Katana vs Playwright crawler: complementary; Katana for discovery, Playwright for behaviour.
- ZAP vs Burp Community: ZAP is automatable and open source; Burp Community is manual/licence-limited.
- REA vs JSluice: JSluice for fast endpoint extraction; REA for deeper architecture/reverse engineering.
- REA vs CodeCharta: REA for analysis, CodeCharta for visualization; not interchangeable.
- Nuclei vs existing checks: Nuclei adds active vulnerability candidates; existing checks are passive compliance signals.
- Syft/Trivy vs existing dependency analysis: none exists; both deferred until artifact ingestion.

---

## 8. REA integration recommendation

REA can help with:
- Understanding complex JavaScript applications and bundle structure.
- Reconstructing application architecture and integrations.
- Tracing features/workflows from observable code.
- Investigating undocumented APIs.
- Technical due diligence and legacy assessment.
- Migration/modernisation planning.

REA cannot establish without runtime evidence:
- Actual user behaviour, consent outcomes, or data transmission.
- Confirmed vulnerabilities or exploitability.
- Legal/compliance status.
- Production configuration or runtime dependencies not present in artifacts.

**Recommended evidence exchange format (JSON):**

```json
{
  "finding_id": "REA-2026-0001",
  "target": "https://example.com",
  "scope": "authorized-passive",
  "observation": "Endpoint /api/v2/orders discovered in bundle main.js",
  "evidence_type": "static_code",
  "evidence_source": "main.js.map",
  "capture_timestamp": "2026-11-06T00:00:00Z",
  "tool": "REA",
  "tool_version": "unknown",
  "reference": "https://example.com/static/main.js.map#L120",
  "confidence": 0.7,
  "reproducibility": "repeatable",
  "integrity_hash": "sha256:...",
  "analyst_interpretation": "Possible order API; requires runtime verification",
  "verification_status": "unverified"
}
```

REA-generated conclusions must be marked `verification_status` and must not become automatic legal/compliance determinations. NiaDat's compliance verdicts should remain based on observed evidence and reviewed legal rules.

---

## 9. Recommended target architecture

Modular pipeline with a common evidence model:

1. Target registration & authorization (existing: claim/verify site, ownership gate).
2. Technology fingerprinting (NiaDat static + httpx/WhatWeb candidate).
3. URL and asset discovery (Katana passive + GAU deferred).
4. JavaScript and source-map analysis (JSluice + REA).
5. Browser behavioural investigation (existing Playwright deep scanner + browser fallback).
6. Network and API inspection (existing network scanner + Katana/JSluice endpoints + ZAP passive).
7. Authenticated workflow investigation (new module, Playwright recorded flows).
8. Static/source analysis where source available (Semgrep deferred).
9. Security assessment (existing passive + Nuclei controlled).
10. Evidence normalization (common finding schema, hashes, provenance).
11. Historical comparison (snapshot diff engine).
12. Investigation report (existing reports/exports extended).

Investigation outputs must be separated:
- Privacy behaviour investigation.
- Security investigation.
- Application architecture investigation.
- API and integration mapping.
- Technical due diligence.
- Migration/modernisation intelligence.

Technical observations must remain separate from legal conclusions (as already done in `cookie_consent.py`).

---

## 10. Security and isolation assessment

Verified risks:
- **SSRF not protected:** `site_fetch.fetch_site()` follows redirects with no IP/hostname validation (`backend/services/site_fetch.py` lines 84–86). Deep scanner navigates to user URL without validation (`deep_scanner.py` lines 117–121).
- **No outbound allowlist** or DNS rebinding protection.
- **Redirect scope escape** possible because `follow_redirects=True` and no host check.
- **Private/loopback/link-local/metadata access** possible via crafted URL.
- **Cookie/token leakage:** deep scanner captures cookie values (truncated to 50 chars) and stores in DB; potential sensitive data retention.
- **Browser isolation:** Playwright runs in same container with `--no-sandbox`; no separate worker or seccomp profile.
- **File download/execution risks:** evidence router downloads files from stored URLs (`evidence.py` lines 410–433) and writes temp files.
- **Malicious source maps/JS:** no sandboxed JS analysis currently; JSluice/REA would introduce this risk.
- **Resource exhaustion:** browser semaphore (MAX_CONCURRENT=2) exists (`browser_fallback.py` lines 19, 105–113) but no global rate limit for external tools.
- **Active scanning:** no Nuclei/ZAP active scanning currently. Must not be auto-run.
- **Cross-tenant leakage:** scan history filtered by `organization_id` (scan_unified.py lines 426, 436); ownership gate exists. But site_claims matching is by domain only, not org (lines 59–71), which may allow cross-tenant visibility of verified domains.

Recommendations:
- Implement SSRF guard before any external tool integration: URL scheme allowlist, DNS resolution, IP range blocking (private, loopback, link-local, metadata), redirect host validation, outbound proxy/allowlist.
- Keep passive observation default; active probing requires explicit operator approval and scope.
- Isolate browser and external tools in separate containers/workers with resource limits.
- Redact/truncate sensitive values; avoid storing full cookies/tokens.
- Add audit logging and tenant isolation tests.

---

## 11. Licensing and cost assessment

- Prefer free/open-source tools. All candidate tools listed are OSS except Burp Community (freeware restrictions) and CodeQL (licence constraints).
- Actual costs: compute for Playwright/JS analysis, storage for evidence, maintenance of tool wrappers, false-positive triage.
- No paid licence required for recommended first tests (Katana, JSluice, REA). ZAP/Nuclei deferred but OSS.
- Licence verification needed before adoption (exact versions and current licence terms were not verified from repositories in this audit; claims marked unverified where applicable).

---

## 12. Adopt / test / defer / reject

### Adopt/test first (max 5)
1. Katana — deep URL/asset/endpoint discovery.
2. JSluice — JS endpoint/secret-pattern extraction.
3. REA — architecture reconstruction and reverse engineering.
4. Existing Playwright deep scanner enhancements (authenticated flows) — internal, not new tool.
5. Evidence normalization module — internal.

### Defer
- httpx (PD) — after Katana.
- ZAP passive proxy/API import — after scope/auth model.
- GAU — historical URLs.
- Nuclei — controlled active scanning only.
- Syft/Trivy — after artifact ingestion.
- Semgrep — after source ingestion.
- WhatWeb — fingerprinting overlap.

### Reject
- Burp Community for automated pipeline (manual/licence constraints).
- CodeCharta for core pipeline (visualization only; heavy).
- CodeQL unless licence permits.
- GoSpider (redundant with Katana).

---

## 13. Controlled evaluation plan

Targets (explicitly authorized only):
1. Shopify storefront.
2. JavaScript-heavy web application.
3. Authenticated web application with test account.

Methodology:
- Run existing NiaDat passive + deep scan baseline.
- Run Katana in scope-limited passive mode.
- Run JSluice on discovered JS bundles.
- Optionally REA on bundles for architecture.
- Compare findings with deduplication.

Metrics:
- Newly discovered URLs.
- Newly discovered API endpoints.
- Newly discovered scripts.
- Newly identified third-party domains.
- Newly observed browser behaviours.
- Authenticated workflows successfully investigated.
- Evidence attribution completeness.
- Duplicate findings.
- False-positive rate.
- Runtime and resource consumption.
- Incremental findings over existing scanner.

Fair comparison requires same target, same time window, same scope, same rate limits, and normalized finding IDs.

---

## 14. Prioritized implementation roadmap

Phase 1 (safety first):
- Implement SSRF guard and redirect validation.
- Add URL/scope validation to all fetch/browser paths.
- Tenant isolation review for site_claims.

Phase 2 (discovery):
- Katana worker with JSON output and scope constraints.
- JSluice worker for JS bundles.
- Evidence normalization schema and finding IDs.

Phase 3 (behaviour):
- Authenticated Playwright flows with secure credential handling.
- Network/API capture and schema normalization.

Phase 4 (analysis):
- REA integration via evidence exchange format.
- Historical snapshot diff engine.

Phase 5 (security candidates):
- ZAP passive/API import and controlled Nuclei tests.

---

## 15. Explicit unknowns and assumptions

- Exact versions/licences of external tools were not verified from repositories in this audit (no network verification performed). Claims about licences are provisional and must be verified before adoption.
- Katana/JSluice/ZAP exact CLI flags and auth support are assumed from general knowledge; verify before implementation.
- `legal_rules.pass_allowed` implementation not fully inspected; cookie_consent depends on it.
- Evidence storage uses Supabase in code, but deployment notes say Supabase removed; possible stale dependency. Verify deployment configuration.
- `site_claims` schema lacks `organization_id`; cross-tenant implications inferred.
- No runtime scans were executed against external targets (per rules).

---

## 16. Repository paths and evidence

- `backend/main.py` — router mounts, internal guards.
- `backend/routers/public_scan.py` — public scanner, evidence attachment, alerts.
- `backend/routers/scan_unified.py` — unified scan, ownership gate, history.
- `backend/routers/network_scanner.py` — network scanner API.
- `backend/routers/evidence.py` — evidence storage/versioning/review.
- `backend/routers/deep_scan.py` — deep scan API.
- `backend/services/deep_scanner.py` — Playwright deep scanner.
- `backend/services/browser_fallback.py` — browser observation fallback.
- `backend/services/cookie_consent.py` — consent detection.
- `backend/services/network_scanner.py` — TLS/header checks.
- `backend/services/site_fetch.py` — shared fetcher (SSRF gap).
- `backend/services/website_scraper.py` — static page discovery.
- `backend/services/change_detector.py` — regulation hash change detection.
- `backend/jobs/queue.py`, `worker.py` — job queue.
- `backend/lead_intelligence/tasks.py` — background lead tasks.
- `backend/migrate.py` — schema (deep_scan_results, passive_scan_cache, evidence tables).
- `backend/requirements.txt` — dependencies (Playwright, httpx, BeautifulSoup, tldextract).

---

## Final decision table

| Decision | Recommendation |
|---|---|
| Existing scanner sufficient? | No for broad web-app investigation; yes for compliance scanning |
| Most important missing capability | Authenticated application and API intelligence |
| Best first tool to test | Katana (passive, scoped) |
| Best REA integration approach | Evidence-exchange JSON, verification-gated, no automatic legal determinations |
| Best API investigation approach | JSluice discovery + ZAP passive/OpenAPI import (deferred) |
| Best authenticated investigation approach | Playwright recorded flows with secure credentials (new module) |
| Most important security blocker | Absence of SSRF protection and scope enforcement |
| Immediate implementation priority | SSRF guard + scope validation before any external tool |
