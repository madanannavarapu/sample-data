# INCIDENT IMPACT ASSESSMENT — NiaDat

**Classification: C-2 — exposure confirmed, exploitation undetermined.**
Evidence does not support a claim of "no access". It also does not support a claim of "accessed". See §6.

Written 2026-11-03. Findings here are bounded by what could be observed without host access.

---

## 1. Confirmed / inferred / unverified

### 1.1 Confirmed facts

| # | Fact | Evidence |
|---|---|---|
| F1 | Nine credential- and PII-bearing endpoints are publicly reachable, unauthenticated | `/api/openapi.json` (200, 266 KB) lists them; plain `curl` from a residential IP reaches the API with no challenge |
| F2 | `/auth/token` is mounted and returns live tokens for any installed shop | Unknown shop → the handler's own `404 {"error":"Shop not found"}` (26 B), distinct from Express's route 404. A known shop takes the success branch |
| F3 | `/api/debug/state` is mounted and needs no credential | Present in the deployed spec, no `security` block, no auth dependency in source (`routers/debug.py:7-…`) |
| F4 | `/api/webhooks/shopify/register-webhooks` accepts `shop`, `access_token`, `refresh_token` as query parameters with no auth | Deployed spec + `routers/webhooks.py:360-391` |
| F5 | 182 of 354 deployed operations declare no authentication | Parsed from the spec: 172 with `security`, 182 without |
| F6 | Public Swagger/ReDoc enumerate every operation | `/api/docs` → 200, `/api/redoc` → 200 |
| F7 | The deployed Python build's route surface equals the audited source (delta 1 of 355) | Source 361 endpoints − 6 in unmounted routers = 355; deployed spec 354 |
| F8 | The nginx container has no log volume and no logging driver; the repo compose is not production compose | `docker-compose.yml:91-105`, `:98`; S-25, S-26 |
| F9 | No client IP is recorded at origin (no `real_ip` config) | `shopify-orchestrator/nginx.conf` |
| F10 | None of the three trees is under version control | F-05 / S-13 |
| F11 | The vulnerable code has existed since at least 2026-07-11 | File mtimes |

### 1.2 Inferred (evidence-based, not proven)

| # | Inference | Basis | What would falsify it |
|---|---|---|---|
| I1 | The exposures have been live for roughly 3.5 months | Earliest code mtime 2026-07-11; the deployed build contains the code; no evidence of a pre-July deployment | A deploy log showing the current build was first deployed in, say, October |
| I2 | Exploitation was trivially available, to a scripted client, with no reconnaissance needed | F1, F6; no WAF challenge observed | Evidence that Cloudflare was challenging `/api/*` during the window |
| I3 | If exploited, the highest-value target was `/auth/token`, because it needs only a public shop domain | Any `.myshopify.com` domain is discoverable; the endpoint returns tokens rather than requiring them | Evidence that the shop table is empty (it is not — the app has installed merchants) |
| I4 | `connector_connections` rows written outside an install are candidate credential injections | C-3 accepts arbitrary token values unauthenticated | A clean timestamp audit showing every row matches an install |
| I5 | The lead-intelligence data (prospect emails, domains) is NiaDat's own unlawful-by-design dataset, not merchant data | `lead_intel` scrapes Shopify stores and persists leads; it is not scoped to a merchant | A merchant-scoping column this audit missed |

### 1.3 Unverified — and not safely assumable

| # | Unknown | Why it cannot be resolved now |
|---|---|---|
| U1 | Whether any of it was exploited | No durable access logs (F8); the DB records reads not at all |
| U2 | Which merchants, if any, had tokens taken | Requires `/auth/token` access logs, which were never retained |
| U3 | Whether tokens were injected into `connector_connections` | Requires a timestamp baseline that does not exist |
| U4 | Exact start of deployment | No VCS, no image digest record |
| U5 | Whether Cloudflare retains any request data for the window | Plan and retention unknown; possibly already lapsed |
| U6 | Whether the origin IP is directly reachable, bypassing Cloudflare | Needs the origin IP and an external test |
| U7 | Whether the host itself is compromised | No host access; §6 of the rotation plan lists the checks |
| U8 | How many shops are installed at all | Requires DB access |

---

## 2. Exposure window

| Bound | Value | Status |
|---|---|---|
| Earliest possible | 2026-07-11 (first vulnerable file mtime) | Inferred upper-bound-on-certainty; actual deployment date unknown |
| Latest confirmed | 2026-11-03 18:10 UTC (spec retrieved, endpoints listed) | Confirmed |
| Still open at time of writing | **Yes**, unless P0-1 has since been applied | Confirmed |
| Duration | ≥ the current deploy's lifetime; plausibly **~115 days** | Inferred |

The window cannot be closed precisely because the one artefact that would date the build — an image digest with a creation timestamp — was never recorded (U4). Any statement of the form "the exposure existed for N days" is an estimate, and must be labelled as such in any external notification.

---

## 3. Data categories in scope

