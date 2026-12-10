# Web Application Investigation — Phase 2 Capability and Architecture Gap Audit

**Date:** 2026-11-06  
**Repository:** `compliance-engine/`  
**Previous audit preserved:** `docs/WEB-APPLICATION-INVESTIGATION-CAPABILITY-AUDIT.md`  
**Mode:** Audit only. No code, dependency, configuration, schema, deployment or service changes.

---

## 1. Executive verdict

NiaDat remains a **compliance-first website scanner with deterministic evidence**, not a general web-application investigation platform. Phase 2 confirms the previous audit's core findings: SSRF/browser isolation gaps are real and production-relevant; JavaScript/API intelligence is absent; authenticated investigation is absent; change intelligence is limited to score/issue comparisons; external tools are not integrated.

The most serious blockers are **SSRF/redirect handling and browser execution isolation**, followed by **absence of a canonical scan snapshot/evidence model**. These must be fixed before any external scanner is introduced.

The best near-term evolution is not "install many scanners", but to build a **small, composable investigation pipeline** around:

1. A strict URL/scope/SSRF guard.
2. An isolated browser worker with CDP capture.
3. Katana + JSluice for discovery/extraction.
4. A canonical scan snapshot and diff engine.
5. REA as analyst-side reverse-engineering support.

---

## 2. Revalidation of previous audit

| Previous finding | Classification | Evidence |
|---|---|---|
| SSRF protections absent from `site_fetch.py` | CONFIRMED | `backend/services/site_fetch.py` lines 84–86: `httpx.AsyncClient(timeout=timeout, follow_redirects=True)`; no IP/hostname validation. |
| Redirects followed without destination validation | CONFIRMED | Same as above; `follow_redirects=True`, no redirect host check. |
| Deep scanner navigation without comprehensive URL validation | CONFIRMED | `backend/services/deep_scanner.py` lines 117–121 only adds `https://` if scheme missing. |
| Playwright launched with `--no-sandbox` | CONFIRMED | `backend/services/deep_scanner.py` lines 136–141; `backend/services/browser_fallback.py` line 155. |
| Cookies/sensitive values retained in scan results | CONFIRMED (partial redaction) | Deep scanner truncates cookie values to 50 chars (`deep_scanner.py` line 239) but stores cookies in signals/DB; browser fallback stores cookie values without truncation (`browser_fallback.py` lines 170–172). |
| Site ownership claims potentially shared across organizations | CONFIRMED | `backend/routers/scan_unified.py` `_check_ownership()` lines 59–71 queries all verified `site_claims` without `organization_id`. |
| No authenticated target-application scanning | CONFIRMED | Deep scanner uses anonymous context (`deep_scanner.py` lines 143–150); no credential handling. |
| No structured API inventory | CONFIRMED | No REST/GraphQL/WebSocket discovery in `public_scan.py` or `deep_scanner.py`. |
| No JavaScript bundle analysis | CONFIRMED | `website_scraper.py` parses links/text only; no JS AST/source-map handling. |
| No normalized scan snapshots or detailed change detection | CONFIRMED | History compares score/issues (`scan_unified.py` lines 411–463); `_emit_scan_alerts` compares last two scans (public_scan.py lines 1107+). |
| No distributed isolation for external scanning tools | CONFIRMED | In-process threads (`scan_unified.py` lines 323–334); browser semaphore only (`browser_fallback.py` lines 105–113). |

---

## 3. Security blockers (production exposure)

### 3.1 URL-fetching and browser-navigation paths

Verified routes/code paths that fetch or navigate to user-supplied URLs:

