# NiaDat — Phase 3.1 Remediation Specification

**Date:** 2026-11-06  
**Repository:** `compliance-engine/`  
**Preserved inputs:**  
- `docs/WEB-APPLICATION-INVESTIGATION-CAPABILITY-AUDIT.md`  
- `docs/WEB-APPLICATION-INVESTIGATION-PHASE-2-AUDIT.md`  
- `docs/WEB-APPLICATION-INVESTIGATION-PHASE-3-SECURITY-REMEDIATION-DESIGN.md`

**Mode:** Audit and design only. No code, dependency, configuration, schema, deployment or service changes.

---

## 1. Audit posture and scope

This specification converts the Phase 3 remediation design into an implementation-oriented specification.

It adds corrected priority, mandatory controls, test matrices and acceptance criteria. It does not implement controls.

Security claims are limited to:
- confirmed implementation facts,
- demonstrated vulnerabilities,
- potential vulnerabilities,
- design recommendations,
- unverified assumptions.

No proposed control is treated as existing until verified in code, negative tests pass and deployment-level verification is complete.

---

## 2. Corrected threat model and trust boundaries

### 2.1 Assets

- Target website content.
- Cookies, storage, session state, tokens.
- Network requests/responses and payloads.
- Screenshots, HTML, policy excerpts.
- PII and personal-data flows.
- Scan results, evidence, reports.
- NiaDat credentials and internal service credentials.

### 2.2 Actors

- NiaDat organization / user.
- Compliance auditor / analyst.
- Backend service.
- Browser worker.
- Target web application.
- Third-party vendor / tracker / API.
- Internal NiaDat services.

### 2.3 Trust boundaries

1. Untrusted client → NiaDat API/backend.
2. NiaDat backend → target web app via guarded egress.
3. Browser worker → target web app / outbound network via controlled proxy.
4. Authenticated analyst → NiaDat evidence/storage.
5. Internal NiaDat services → external/internal systems.

### 2.4 Threats and mapped controls

| Threat | Current posture | Design requirement |
|---|---|---|
| SSRF to internal/private target | Confirmed absent in `site_fetch.py`, deep scanner, browser fallback | P0 centralized egress guard |
| Redirect bypass | Confirmed unsafe due to follow-redirects and no hop validation | P0 redirect validation |
| DNS rebinding | Unverified / design required | P0 DNS/IP enforcement |
| Browser sandbox escape | Confirmed `--no-sandbox` usage | P1 browser isolation |
| Cross-tenant scan access | Potential/confirmed design flaw in ownership check | P0.5 tenant-scoped authorization |
| Sensitive cookie/token retention | Confirmed/partial redaction | P2 redaction |
| Evidence download SSRF | Design requirement | P0.5/P2 |
| Malicious source map / JS / download | Design requirement | browser/tool sandbox + redaction |
| Resource exhaustion | Partial browser semaphore | P0/P4 limits |
| Active scanning impact | No active scanning integrated | P4 approval/model |

### 2.5 Corrected threat statement

The primary residual security risk before remediation is a **backend-orchestrated outbound request path that can reach non-public network destinations through redirect, DNS rebinding, browser navigation or direct transport**. Secondary risk is **cross-tenant deep-scan authorization**, which becomes more important once authenticated or browser-based expansion is considered.

---

## 3. Complete outbound-request inventory

### 3.1 Inventory source and status

