# INCIDENT DETERMINATION — 2026-11-04

**Incident:** unauthenticated endpoint exposure on the production NiaDat deployment (`niadat.com`, `5.223.80.17`)
**Classification:** **UNDETERMINED**
**Exposure:** **CONFIRMED**
**Unauthorised access to merchant or customer data:** **NOT ESTABLISHED — and not excludable**
**Author:** prepared from the preserved evidence base, not from live re-query
**Status:** decision record. Supersedes no prior notification position; restates it with reasons.

> This memo does not reopen the credential-rotation decision. That decision and its accepted risk are recorded separately in `RISK_ACCEPTANCE_2026-11-04.md`.

---

## 1. The one sentence

The system was **reachable without authentication for 116 days**, and the API map describing how to reach it was served **31 times**; but no log line shows any request that actually read merchant data, and there is a **34-day window with no log at all**. On that evidence, "no data was accessed" would be an assumption, and "data was accessed" would be an accusation. Neither is supportable.

## 2. What is confirmed

| Fact | Basis |
|---|---|
| The running backend exposed **177 unauthenticated routes** out of 324 | `/api/openapi.json` as served, plus route-by-route `security` inspection |
| That API map was served **31 times** to ~20 distinct external hosts, 2026-08-20 → 2026-11-03, including scanner user-agents | origin nginx log, preserved |
| **8,065 direct-to-origin requests** bypassed Cloudflare and hit the VPS directly | Referer / absolute-URI `http://5.223.80.17` in the origin log |
| The origin log covers **2026-08-14 → 2026-11-04**, 246,712 requests, 11,544 distinct IPs | `logs/nginx-json.log`, sha256 `94fdefa4…6045c` |
| **No request** appears against 12 of 13 sensitive routes over that 82-day window | full-text scan of the preserved log |
| `/api/deep-scan/scan` received **1** request, a GET that returned 405 | same |
| Vulnerable code **predates** the first available log | deployment history vs log start |
| Credentials on the host were readable to anyone who reached certain routes; 7 dormant Cloudflare API tokens existed | host and Cloudflare audit review; tokens since deleted |

## 3. What is not established

- That any external party **used** a disclosed route to read, modify or exfiltrate merchant or customer records.
- That any specific merchant's data was accessed.
- The **volume** or **content** of traffic in the blind window.
- Whether the 8,065 direct-to-origin requests came from Cloudflare (misconfigured proxy) or from external hosts resolving the origin IP.

The audit's own evidence points away from exploitation: recipients of the API map resumed **generic wordlists** rather than using the routes it described. That is a genuine mitigating signal. It is **not** proof — a scanner that read the map and said nothing would look identical.

## 4. Why the classification is UNDETERMINED

Three gaps, each independently sufficient to block a "no access" conclusion:

1. **2026-07-11 → 2026-08-14 (34 days) has no log.** The vulnerable code was already deployed. This window is not "quiet"; it is **unobserved**. Absence of log entries here is not evidence of absence of access.
2. **Cloudflare cannot answer path-level questions before 2026-10-06**, and rounds request counts below 10. Path detail exists for roughly 30 days of a 116-day exposure.
3. **nginx has no `real_ip` directive**, so `$remote_addr` is the Cloudflare edge for proxied traffic. Only direct-to-origin requests are attributable to a real client address.

Any one of these makes a negative finding unsafe. Together they make it unsupportable.

## 5. Notification position

**Unchanged, and deliberately so.** No notification decision — to merchants, to a regulator, or to neither — can be justified on this evidence base yet, in either direction:

- Notifying on "exposure" alone would report an incident without a demonstrated data event.
- Declining to notify on "no hits in the log" would rest on a 34-day blind window.

The correct posture is **containment plus evidence preservation plus this record**, with the determination revisited if any of the triggers below fires.

## 6. Triggers that would change the classification

| Trigger | Effect |
|---|---|
| Any origin-log line showing a 2xx on a data-bearing route to a non-Cloudflare IP | moves toward **ACCESSED** |
| Merchant or customer reports unexplained knowledge of their data | moves toward **ACCESSED** |
| Shopify, Cloudflare or the hosting provider produces path detail for 2026-07-11 → 2026-10-06 | may resolve the blind window either way |
| Any recovered request body from a sensitive route | moves toward **ACCESSED** |
| A regulator or merchant requests a position | forces a stated determination on current evidence |
| **Elapsed time**: 2026-12-04 (30 days from containment) | review regardless of new evidence |

## 7. What this memo is not

- It is not a legal opinion. It is the technical basis a legal or DPO decision would rest on.
- It does not certify the system is now safe. As of writing, **production still runs the vulnerable backend**; the nginx rules are the only control, and they cover 27 paths, not 177.
- It does not close any finding. It records what the evidence supports today.

## 8. Related records

- `PRODUCTION_LOG_ANALYSIS.md` — the decisive log evidence and its coverage limits
- `CLOUDFLARE_EVIDENCE_FINDINGS.md` — retention, rounding, audit-log negatives
- `EVIDENCE_PRESERVATION.md` — `/root/incident-2026-11-04/`, hashes, chain of custody
- `CONTAINMENT_V2_NGINX.md` — what is blocked, verification matrix, amendments
- `INCIDENT_IMPACT_ASSESSMENT.md` — per-table data exposure analysis
- `RISK_ACCEPTANCE_2026-11-04.md` — accepted, unrotated credentials