- `backend/services/site_fetch.py::fetch_site()` — all passive scanner fetches.
- `backend/routers/public_scan.py::fetch_page_with_fallback()` — HTTP + optional Chromium fallback.
- `backend/routers/public_scan.py::public_scan()`, `verify_scan()`, `collect_scan_pages()` — homepage + discovered pages.
- `backend/routers/scan_unified.py::_run_passive_scan_background()` and `_run_deep_scan_background()` — background fetch/navigation.
- `backend/services/deep_scanner.py::run_deep_scan()` — Playwright navigation.
- `backend/services/browser_fallback.py::_observe()` — Playwright navigation.
- `backend/services/network_scanner.py::NetworkScanner.scan()` — socket + HTTP to user domain.
- `backend/services/consent_service.py` — HTTP GET to user URL.
- `backend/services/website_scraper.py` — fetches robots/sitemap/discovered URLs.
- `backend/routers/evidence.py` — downloads stored evidence URLs via `urllib.request.urlopen()` (lines 414–415).

### 3.2 SSRF assessment

Current architecture cannot prevent access to:

- Loopback/private/link-local/metadata IPs (no IP validation).
- Redirect destinations outside scope (`follow_redirects=True`, no host check).
- DNS rebinding (no pinned resolution).
- Non-HTTP schemes (scheme only checked in deep scanner; network scanner assumes HTTPS).
- Unusual encodings/IPv4-mapped IPv6 (not handled).

**Severity:** High for multi-tenant SaaS. Any user-supplied URL can cause server-side requests to internal services or cloud metadata. Browser `--no-sandbox` increases container escape risk.

### 3.3 Required remediation acceptance criteria

Before external tool integration, NiaDat must implement:

1. URL parser validation (scheme allowlist: http/https only).
2. DNS resolution before request.
3. IP range blocking: loopback, private, link-local, multicast, metadata (169.254.169.254), IPv4-mapped IPv6.
4. Redirect chain validation (each hop re-validated).
5. DNS pinning/re-resolution protection (re-resolve and compare).
6. Browser navigation under same guard.
7. Outbound proxy or egress allowlist.
8. Resource/time/concurrency limits.
9. Secret/cookie redaction.
10. Audit logging of all outbound requests.

---

## 4. JavaScript bundle and source-map intelligence

### 4.1 Current state

Absent. No bundle parsing, source maps, dynamic imports, manifest handling, or endpoint extraction.

### 4.2 Tool assessment

- **JSluice** (BishopFox, MIT): extracts URLs, paths, secrets from JS. Best first tool. Verified repo: `https://github.com/BishopFox/jsluice`. Last commit 3 years ago but stable.
- **LinkFinder** (GerbenJavado, MIT): endpoint regex extraction; last commit 7 years ago. Redundant with JSluice; defer/reject.
- **SecretFinder**: regex secret detection; overlap with JSluice; defer.
- **getJS/JSParser**: collection/parsing helpers; lower value; defer.
- **Source-map analysis**: high value; can be done with standard JS tooling (no new dependency initially) and REA.
- **Webpack/Vite manifests**: can be parsed with standard JSON parsing; no external tool needed.
- **Dynamic imports**: require browser/CDP or AST traversal; Katana/JSluice partially cover.

### 4.3 Evidence classification

Every extracted endpoint must be classified:

1. `STATIC_REFERENCE` — found in source/bundle.
2. `RUNTIME_OBSERVED` — observed in browser traffic.
3. `ACCESSIBILITY_VERIFIED` — independently checked within authorized scope.
4. `AUTHENTICATION_REQUIRED` — requires auth.
5. `HISTORICAL_REFERENCE` — from GAU/wayback.
6. `UNVERIFIED` — insufficient evidence.

NiaDat must not treat a static reference as proof of a live API. Correlation requires normalized endpoint keys (method + normalized path + host) and evidence records with tool/version/hash.

### 4.4 Client-side supply-chain intelligence

NiaDat can infer, but not verify, client-side packages from bundles:
- Package names/versions may be embedded in bundle metadata, source maps, or CDN URLs.
- Source-map exposure can reveal original paths and dependencies.
- CDN-hosted libraries can be identified by URL.
- Dependency changes can be detected by bundle hash/endpoint set changes.

**Boundary:** Public bundles do not constitute a complete or verified SBOM. Versions inferred from filenames/paths are not verified package inventory. Do not claim SBOM from public JS.

---

## 5. Browser instrumentation and runtime intelligence

