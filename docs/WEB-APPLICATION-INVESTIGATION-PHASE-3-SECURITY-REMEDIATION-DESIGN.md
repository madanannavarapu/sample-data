# NiaDat — Phase 3 Security Remediation Design and Implementation Readiness Audit

**Date:** 2026-11-06  
**Repository:** `compliance-engine/`  
**Previous audits preserved:**  
- `docs/WEB-APPLICATION-INVESTIGATION-CAPABILITY-AUDIT.md`  
- `docs/WEB-APPLICATION-INVESTIGATION-PHASE-2-AUDIT.md`

**Mode:** Audit and design only. No code changes, dependency changes, configuration changes, schema changes, deployments, service restarts or external target scans.

---

## 1. Executive security verdict

NiaDat is **not safe today to expand into new external scanning-tool integration**, new browser instrumentation, active scanning, or authenticated investigation, without first remediating the identified SSRF, redirect, browser isolation and evidence/tenant issues.

The existing scanner can continue limited operations only as long as it remains behind compensating controls that are only partially present. The critical unresolved work is:

1. **Network-level egress enforcement** for every outbound request.
2. **Browser isolation and lifecycle hardening**.
3. **Evidence redaction/retention**.
4. **Tenant-scoped ownership and evidence access**.
5. Regression tests.

The highest-priority remediation is **P0 — centralized SSRF and egress containment**. Without it, any new tool or browser worker would inherit unsafe request paths.

---

## 2. Complete outbound-request inventory

### 2.1 Confirmed and inferred outbound paths

| # | Source file / function | Entry point / caller | User-controlled? | Existing validation | Redirect behaviour | DNS/IP validation | Internal-network risk | Required remediation |
|---|---|---|---|---|---|---|---|---|
| 1 | `backend/services/site_fetch.py::fetch_site` | `backend/routers/public_scan.py`, `backend/services/website_scraper.py`, etc. | Yes (scan target URL) | None for URL; only retry handling | `follow_redirects=True` | None | Yes | P0 |
| 2 | `backend/routers/public_scan.py::fetch_page_with_fallback` | Public scan, verify, scan endpoints | Yes | None | via `fetch_site` / Playwright fallback | None | Yes | P0 |
| 3 | `backend/services/deep_scanner.py::run_deep_scan` | `backend/routers/scan_unified.py::_run_deep_scan_background` | Yes | Scheme-only check | Playwright follows redirects | None | Yes | P0 + browser isolation |
| 4 | `backend/services/browser_fallback.py::_observe` | Browser fallback decision and call | Yes | None | Playwright follows redirects | None | Yes | P0 + browser isolation |
| 5 | `backend/services/network_scanner.py::NetworkScanner.scan` | `backend/routers/network_scanner.py` | Yes (domain) | None | `follow_redirects=True` | Socket TLS check only | Yes | P0 |
| 6 | `backend/services/consent_service.py` | Consent scan endpoints/services | Yes | None | `follow_redirects=True` | None | Yes | P0 |
| 7 | `backend/services/website_scraper.py::fetch_page`, `fetch_legal_pages`, robots/sitemap fetchers | Scan pipeline | Yes/discovered URLs | None | via `fetch_site` | None | Yes | P0 |
| 8 | `backend/routers/evidence.py::get_evidence_suggestions` | Evidence endpoint | No (stored storage URL) | No redirect validation | `urllib.request.urlopen` follows redirects | None | Yes | P1 |
| 9 | `backend/services/lead_intelligence/*` | Internal lead discovery / scanner | Yes (lead domains) | None / partial | `follow_redirects=True` | Some env flags | Yes | P0 for new paths; classify internal vs customer scope |
| 10 | `backend/services/refresh_shopify_token.py` | Internal maintenance script | Internal endpoint | Internal token checks | httpx default | Internal scope acceptable | Low for production scanner |
|  ️ | `backend/services/connectors/*` | Internal connector operations | Internal/service-controlled | Internal auth | Varies | Internal scope acceptable | Low |

### 2.2 Categories

- User-supplied URL: `fetch_site`, deep scanner, browser fallback, network scanner, consent service, scraper.
- Discovered URL: scraper link following, legal-page discovery, robots/sitemap, JS-driven future discovery.
- Redirect destination: httpx `follow_redirects=True`, Playwright navigation, `urllib` follows redirects.
- Stored evidence URL: evidence suggestions download.
- Browser navigation/subresource: deep scanner, browser fallback.
- JavaScript-triggered: captured but not yet acted upon except consent; future tooling must use same guard.
- External scanning tools: not integrated yet; any future tool must route through guarded egress layer.
- DNS/socket/TLS: network scanner uses `socket.create_connection` + `ssl` directly.

---

## 3. Central SSRF and egress enforcement architecture

### 3.1 Layered design

NiaDat should enforce at three layers:

1. **Application validation layer** — validate URL before request.
2. **Network transport layer** — enforce resolved IP and redirect destinations.
3. **Egress policy layer** — proxy/firewall allowlist and rate limits.

