# POC Test Plan and Evidence Schema — First Privacy Behaviour Investigation

**Date:** 2026-11-06  
**Repository:** `compliance-engine/`  
**Mode:** Draft for POC execution; audit/design constraints still apply — no installs, scans, code changes, config changes, schema changes, deployments or service restarts.

---

## 1. Objective

Validate that the minimal investigation stack — Playwright + Chromium + CDP/HAR + REA + NiaDat engines — can deliver a credible, evidence-backed **UK-focused Privacy Behaviour Investigation** against a single authorized Shopify storefront.

The POC should prove the core loop:

**URL entered → consent behaviour observed → tracking/data requests captured → personal-data relevance assessed → initiator attribution → fix/remediation verification → report**

---

## 2. POC scope

### In scope

- Pre-consent tracking/storage detection.
- Accept vs reject consent behaviour.
- HAR capture and payload inspection.
- Personal-data transmission relevance.
- Initiator attribution for at least one finding.
- Remediation verification flow.

### Out of scope for first POC

- Server-to-server / off-device traffic.
- Authenticated application workflows.
- Full consent-state matrix beyond accept/reject, unless time permits.
- Broad multi-site investigation platform.

---

## 3. Authorized target profile

- One UK Shopify storefront.
- Authorized development / test store.
- Uses at least one third-party analytics / advertising / fingerprinting SDK.
- Has a consent banner or CMP.

---

## 4. Execution sequence

1. **Local fixture first**
   - Build small local HTML/JS fixture to test CDP/HAR capture, consent capture, diffs.
   - No external target.

2. **Authorized Shopify POC target**
   - Use an authorized dev/test Shopify store.
   - Keep scope tight.

3. **Capture phase**
   - Pre-consent capture.
   - Consent-state capture.
   - Post-consent capture.

4. **Finding phase**
   - Derive findings from captured evidence.

5. **Attribution phase**
   - For selected finding, use CDP initiator metadata + REA code-level attribution.

6. **Remediation phase**
   - If a fix exists or is simulated, re-run and compare.

---

## 5. Test scenarios

### Scenario 1 — Pre-consent detection

- Load target page with no prior consent.
- Capture cookies/storage/localStorage/sessionStorage.
- Capture network.
- Capture HAR.
- Determine whether non-essential storage or requests fire before consent.

### Scenario 2 — Accept vs reject

- Run accept-all.
- Run reject-all.
- Capture state and network.
- Diff.

### Scenario 3 — Personal-data transmission

- Capture HAR with request payloads.
- For tracker requests, inspect whether personal-data fields are present.
- Correlate with consent state.

### Scenario 4 — Initiator attribution

- Select a specific tracker request.
- Use CDP initiator metadata.
- Use REA for code-level attribution.
- Produce evidence-grade reference.

### Scenario 5 — Remediation verification

- Apply / simulate fix.
- Re-run same consent scenario.
- Compare evidence.

---

## 6. POC success criteria and metrics

The first investigation should demonstrate all of:

1. Pre-consent storage/request detection works.
2. Accept/reject capture works.
3. HAR payload capture works.
4. Personal-data transmission can be assessed.
5. Initiator attribution can be produced for at least one finding.
6. Pre/post consent diff can be produced.
7. Remediation verification can be conceptually demonstrated.

### POC metrics

- Newly discovered tracker domains/scripts.
- Pre-consent violations.
- Post-consent personal-data transmissions.
- Initiator attribution success.
- False positives.
- Runtime / resource consumption.
- Evidence completeness.

---

## 7. Evidence schema draft

The POC evidence record should preserve the Phase 2 exchange format and add privacy-specific fields.

```json
{
  "finding_id": "PB-2026-0001",
  "target": {
    "url": "https://authorized.example",
    "domain": "example.com",
    "scope": "authorized_poc"
  },
  "scope": {
    "organization_id": null,
    "authorization": "authorized_poc",
    "legal_regulation": ["UK_GDPR", "PECR"]
  },
  "observation": {
    "category": "pre_consent_tracking",
    "summary": "string"
  },
  "evidence_type": "browser_network",
  "evidence_source": "playwright_cdp",
  "capture_timestamp": "ISO-8601 UTC",
  "tool": {
    "name": "Playwright",
    "version": "unknown",
    "cdp_version": "unknown"
  },
  "reference": {
    "url": "string | null",
    "file": "string | null",
    "symbol": "string | null",
    "request_id": "string | null"
  },
  "confidence": 0.0,
  "reproducibility": "manual" | "automated" | "simulated",
  "integrity_hash": "sha256:...",
  "analyst_interpretation": "string",
  "verification_status": "unverified" | "confirmed" | "disconfirmed",
  "privacy": {
    "consent_state": {
      "state": "pre_consent" | "consented" | "rejected" | "withdrawn",
      "banner_interaction": "string | null",
      "tc_string": "string | null"
    },
    "data_categories": ["analytics", "advertising", "fingerprinting", "personal_data", "none"],
    "personal_data_fields": ["string"],
    "tracker": {
      "domain": "string",
      "vendor": "string",
      "script_url": "string | null"
    },
    "request": {
      "method": "GET",
      "url": "string",
      "body_sha256": "string",
      "response_status": 200
    }
  }
}
```

### Required evidence fields by finding type

- **Personal-data transmission:** tracker domain/vendor/script, request method/URL, request body or payload hash, consent state, data categories, personal-data fields, timestamp, initiator attribution, response status.
- **Pre-consent:** storage type or request type, cookie/localStorage/sessionStorage key or request URL, value hash/redaction, consent state = pre-consent, timestamp.
- **Initiator attribution:** request ID, CDP initiator, JS file/bundle, symbol/function, confidence.
- **Remediation verification:** before and after evidence, before integrity hash/observation, after integrity hash/observation, verification status.

---

## 8. Report structure for first investigation

1. Executive summary.
2. Target and authorization.
3. Methodology.
4. Findings:
   - Pre-consent tracking/storage.
   - Post-consent personal-data transmission.
   - Initiator attribution.
   - Consent-state matrix / diff.
5. Regulatory mapping — PECR, UK GDPR, ICO guidance.
6. Evidence appendix — hashes, timestamps, captures.
7. Confidence and verification status.
8. Limitations — browser-only scope, server-side excluded.

---

## 9. Next step

Turn this into a POC test plan document and evidence schema draft, then use it as the spec for the first investigation.

The first POC report should contain:

- One authorized UK Shopify storefront.
- Pre-consent finding.
- Post-consent personal-data transmission finding.
- One initiator attribution.
- Remediation verification note.

That gives a credible first product capability and a strong sales / evidence artifact without overbuilding.