### 5.1 Current Playwright capabilities

`deep_scanner.py` captures:
- Cookies, localStorage, sessionStorage.
- Network requests (URL/domain/resource type/tracker).
- Consent banner click outcome.
- Diff of pre/post state.

`browser_fallback.py` additionally captures trackers, cookies, HTML, consent controls, and interaction evidence.

### 5.2 Missing browser instrumentation

Not currently captured:
- CDP events (Network, Runtime, DOM, Console).
- HAR exports.
- Initiator information.
- Redirect chains.
- WebSocket frames.
- Response headers/status (request only captured).
- Console errors/uncaught exceptions.
- DOM mutations.
- Dynamic script loading.
- Service workers.
- JS coverage.
- IndexedDB/Cache Storage.
- Form interactions beyond consent.

Recommendation: Implement CDP instrumentation inside the existing Playwright architecture (Playwright supports CDP sessions) rather than adding another browser framework.

### 5.3 Interaction coverage

Current scanner cannot discover functionality hidden behind menus, modals, tabs, accordions, search, login, registration, checkout, subscription, account settings, privacy controls. It only attempts consent banner clicks. Authenticated workflows require a new module.

---

## 6. Authenticated application investigation architecture

### 6.1 Design (no implementation)

1. **Authorization**: explicit target authorization record with scope, test account approval, and operator approval.
2. **Credential handling**: encrypted credential vault scoped to organization and target; never stored in scan results; redacted from logs.
3. **Workflow execution**: Playwright recorded flows (codegen or manual scripts) stored as versioned artifacts.
4. **Session management**: capture cookies/storage state; handle expiry and re-auth; detect MFA/OAuth limitations.
5. **Evidence capture**: HAR, screenshots, DOM snapshots, network metadata; redact secrets/PII.
6. **Correlation**: associate evidence with workflow ID, identity context, timestamp, and scan snapshot.
7. **Isolation**: separate worker, no cross-target credential reuse.

### 6.2 OAuth/OIDC and MFA

Automated login may fail on MFA or OAuth consent screens. Support:
- Test accounts without MFA where possible.
- Storage-state reuse.
- Manual login bootstrap (human-in-the-loop) for MFA.
- Documented limitations; never bypass MFA.

### 6.3 Scope

Authenticated investigation must be opt-in, authorized, and not part of default customer scans.

---

## 7. API intelligence and contract reconstruction

### 7.1 Minimum evidence for API claims

- `STATIC_REFERENCE`: endpoint string in JS/HTML.
- `RUNTIME_OBSERVED`: actual request captured.
- `ACCESSIBILITY_VERIFIED`: response received within scope.
- `AUTHENTICATION_REQUIRED`: 401/403 or auth header observed.
- Schema claims require request/response samples and parameter observation; a single captured request is not a complete contract.

### 7.2 Architecture

1. Discover candidates (JSluice + Katana + runtime capture).
2. Normalize endpoint key (host + method + normalized path).
3. Capture request/response metadata (headers, status, content-type, sample body).
4. Infer schema from samples (types, required fields).
5. Detect auth requirements (headers, 401/403).
6. Detect versions/deprecation from path and response.
7. Store as API inventory with evidence references.
8. ZAP/OpenAPI import as optional enrichment, operator-approved.

---

## 8. Traffic interception and proxies

| Tool | Strength | Fit for NiaDat |
|---|---|---|
| mitmproxy | Python-programmable, WebSocket support, HAR/export, automation | Best automation component for NiaDat |
| ZAP | Passive proxy, spider, OpenAPI/GraphQL import, active scanning | Good for API import/passive; active only approved |
| Burp Community | Manual testing, repeater | Analyst-only; licence/automation limits |
| Caido | Modern proxy, collaboration | Optional analyst tool; not core |

Recommendation: mitmproxy for automated traffic capture/export; ZAP for optional API security testing; Burp/Caido analyst-only.

---

## 9. AI-agent and MCP-driven investigation