Do not rely on application-level validation alone. Real enforcement must be at connection time.

### 3.2 Canonical URL parsing

Recommended implementation:

- Use `urllib.parse.urlsplit`.
- Require scheme `http` or `https` only.
- Require hostname.
- Reject userinfo.
- Normalize IDNA.
- Derive authorized target domain/scope for comparison.

### 3.3 DNS and IP classification

- Resolve DNS before request via controlled resolver path.
- Collect resolved IP addresses for hostname.
- Block:
  - `0.0.0.0/8`
  - `10.0.0.0/8`
  - `127.0.0.0/8`
  - `169.254.0.0/16`
  - `172.16.0.0/12`
  - `192.0.0.0/24`
  - `192.168.0.0/16`
  - `198.18.0.0/15`
  - `198.51.100.0/24`
  - `203.0.113.0/24`
  - IPv6 unique local `fc00::/7`, link-local `fe80::/10`, loopback `::1`, IPv4-mapped IPv6, reserved.
- Block cloud metadata endpoints, especially `169.254.169.254`.
- Use `ipaddress` module.

### 3.4 DNS rebinding / redirect safety

- Re-resolve and re-validate after each redirect.
- Compare resolved IP sets.
- Block redirects to private/metadata destinations.
- Use DNS pinning or custom resolver as appropriate.
- Block excessive redirects (`max_hops`).

### 3.5 Connection-time enforcement

- httpx: use custom transport or outbound proxy that resolves and validates destination immediately before connect.
- Browser: use controlled proxy; Chromium `--proxy-server`; optionally `--host-resolver-rules` or browser-level network policy.
- Playwright context: route/proxy configuration where supported.

### 3.6 Browser subresource and WebSocket restrictions

- Configure browser proxy to only allow target scope.
- Disable non-http schemes.
- Block WebSocket to private/internal destinations via proxy/routing.
- Use per-scan context isolation.

### 3.7 Proxy / egress enforcement

- Preferred: dedicated egress proxy (mitmproxy) or platform proxy.
- Allowlist destination domains per scan scope.
- Reject non-allowlisted destinations.
- Log egress.

### 3.8 Limits

- Timeouts: per-request.
- Response size: max bytes.
- Redirects: max hops.
- Concurrency: semaphore.
- Rate limits.

---

## 4. Browser worker isolation design

### 4.1 Current state

- `backend/services/deep_scanner.py` uses Playwright Chromium headless, args include `--no-sandbox`, `--disable-dev-shm-usage`, `--disable-blink-features=AutomationControlled`.
- `backend/services/browser_fallback.py` uses Playwright Chromium headless, args include `--no-sandbox`, `--disable-dev-shm-usage`.
- In-process thread and semaphore only.

### 4.2 Required design

- Dedicated browser worker/container per scan or org; no shared long-lived browser for scans.
- Use Chromium sandbox normally; `--no-sandbox` should be removed for production unless deployed in a user-namespace-capable container.
- Add seccomp, `no-new-privileges`, AppArmor/SELinux where supported.
- Filesystem read-only / temp cleanup.
- Network via guarded proxy.
- CPU/memory limits via cgroups/agent limits.
- Browser lifecycle close in `finally`.
- Context isolation per scan.
- Credential/session state isolated; no cross-target reuse.
- Downloaded files blocked or quarantined, no execution, deletion after capture.

### 4.3 Severity

High. Existing `--no-sandbox` reduces browser isolation and may expose host/container. Production deployment should use sandbox-capable runtime or isolated container.

---

## 5. Evidence protection design

### 5.1 Current issues

- Cookies captured; deep scanner truncates values but persistence still occurs; browser fallback stores full cookie values.
- HAR not captured; request/response bodies not retained.
- Screenshots/storage not redacted.
- Evidence download via stored URL with no redirect validation.
- No file type validation/archive extraction safety.
- Retention/deletion not designed in audit.

### 5.2 Design

- Redact before persistence.
- Metadata-first capture.
- Restricted raw evidence: store excerpts/hashes; avoid full PII bodies unless necessary and encrypted/retention controlled.
- Integrity hash.
- Access audit.
- Retention/delete policy.
- Evidence download redirects validated.
- File type allowlist; size limit; no arbitrary archive extraction.

---

## 6. Tenant isolation findings

### 6.1 `site_claims`

Schema has no `organization_id` (`backend/migrate.py` lines 962–972). Ownership keyed by URL + `owner_ip`.

- Public claim/verify uses client IP as owner (`backend/routers/public_scan.py` lines 1626–1692).
- Deep scan ownership check queries all verified claims without org filter (`backend/routers/scan_unified.py` lines 59–71).

Classification:
- **Confirmed implementation design issue / likely authorization flaw** for multi-tenant deep scanning: a verified domain can authorize deep scans for another organization because check is global by domain.
- Not automatically exploitable without prior organization data, but inconsistent with multi-tenant product design.