Grouped by which exposure reaches them. "Identifiability" is relative to an attacker holding only public information (a shop domain).

| # | Category | Reached via | Identifiability | Sensitivity |
|---|---|---|---|---|
| D1 | Shopify **access tokens** (all installed shops) | C-1 | High — shop domain is public | Critical: grants Admin API |
| D2 | Shopify **refresh tokens** | C-1 | High | Critical: re-mints D1 indefinitely |
| D3 | **Consent records** — data-subject identifiers, consent state, timestamps | C-2 | Medium | High: reveals who consented to what |
| D4 | **DSR** records — requester identity, request type, free-text details | C-2 | Medium | High: often contains the most sensitive free text in the system |
| D5 | **Prospect/lead data** — merchant domains, contact emails, scan results | C-1's lead endpoints (unauthenticated `lead-intel`) | High | High, and not merchant-scoped at all |
| D6 | **Connector configurations** — Slack/GitHub/Jira credentials and endpoints | C-13 (unauth read + write) | Medium | Critical for the connected tenant |
| D7 | **Audit/evidence** rows for an org, selected by `org_id` from the query string | `/api/audit-status` (S-35) | Medium — org UUID is not public, but the widget exposes org IDs | Medium-High |
| D8 | **Widget configuration** per org (banner text, consent text, domain) | `PUT /widget/config/{org_id}` (S-28) | High — org ID is in the embed snippet | Medium (integrity) |
| D9 | **Uploaded compliance documents** | C-4-adjacent: `file-intelligence` is stateless per the code read | Low (not persisted) | Low, but the 50 MB unauthenticated upload is a DoS vector |
| D10 | **Customer PII in webhook payloads** logged by the app | App logs (`routers/webhooks.py:451-458`, `:604-617`) | — | Medium: logs are themselves an exposure, and are the evidence |

**D10 is worth calling out separately:** the app logs identifiers from Shopify webhook payloads, and the redaction at `:604-617` is incomplete. Those logs are the evidence being preserved in Part A, and they must be treated as personal data in their own right — access-restricted, not copied to shared storage, not pasted into tickets.

---

## 4. Potentially affected parties