| Tool | Repo | Licence | Role |
|---|---|---|---|
| Playwright MCP | Microsoft (official) | MIT/Apache (verify) | Analyst-side browser interaction; not production scanner |
| Crawl4AI | `unclecode/crawl4ai` | Apache 2.0 | LLM-friendly crawling; exploratory, not deterministic evidence |
| Browser-use | `browser-use/browser-use` | MIT | AI browser agent; analyst/exploratory only |
| Stagehand | `browserbase/stagehand` | MIT | AI-assisted browser actions; analyst/exploratory |
| REA | `morluto/rea` | MIT | Reverse engineering/evidence interpretation; analyst-side |

Rules:
- Deterministic production scanning must remain code-driven and reproducible.
- AI agents may assist interpretation but must not replace evidence collection.
- Playwright MCP and REA can run as analyst-side tools without embedding in backend.
- "Engineer Anything" is not an independent product; only `morluto/rea` is the official REA repo.

---

## 10. Infrastructure and external attack-surface intelligence

Tools: Amass, Subfinder, DNSx, Tlsx, Naabu, Shodan, Censys, SecurityTrails.

Recommendation: separate optional module, not part of default website compliance scan. Requires explicit authorization and scope. High value for technical due diligence and attack-surface monitoring.

---

## 11. Data-flow attribution (potential differentiator)

Target chain:

`User action → JavaScript initiator → network request → destination vendor → transmitted data → consent state → evidence`

### Required correlation

- User interaction events (clicks, form submits).
- JS initiator (stack trace via CDP).
- Request URL/domain/method.
- Request payload metadata (not necessarily full body).
- Response status/content-type.
- Cookies/storage before/after.
- Consent state at event time.
- Timestamps with millisecond precision.
- Evidence hash and capture method.

### Necessary evidence for personal-data transmission

A third-party request alone does not prove personal data transmission. Required:
- Request payload or URL parameters containing data category.
- Initiator context.
- Destination domain/vendor.
- Consent state.
- Redacted evidence sample.

If insufficient, return `INCONCLUSIVE`. Never manufacture a complete chain from partial observations.

---

## 12. Change intelligence and historical model

### Canonical snapshot (conceptual)

Entities:
- `ScanSnapshot` (id, target, timestamp, tool versions, hashes)
- `DiscoveredUrl`
- `ScriptAsset` (url, hash, source-map ref)
- `ThirdPartyDomain`
- `ApiEndpoint` (host, method, normalized path, auth, schema hash)
- `CookieSnapshot`
- `StorageSnapshot`
- `SecurityHeaderSnapshot`
- `TechnologyFingerprint`
- `ConsentObservation`
- `AuthenticatedWorkflowResult`

Diffing compares stable IDs/hashes between snapshots. Report:
- New/removed third parties.
- New/removed endpoints.
- Changed payloads/schemas.
- New/removed scripts.
- Changed consent behaviour.
- New security exposures.
- Changed auth behaviour.

Minimum viable: store normalized JSON snapshot with hashes; diff by entity key.

---

## 13. White-box and software architecture intelligence

| Tool | Value | Notes |
|---|---|---|
| REA | High | Reverse engineering, architecture reconstruction; analyst-side |
| Semgrep | High | Source security/quality; requires source access |
| CodeQL | Medium/High | Licence constraints; verify |
| CodeCharta | Medium | Visualization only |
| Sourcetrail/CodeSee/Sourcegraph | Medium | Navigation; maintenance/licence verify |
| Lizard | Low/Medium | Complexity metrics |

Distinguish black-box website investigation from source-code analysis. REA remains evidence-oriented, not a legal decision engine.

---

## 14. Updated tool comparison (selected)