| ID | Path / function | Category | User/discovered/redirect/stored/browser/tool | Validation status | Internal risk | Remediation |
|---|---|---|---|---|---|---|
| OI-01 | `backend/services/site_fetch.py::fetch_site` | Outbound GET | user + discovered | None | Confirmed high | P0 |
| OI-02 | `backend/routers/public_scan.py::fetch_page_with_fallback` | Outbound GET/Browser fallback | user + discovered | None | Confirmed high | P0 |
| OI-03 | `backend/services/deep_scanner.py::run_deep_scan` | Browser nav | user | scheme-only | Confirmed high | P0 + P1 |
| OI-04 | `backend/services/browser_fallback.py::_observe` | Browser nav | user | None | Confirmed high | P0 + P1 |
| OI-05 | `backend/services/network_scanner.py::scan` | DNS/socket/HTTP | user domain | TLS/socket only | Confirmed high | P0 |
| OI-06 | `backend/services/consent_service.py` | Outbound GET | user URL | None | Confirmed high | P0 |
| OI-07 | `backend/services/website_scraper.py::fetch_page`, legal/robot/sitemap fetchers | Discovered/user URLs | user/discovered | None | Confirmed high | P0 |
| OI-08 | `backend/routers/evidence.py::get_evidence_suggestions` | Evidence download | stored URL | None | Design risk | P0.5/P2 |
| OI-09 | `backend/services/lead_intelligence/*` | Discovery/scan | lead/user-derived | Partial | Internal/customer scope | P0/P4 |
| OI-10 | Future external scanning tools | External tool | authorized scan | Not implemented | Design required | P0 before integration |

### 3.2 Redirect, DNS, browser, tool and internal-service paths

- Redirect paths use `follow_redirects=True` in `site_fetch.py::fetch_site`, `network_scanner.py`, consent service, lead intelligence, feed pipelines. Deep scanner uses Playwright navigation. Evidence uses `urllib.request.urlopen`.
- Browser subresource and navigation paths are in deep scanner/browser fallback.
- External scanning tools are not integrated yet; design must require all future tools to resolve through the guarded egress layer.
- NiaDat internal service outbound calls exist (OpenAI, Supabase, Stripe, SMTP, Ollama, GitHub, Slack/Jira/Zendesk, etc.) and are service-controlled; they should be inventoried separately from target-scan SSRF.

### 3.3 Unverified paths

- Full list of all NiaDat internal service outbound calls was not exhaustively audited in this phase.
- Browser outbound subresource behavior after consent interactions is partially observed; full CDP coverage not implemented.
- DNS rebinding protection status is unverified beyond absence of validation.
- External tool integration design is unverified.

---

## 4. Revised target architecture

### 4.1 Layers

1. **Authorization layer**
2. **Scope/normalization layer**
3. **SSRF/egress enforcement layer**
4. **Browser worker isolation layer**
5. **Evidence capture/redaction layer**
6. **Investigation/job orchestration layer**
7. **Reporting/evidence store layer**

### 4.2 Trust boundaries

- Client → backend: untrusted.
- Backend → target: validated and enforced.
- Browser worker → proxy → target: isolated.
- Analyst → storage: tenant-scoped.

### 4.3 Architecture requirements

- URL scheme allowlist: `http`, `https`.
- DNS resolution + IP classification before connect.
- Block loopback, private, link-local, multicast, reserved, metadata ranges.
- IPv6 and IPv4-mapped IPv6 handling.
- Redirect hop validation with re-resolution/re-check.
- DNS rebinding protection.
- Connection-time destination enforcement (proxy/transport).
- Browser proxy enforcement; WebSocket/QUIC/WebRTC/service-worker/download controls.
- Timeouts, size limits, redirect limits, concurrency.
- Redaction before persistence; trusted storage; retention/deletion.

---

## 5. Corrected implementation sequence and file/function mapping

### 5.1 Corrected priority ordering

Corrected order:

1. **P0 — Outbound SSRF/egress enforcement.**
2. **P0.5 — Tenant-scoped deep-scan authorization.**
3. **P1 — Browser worker isolation.**
4. **P2 — Evidence redaction/retention/security.
5. **P3 — Authenticated investigation architecture.**
6. **P4 — Regression tests and operational monitoring.

Rationale: tenant authorization is elevated because the deep-scan ownership check is global by domain and therefore must be corrected before browser instrumentation or authenticated investigation is introduced. SSRF remains first because it is the foundational outbound boundary and prerequisite for safe external tool integration.

### 5.2 P0 — Outbound SSRF/egress enforcement