| Party | Relationship | Affected how |
|---|---|---|
| Merchants with the app installed | Data fiduciary (for their shoppers' data) | D1/D2 — their store's Admin API access; their app's behaviour can be driven by a third party |
| Shoppers of those merchants | Data principals | D3/D4 — consent and DSR records, if read via C-2 |
| Merchants scanned by `lead-intel` | Neither customer nor data principal — they are **data subjects of NiaDat's own processing** | D5 — their domain and contact data was collected without a lawful basis and then left readable unauthenticated |
| Third-party tenants (Slack/GitHub/Jira) connected via connectors | Their own controllers | D6 |
| NiaDat itself | Data fiduciary for D5, processor for D1-D4 | Regulatory exposure on both sides |

The `lead-intel` dataset is a distinct problem from the rest: it is not a breach of a merchant's data, it is a dataset NiaDat assembled by scanning third-party stores. If it was readable, the lawful-basis question exists whether or not anyone read it.

---

## 5. Notification analysis (India: DPDP Act 2023; CERT-In directions)

### 5.1 Roles

- For **merchant and shopper data** (D1-D4, D7-D8), NiaDat is a **Data Processor**. The merchant is the **Data Fiduciary**.
- For **lead-intel prospect data** (D5), NiaDat is the **Data Fiduciary** itself. It is also the party that created the exposure.
- For **connector credentials** (D6), NiaDat holds credentials for a third party's tenant; the notification duty runs to that third party under contract.

### 5.2 Order of notification — processor first, then fiduciary

This ordering is not cosmetic: a processor that notifies the Board directly has skipped the fiduciary, and a fiduciary that learns from a regulator has grounds to terminate.

1. **NiaDat → each affected merchant (fiduciary)**, without undue delay, once the affected set is knowable. Must state: what was exposed, when it was exposed, whether exploitation is known (it is not), what the merchant must do (reauthorize), and what NiaDat has done.
2. **Merchant → Data Protection Board + each affected data principal**, if the fiduciary concludes a breach occurred. NiaDat cannot make this call for the merchant.
3. **NiaDat → Data Protection Board**, in its own right for D5 (it is the fiduciary there).
4. **NiaDat → CERT-In**, per the 6-hour reporting direction for specified cyber incidents, if the incident meets that threshold. Whether an unauthenticated-endpoint exposure meets it is a legal determination, not an engineering one.
5. **NiaDat → the third parties behind D6**, per contract.

### 5.3 The blocking question

Steps 1-2 require knowing **which merchants** were affected (U2). That is currently unknowable because the logs do not exist. The honest position:

> The affected set is "every installed merchant, from an unknown start date until containment". Notifying all of them is the only defensible scope, because narrowing it requires evidence that does not exist.

That is a worse notification, but it is a truthful one. A narrower notification would rest on the assumption that nothing was read, which §1.3 explicitly refuses.

### 5.4 Timing

DPDP does not fix a numeric deadline for the fiduciary (it requires intimation "in such manner and within such time" as prescribed). CERT-In's direction does (6 hours for specified incidents). The practical constraint is that notification quality falls as delay grows, and that merchants need time to reauthorize before their stores are affected. Recommend: merchant notification within the same working week as containment, not before containment is verified (notifying before the hole is closed invites the recipient to check for themselves, and the hole is still open).

---

## 6. Can this incident be classified?

### 6.1 Decision tree

```
Q1. Do durable access logs exist covering the exposure window?
    ├─ No  → UNDETERMINED. Stop. (current state — F8, U1)
    └─ Yes → Q2

Q2. Do they show requests to /auth/token, /debug/state,
    /register-webhooks, /deep-scan/scan, /lead-intel/*, /webhook/configs
    from outside the known operator IPs?
    ├─ No  → NO EVIDENCE OF EXPLOITATION (not "no exploitation").
    │        Still rotate. Absence of logs ≠ absence of access.
    └─ Yes → Q3

Q3. Do any such requests come from an IP that is not the auditor,
    not the operator, not a Shopify/Stripe webhook range?
    ├─ No  → BENIGN / SELF-TEST. Document, close as exposure-only.
    └─ Yes → Q4

Q4. Did a request return 2xx with a body containing tokens or PII?
    ├─ Unknown (logs lack bodies) → CONFIRMED UNAUTHORISED ACCESS,
    │        scope inferred from endpoint semantics + row counts
    └─ Yes → CONFIRMED UNAUTHORISED ACCESS, scope from logs
```

### 6.2 Current position: Q1 = No → **UNDETERMINED**

The correct label is **"confirmed exposure, undetermined exploitation"**. Three labels are wrong and must not appear in any report:

| Wrong label | Why it is wrong |
|---|---|
| "No evidence of unauthorised access" | True but misleading — there is no evidence *either way*, because there are no logs. Reads as exoneration. |
| "No customer data was accessed" | Unsupportable. Requires logs that do not exist. |
| "The incident is contained" | Containment (P0-1) blocks the path; it does not undo access that already happened, and C-5/C-6 are not contained even now. |

### 6.3 What would move it off UNDETERMINED

| Evidence | Where | Would establish |
|---|---|---|
| Docker `json-file` logs for `nginx` on the host | `/var/lib/docker/containers/<id>/` | Existence and timing of requests (not bodies) |
| nginx `access_log` if one exists despite the repo config | `nginx -T` | Same, with better fidelity |
| Cloudflare request logs for the window | Dashboard / Logpush | Client IPs; whether the requests came from one actor or many |
| `connector_connections` timestamps vs Partner Dashboard install dates | Both DBs | Whether C-3 was used (write-side evidence, no logs needed) |
| `Shop.updatedAt` vs install dates | `orchestrator-db` | Same for token table |
| Postgres `pg_stat_user_tables.seq_scan` / `idx_scan` for `consents`, `dsr_requests` | `db` | Whether read volume is abnormal (weak, aggregate-only) |
| Shopify Partner Dashboard API call logs | Dashboard | Whether tokens were *used* against a store — **the strongest available signal**, independent of nginx logs |

The last row is the most useful and the least obvious: even with no origin logs, Shopify records Admin API calls made with the app's tokens. Anomalous call volume or unfamiliar source IPs on the Partner Dashboard would classify the incident without any host access at all.

---

## 7. Impact statement, in the form a regulator would accept

> Between an unknown date no earlier than 2026-07-11 and containment on [date], the NiaDat Shopify application exposed, without authentication, endpoints that (a) returned live Shopify access and refresh tokens for any installed merchant whose domain was known, (b) returned consent and data-subject-request records, (c) accepted attacker-supplied credentials into the integration store, and (d) permitted server-side requests to arbitrary hosts. Access logs sufficient to determine whether these endpoints were used were not retained. The number of affected merchants cannot be narrowed below "all installed merchants" on the available evidence. Credential rotation has been performed / is scheduled for [scope]. Notification to Data Fiduciaries is [status].

Every bracketed item is filled only when true.

---

## 8. Residual risk if nothing is done

| Risk | Likelihood | Impact |
|---|---|---|
| Passive scanning finds `/api/docs` and enumerates the surface | High — public docs, no auth, no WAF challenge | Enables everything below |
| Token harvesting via `/auth/token` | Medium — needs a known shop domain, which is public | Full Admin API access to that store |
| Credential injection via `register-webhooks` | Medium | Attacker controls the merchant's integration; merchant's data flows to the attacker |
| Cross-tenant token fallback (C-5) triggered accidentally by a legitimate caller | Low-Medium | One merchant's token used for another's request — a data-protection incident with no attacker at all |
| Shopify detects the exposure during review | High while the submission is live | Permanent ban risk, independent of the pause |
| DPDP action | Certain once notified or discovered | Fiduciary-level penalties; the missing logs make the "we took reasonable steps" defence unavailable |