| Tool | Repo/Docs | Licence | Maintenance | Incremental value | Decision |
|---|---|---|---|---|---|
| Katana | `projectdiscovery/katana` | MIT | Active | High discovery | TEST |
| JSluice | `BishopFox/jsluice` | MIT | Stable (3 yrs) | High JS extraction | TEST |
| LinkFinder | `GerbenJavado/LinkFinder` | MIT | Stale (7 yrs) | Low (redundant) | REJECT |
| mitmproxy | `mitmproxy/mitmproxy` | MIT | Active | High traffic capture | TEST/ADOPT |
| ZAP | OWASP | Apache 2.0 | Active | API/passive | DEFER |
| Burp Community | PortSwigger | Freeware limits | Active | Manual only | REJECT (automation) |
| Caido | Caido | Freemium | Active | Analyst proxy | DEFER |
| Crawl4AI | `unclecode/crawl4ai` | Apache 2.0 | Active | Exploratory crawling | DEFER (analyst) |
| Browser-use | `browser-use/browser-use` | MIT | Active | AI browser agent | DEFER (analyst) |
| Stagehand | `browserbase/stagehand` | MIT | Active | AI browser actions | DEFER (analyst) |
| REA | `morluto/rea` | MIT | Active | Reverse engineering | TEST/ADOPT (analyst) |
| Nuclei | `projectdiscovery/nuclei` | MIT | Active | Vulnerability candidates | DEFER (controlled) |
| Syft/Trivy | Anchore/Aqua | Apache 2.0 | Active | SBOM/vuln | DEFER |
| Semgrep | Semgrep | OSS (verify) | Active | Source analysis | DEFER |
| CodeQL | GitHub | Licence constraints | Active | Deep source analysis | REJECT unless licence permits |
| CodeCharta | MaibornWolff | BSD (verify) | Active | Visualization | DEFER/REJECT |
| Amass/Subfinder/etc. | ProjectDiscovery | MIT | Active | Infra discovery | DEFER (separate module) |
| GAU/waybackurls | lc/gau | MIT | Active | Historical URLs | DEFER |

---

## 15. Minimal-cost recommended stack

**Adopt/test first:**
1. Katana
2. JSluice
3. mitmproxy
4. REA (analyst-side)
5. Internal evidence normalization + snapshot diff

**Defer:** ZAP passive, Nuclei, Syft/Trivy, Semgrep, GAU, infra tools, Crawl4AI/Browser-use/Stagehand.

**Reject for core pipeline:** LinkFinder, Burp Community automation, CodeQL (unless licence), CodeCharta (core), GoSpider (redundant).

---

## 16. Proposed target architecture

Modules:
1. Target registration & authorization (existing).
2. SSRF/scope guard (new, mandatory).
3. Isolated browser worker (Playwright + CDP).
4. Discovery worker (Katana).
5. JS extraction worker (JSluice).
6. Traffic capture (mitmproxy) optional.
7. Evidence normalization (common finding schema).
8. Snapshot store + diff engine.
9. Authenticated workflow module (opt-in).
10. API inventory module.
11. Security candidate module (controlled).
12. Reporting (existing exports extended).

Common evidence model fields:
- finding_id, target, scope, observation, evidence_type, source, capture_timestamp, tool, tool_version, reference, confidence, reproducibility, integrity_hash, analyst_interpretation, verification_status.

---

## 17. Security acceptance criteria

- All outbound requests pass SSRF guard.
- Redirects validated per hop.
- Browser runs in isolated container with seccomp/no-new-privileges.
- No `--no-sandbox` in production unless documented and mitigated.
- Credential/cookie redaction.
- Tenant isolation tests for site_claims and scan history.
- Resource limits on all workers.
- Audit logs for active testing.
- Explicit approval for active scans.

---

## 18. Prioritized roadmap

Phase 1: SSRF guard + scope validation + browser isolation + redaction.  
Phase 2: Evidence normalization + snapshot/diff model.  
Phase 3: Katana + JSluice workers.  
Phase 4: CDP instrumentation + JS/runtime evidence.  
Phase 5: Authenticated workflow module (opt-in).  
Phase 6: API inventory.  
Phase 7: mitmproxy traffic capture.  
Phase 8: Controlled Nuclei/ZAP.  
Phase 9: REA analyst integration.  
Phase 10: Infra module (separate).

---

## 19. Controlled proof-of-capability plan