| File / function | Root cause | Proposed design change | Acceptance criteria | Negative tests | Deployment/rollback |
|---|---|---|---|---|---|
| `backend/services/site_fetch.py::fetch_site` | No URL validation, redirects, IP | Central guard before httpx client | private/metadata denied; redirects validated; allowed public scan works | private ranges, metadata, redirect, rebinding, encoding, loop | backend deploy; rollback guard |

| `backend/routers/public_scan.py::fetch_page_with_fallback` | Binds fetch and browser fallback to unsafe path | Use guarded fetch + isolated browser through guard | fallback safe | fallback redirects, browser subresources | backend/browser |
| `backend/services/deep_scanner.py::run_deep_scan` | Scheme-only validation, `--no-sandbox` | Guard + isolated worker | safe nav | browser nav tests | infra |
| `backend/services/browser_fallback.py::_observe` | Browser nav unguarded | Proxy/worker | safe subresources | browser tests | infra |
| `backend/services/network_scanner.py::scan` | Direct socket/HTTP | Guard | private/metadata denied | network tests | backend |
| `backend/services/consent_service.py` | Unvalidated URL | Guard | safe | consent tests | backend |
| `backend/services/website_scraper.py` | Discovered URLs via fetch | Guard each hop | safe | scraper tests | backend |

### 5.3 P0.5 — Tenant-scoped deep-scan authorization

| File / function | Root cause | Proposed design change | Acceptance criteria | Tests | Deployment/rollback |
|---|---|---|---|---|---|
| `backend/routers/scan_unified.py::_check_ownership` | Global verified-domain check, no org scope | Require org-scoped verified ownership or explicit authorized domain mapping | Org B cannot deep-scan Org A verified domain | cross-org tests | backend/db migration if schema changed |

| `backend/routers/public_scan.py` claim/verify | IP-based/global ownership model | Separate public verification from org ownership; enforce org linkage for scans | tenant tests | integration | backend/db |
| `backend/migrate.py` site_claims schema | No `organization_id` | Design migration | migration | — | db |

### 5.4 P1 — Browser worker isolation

| File / function | Root cause | Proposed change | Acceptance criteria |
|---|---|---|---|
| `backend/services/deep_scanner.py` | `--no-sandbox`, in-process | Isolated container/worker, sandbox-capable browser, proxy | no no-sandbox in prod; safe subresources |

| `backend/services/browser_fallback.py` | `--no-sandbox`, semaphore only | isolated worker | safe |

### 5.5 P2 — Evidence redaction/retention

| File / function | Root cause | Proposed change | Acceptance criteria |
|---|---|---|---|
| `backend/services/deep_scanner.py`, `browser_fallback.py`, `backend/routers/evidence.py` | Cookie/body/storage retention, no file validation | redaction before persistence, metadata-first, trusted storage, retention/deletion | secrets redacted; raw evidence restricted |

---

## 6. Tenant authorization matrix

| Operation | Actor | Scope | Current check | Status | Required remediation |
|---|---|---|---|---|---|
| Deep scan creation | Org A user | Target domain | Global verified claim | Potential flaw | Org-scoped verified domain |
| Deep scan access | Org A user | Scan result | `organization_id` | Confirmed | Keep org filter; add tests |
| Scan history | Org user | Scans | Org filter | Confirmed | Keep |
| Evidence by task | Org | Task | Task-level | Potential | Add org/task boundary tests |
| Claim/verify | Public user/IP | Domain | IP-based | Design | Org vs public boundary |
| Background deep scan | System | Scan ID | scan ID | Confirmed | Keep |
| Export/report | Org | Assessment/task | likely org | Potential | Add org boundary |

### 6.1 Confirmed vs potential findings

- **Confirmed implementation issue/design risk:** `site_claims` has no organization ownership; deep scan ownership check queries verified domains globally.
- **Potential authorization issue:** evidence listing may be task-scoped but not fully org-scoped in all paths.
- **Confirmed:** scan history is filtered by organization.
- **Confirmed:** deep scan results have organization_id.
- **Not proven:** exploitable cross-tenant access without multi-tenant data/fixtures.

---

## 7. SSRF and egress bypass test matrix