### 6.2 Tenant-sensitive operations

- Scan history filtered by organization (`scan_unified.py` lines 426, 436).
- Deep scan results include organization_id.
- Evidence endpoints may not consistently scope by org/task (design review).
- Background workers by scan ID.

Required concrete tests:
- Org B cannot access Org A scan history.
- Org B cannot access Org A deep scan.
- Org B cannot access Org A evidence for task owned by Org A.
- Cross-org deep scan denied after ownership fix.

---

## 7. Security regression test matrix

| Area | Test | Expected |
|---|---|---|
| SSRF | private IPv4 | deny |
| SSRF | private IPv6 | deny |
| SSRF | loopback/link-local | deny |
| SSRF | cloud metadata | deny |
| SSRF | IPv4-mapped IPv6 | deny |
| SSRF | redirect to prohibited | deny |
| SSRF | DNS rebinding | deny/rebind-safe |
| SSRF | redirect loop | fail/handled |
| SSRF | unusual encoding | parse-safe |
| SSRF | scheme | allowlist http/https only |
| Browser | subresource to prohibited | blocked via proxy |
| Browser | WebSocket | blocked/internal denied |
| Evidence | download redirect | validate/deny |
| Limits | oversized response | reject |
| Limits | excessive redirects | reject |
| Limits | timeout | fail closed |
| Tenant | cross-org scan | deny |
| Tenant | cross-org evidence | deny |
| Redaction | cookie/token | redacted/not persisted |

Use mocks/local fixtures; no production probing.

---

## 8. Implementation boundaries

### 8.1 Existing modules likely to change

- `backend/services/site_fetch.py`
- `backend/routers/public_scan.py::fetch_page_with_fallback`
- `backend/services/deep_scanner.py`
- `backend/services/browser_fallback.py`
- `backend/services/network_scanner.py`
- `backend/routers/scan_unified.py::_check_ownership`
- `backend/routers/evidence.py`

### 8.2 New modules justified

- `backend/services/ssrf_guard.py` (or `egress_guard.py`)
- `backend/services/browser_worker.py`
- `backend/services/evidence_redaction.py`
- `backend/services/scope.py`

### 8.3 Dependencies

Prefer existing: `httpx`, `tldextract`, `python-dotenv`, Playwright. New network/DNS libraries only if needed; avoid new deps.

### 8.4 Schema/deployment

- No schema migration initially required unless changing `site_claims` ownership model.
- Browser isolation requires deployment target change.
- Proxy/egress may require infrastructure change.

---

## 9. Implementation sequence

| Priority | Item | Exact files/functions | Root cause | Proposed change | Acceptance criteria | Tests | Deployment | Risks / rollback |
|---|---|---|---|---|---|---|---|---|
| P0 | SSRF/egress | `site_fetch.py::fetch_site`, deep/browser/nav | No IP/redirect validation | Central guard + transport enforcement | Private/metadata denied; redirects validated | unit tests | backend deploy | rollback guard |
| P0 | DNS/browser egress | browser contexts | No proxy validation | proxy + host rules | no internal egress | browser tests | backend/browser deploy | rollback browser config |
| P1 | Browser isolation | deep_scanner/browser_fallback | `--no-sandbox`, in-process | container/worker + sandbox | no host process risk | integration | infra deploy | rollback container |
| P2 | Evidence redaction | deep_scanner, browser_fallback, evidence | full cookie/body storage | redaction/metadata-only | no secrets retained | unit | backend | low risk |
| P3 | Tenant authz | scan_unified::_check_ownership, site_claims | global domain check | org-scoped claims | cross-org denied | integration tests | backend/db migration if needed | low risk |
| P4 | Regression/monitoring | tests | missing coverage | tests + audit logs | safe rollout | test matrix | CI/backend | medium |

---

## 10. Deliverables required from this phase

- Complete outbound-request inventory.
- SSRF/egress architecture.
- Browser isolation architecture.
- Evidence protection design.
- Tenant isolation findings.
- Security regression test matrix.
- Implementation sequence.
- Deployment/rollback.
- Unresolved assumptions.

---

## 11. Final safety decision

**Is NiaDat safe to expand with external scanning tools today?**

- **Safe to continue existing operations?** Partially, but not safely hardened. The SSRF and browser isolation gaps mean passive operations are still risky.
- **Safe to introduce passive discovery tools?** **No**, not today. Only after P0/P1 and scope controls.
- **Safe to introduce browser instrumentation?** **No**, not today. Existing `--no-sandbox` and unvalidated navigation make it unsafe without isolation.
- **Safe to introduce active scanning?** **No**. Requires SSRF guard, approval, limits, monitoring.
- **Safe to introduce authenticated investigation?** **No**. Requires secure credential vault, isolated browser, auth flow design, authorization.

**Clear answer:** NiaDat should **not** expand with external scanning tools or authenticated investigation today. The immediate posture should be: freeze new scanner/browser integrations until centralized SSRF/egress containment and browser isolation are implemented and regression-tested.