Targets (authorized only):
1. Shopify storefront.
2. JS-heavy web app.
3. Authenticated app with test account.

Compare existing NiaDat vs candidate combinations. Measure:
- New URLs, JS refs, API candidates, runtime-confirmed endpoints.
- Third-party domains and attributed data transmissions.
- Authenticated workflows covered.
- Evidence completeness, reproducibility, false positives, duplicates.
- Runtime/resource consumption.

Fair comparison: same target, time window, scope, rate limits, normalized finding IDs.

---

## 20. Commercial product boundaries

### 20.1 Website Privacy Investigation
- Target: website owners/compliance teams.
- Input: URL, authorization, optional consent observations.
- Method: passive + browser consent observation.
- Deliverables: consent findings, tracker inventory, privacy signals, evidence.
- Cannot claim: legal compliance certification, proof of personal data transmission without payload evidence.

### 20.2 Web Application Intelligence and Reverse Engineering
- Target: security/due-diligence teams.
- Input: authorized target, optional source/bundles.
- Method: discovery + JS extraction + REA + browser runtime.
- Deliverables: architecture map, endpoints, integrations, components.
- Cannot claim: complete source recovery, confirmed vulnerabilities.

### 20.3 Technical Security and Software Due Diligence
- Target: investors/acquirers.
- Input: source/artifacts or authorized black-box target.
- Method: white-box + black-box + SBOM (where available).
- Deliverables: dependency inventory, risk findings, architecture.
- Cannot claim: complete SBOM from public bundles, confirmed exploitability.

These should be separate service offerings sharing one evidence infrastructure, not one oversized scanner.

---

## 21. Evidence-chain acceptance test

Test chain:

`User action → JS initiator → network request → destination vendor → transmitted data → consent state → evidence`

For each link specify:
- Required observation.
- Capture method.
- Evidence format.
- Correlation ID.
- Timestamp requirements.
- Confidence classification.
- Inconclusive conditions.

The system must return `INCONCLUSIVE` when evidence is insufficient. Never manufacture a complete chain from partial observations.

---

## 22. Unresolved questions and assumptions

- Exact tool versions/licences not verified beyond web search snippets; verify before adoption.
- `legal_rules.pass_allowed` behaviour not fully inspected.
- Supabase usage vs deployment notes may be stale.
- `site_claims` schema lacks org_id; cross-tenant risk inferred.
- No runtime scans executed (per rules).
- AI agent tools are exploratory and not suitable for deterministic evidence.

---

## Final decision table

| Question | Required conclusion |
|---|---|
| Is NiaDat currently a general web-app investigation platform? | No |
| What is its strongest existing capability? | Deterministic website compliance scanning with evidence |
| What are its most serious security blockers? | SSRF, redirect handling, browser `--no-sandbox`, tenant isolation |
| What is the biggest JavaScript intelligence gap? | No bundle/source-map/endpoint extraction |
| What browser instrumentation is missing? | CDP events, HAR, WebSocket, console, DOM mutations, storage, initiator |
| What is required for authenticated investigation? | Authorized test accounts, secure credential vault, recorded workflows, isolated worker |
| What is required for API reconstruction? | Normalized endpoint inventory with evidence and schema samples |
| Can NiaDat attribute actual third-party data transmission? | Not currently; only request observation, not payload attribution |
| What is the best role for mitmproxy? | Automated traffic capture/export in isolated worker |
| What is the best role for Playwright MCP? | Analyst-side exploratory browser interaction |
| What is the best role for REA? | Analyst-side reverse engineering and architecture reconstruction |
| What are the five most valuable external tools? | Katana, JSluice, mitmproxy, REA, Nuclei (controlled) |
| What should remain analyst-only? | Burp/Caido, AI browser agents, REA deep dives |
| What should never run automatically? | Active Nuclei/ZAP scans, authenticated scans, infra discovery |
| What must be fixed before integration? | SSRF guard, scope validation, browser isolation, redaction |
| What should be implemented first? | SSRF guard + scope validation |