| ID | Test | Expected |
|---|---|---|
| SSRF-01 | Private IPv4 | deny |
| SSRF-02 | Private IPv6 | deny |
| SSRF-03 | Loopback | deny |
| SSRF-04 | Link-local | deny |
| SSRF-05 | Cloud metadata | deny |
| SSRF-06 | IPv4-mapped IPv6 | deny |
| SSRF-07 | Redirect to prohibited | deny |
| SSRF-08 | DNS rebinding | deny/rebind-safe |
| SSRF-09 | Redirect loop | fail/handled |
| SSRF-10 | Unusual encoding | parse-safe |
| SSRF-11 | Scheme | allowlist only |
| SSRF-12 | Browser subresource | proxy/blocked |
| SSRF-13 | WebSocket/QUIC/WebRTC | blocked/default deny |
| SSRF-14 | Evidence download redirect | validate/deny |
| SSRF-15 | Oversized response | reject |
| SSRF-16 | Excessive redirects/timeouts | reject/fail closed |

Use mocks/local fixtures; no production probing.

---

## 8. Browser isolation test matrix

| ID | Test | Expected |
|---|---|---|
| BRW-01 | Browser sandbox | enabled in production |
| BRW-02 | `--no-sandbox` | disabled/absent in production |
| BRW-03 | Seccomp/no-new-privs | enabled |
| BRW-04 | Read-only FS | enforced |
| BRW-05 | Egress proxy | enforced |
| BRW-06 | Resource limits | enforced |
| BRW-07 | Lifecycle cleanup | guaranteed |
| BRW-08 | Cross-target isolation | per-scan context |
| BRW-09 | Credential/session isolation | isolated |
| BRW-10 | Downloads | blocked/quarantined/no exec |

---

## 9. Evidence protection and deletion test matrix

| ID | Test | Expected |
|---|---|---|
| EVD-01 | Cookie/token redaction | redacted before persist |
| EVD-02 | Authorization header capture | not retained |
| EVD-03 | Request/response body retention | restricted/metadata |
| EVD-04 | Screenshot/storage PII | redacted |
| EVD-05 | Evidence download redirect | validate/deny |
| EVD-06 | File type/archive | allowlist/no extract |
| EVD-07 | Retention/deletion | implemented + tested |
| EVD-08 | Integrity hash | verified |

---

## 10. Deployment and rollback strategy

- Use phased rollout: feature flag, shadow, canary, full.
- Keep rollback: disable new egress path/browser isolation mode, fallback to guarded legacy if available, kill switch.
- No deployment changes in this phase.

---

## 11. Independent security acceptance checklist

- Negative SSRF tests pass.
- Browser isolation tests pass.
- Tenant cross-access tests pass.
- Evidence redaction/retention tests pass.
- Deployment-level verification completed.
- Manual security review.
- No safety claim without negative tests.

---

## 12. Unresolved assumptions

- Exact multi-tenant data distribution.
- Browser vendor support for all isolation controls.
- Internal service outbound inventory completeness.
- Legal/security ownership model for site claims.

---

## 13. Final operational posture

Based on current code:
- Existing website scanning operations are **not safe to continue without restriction** until SSRF/egress and browser isolation are remediated.
- Tenant authorization must be corrected before any authenticated investigation or browser expansion.
- Evidence protection must precede unrestricted raw evidence retention.

Final answer to proposed expansion:
- Safe to continue existing operations: **No**, not in current unhardened state; only after P0/P1 and gating.
- Safe to introduce passive discovery tools: **No**, blocked until SSRF/egress and browser isolation complete.
- Safe to introduce browser instrumentation: **No**, blocked until P1.
- Safe to introduce active scanning: **No**, blocked until P0/P4 and approval.
- Safe to introduce authenticated investigation: **No**, blocked until P0.5, P1, P2 and credential design.

**Conclusion:** NiaDat is not currently safe to expand investigation capability with external tools or authenticated/browser workflows. The immediate remediation sequence is P0 outbound containment, followed by P0.5 tenant-scoped deep-scan authorization, then P1 browser isolation, P2 evidence protection, P3 authenticated design, and P4 regression/monitoring.
