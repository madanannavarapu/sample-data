# NiaDat — Next Move Execution Record

**Date:** 2026-11-06  
**Repository:** `compliance-engine/`  
**Sources:** Phase 3.1 Security Remediation Design, Phase 3.1 Remediation Specification, POC Test Plan and Evidence Schema.  
**Mode:** Audit/design only — no installs, scans, code changes, config changes, schema changes, deployments or service restarts.

---

## 1. Finalized POC scope — provisional

**First POC target:** One authorized UK Shopify storefront.

**POC scope:**

- Pre-consent tracking / storage detection.
- Accept vs reject consent behaviour.
- HAR capture and payload inspection.
- Personal-data transmission relevance.
- Initiator attribution.
- Remediation verification flow.

**POC exclusions:**

- Server-to-server / off-device traffic.
- Authenticated application workflows.
- Full consent-state matrix beyond accept/reject unless time permits.
- Broad multi-site investigation platform.

**Status:** Draft/provisional scope — final target approval and legal/regulatory sign-off remain outstanding.

---

## 2. Phase 3.1 security gates status

| Gate | Design status | Implementation status | Verification status |
|---|---|---|---|
| P0 — SSRF / egress enforcement | Complete design | Pending | Pending |
| P0.5 — Tenant-scoped deep-scan authorization | Complete design | Pending | Pending |
| P1 — Browser worker isolation | Complete design | Pending | Pending |
| P2 — Evidence redaction / retention | Complete design | Pending | Pending |
| P3 — Authenticated investigation design | Complete design | Pending | Pending |
| P4 — Regression tests / monitoring | Complete design | Pending | Pending |

**Gate completion requirement:** No live Shopify POC, browser instrumentation expansion, or external scanning-tool integration should proceed until the applicable security gates are implemented and verified.

---

## 3. Local-fixture testing next move

**Next engineering step:** Build and run local HTML/JS fixtures for:

- Pre-consent capture.
- Accept / reject capture.
- HAR / payload capture.
- Consent diff.
- Initiator attribution input.
- Remediation comparison input.

**Constraint:** Local fixtures only; no external target scans.

**Live Shopify POC:** Blocked until Phase 3.1 security gates are complete and verified.

---

## 4. Execution decision

- **Action:** Record next-move execution state after POC draft approval.
- **Finalized scope:** Provisional POC scope documented.
- **Security gates:** Designs complete; implementation/verification pending.
- **Local-fixture testing:** Next step, not yet executed.
- **Live Shopify POC:** Blocked pending security remediation completion.

---

## 5. Unresolved items

- Final authorized Shopify target.
- Final legal / regulatory mapping approval.
- Phase 3.1 implementation completion.
- Local fixture implementation.
- Live POC authorization and scheduling.
