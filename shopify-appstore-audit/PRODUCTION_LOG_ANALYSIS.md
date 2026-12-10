# PRODUCTION LOG ANALYSIS — 2026-11-04

**Source:** preserved nginx access log, `/root/incident-2026-11-04/logs/nginx-json.log`
**SHA-256:** `94fdefa48656422467b6017592f066e4bee8b20e0ad4c734f2774f5a92c6045c`
**Coverage:** 2026-08-14T17:06:14Z → 2026-11-04T09:42:49Z (82 days)
**Volume:** 246,712 request lines · 11,544 distinct `$remote_addr` values
**Access:** read-only over SSH; no container restarted, no config changed, no credential rotated.

---

## 0. Answer first

| Question | Answer | Confidence |
|---|---|---|
| Was the API map disclosed? | **Yes. `GET /api/openapi.json` → 200, ~260 KB, 31 times, ~20 distinct external addresses.** | Confirmed |
| Was Cloudflare bypassed? | **Yes. 8,065 requests hit the origin IP directly.** | Confirmed |
| Was any exposed *sensitive* endpoint used? | **No — zero requests to 12 of 13 across 82 days.** | Confirmed for this window |
| Was a single-targeted hit possible in the blind window 2026-07-11 → 2026-08-14? | **Cannot be observed.** | UNVERIFIED |
| Is the incident still UNDETERMINED? | **Yes.** Exposure confirmed, exploitation not evidenced. | — |

---

## 1. The API specification was served to the internet, repeatedly

`GET /api/openapi.json` returned **HTTP 200 with 257,738 → 266,079 bytes** — the complete 324-path specification — on 31 occasions:

| Date (UTC) | Address | Notes |
|---|---|---|
| 2026-08-20 01:26 | 104.23.175.189 | Amzn-SearchBot UA; same host also requested `/api/aws/credentials`, `/api/..;/actuator/env` |
| 2026-08-23 05:27 | 34.62.203.232 | **Referer `http://5.223.80.17:80/api/openapi.json` — direct to origin** |
| 2026-08-28 14:18 | 172.71.119.109 | `curl/8.7.1`; same host issued 4,196 requests that session |
| 2026-08-30 14:04 | 172.71.126.174 | `curl/8.7.1` |
| 2026-09-01 08:01–08:02 | 35.187.163.113 | Perplexity-User UA; 2,481 requests total |
| 2026-09-02 12:41 | 34.90.228.63 | TelegramBot UA; 2,482 requests |
| 2026-09-04 22:41 | 140.245.124.77 | 179 requests |
| 2026-09-05 00:38 | 34.80.5.60 | 1,935 requests |
| 2026-09-05 04:28 | 140.245.97.14 | 210 requests |
| 2026-09-07 02:11–02:12 | 34.23.228.150 | Discordbot UA; 1,935 requests |
| 2026-09-07 23:37 | 34.81.254.62 | 1,670 requests |
| 2026-09-09 23:37 | 104.22.56.69 | Bytespider UA |
| 2026-09-11 21:44 | 161.118.240.113 | 551 requests |
| 2026-09-12 07:25 | 35.204.202.48 | PerplexityBot UA; 2,031 requests |
| 2026-09-13 14:04 | 172.71.24.11 | ClaudeBot UA |
| 2026-09-14 10:31 | 134.185.92.177 | 500 requests |
| 2026-09-15 21:17 | 5.252.26.87 | 677 requests |
| 2026-09-26 02:08 | 134.185.89.5 | 500 requests |
| 2026-10-28 18:40 | 162.158.172.122 | Referer `https://niadat.com/`; then requested `/api/secrets`, `/api/tokens`, `/api/keys` |
| 2026-10-30 13:41 | 193.47.62.29 | `HEAD` sweep of 12 swagger/api-docs variants — dedicated API discovery tooling |
| 2026-11-01 15:46 | 172.68.147.207 | `OpenCode-User/1.0` crawler |
| 2026-11-03 18:04 | 104.22.171.38 / 172.68.147.206 | `curl/8.13.0` — **the auditor's own probe** |

**This is the single most important fact in the incident.** Every one of the 182 unauthenticated operations — with their real paths, their HTTP methods and their request schemas — was handed to anyone who asked, for free, with no authentication, from August to November.

Several of these are overtly hostile user agents (`Amzn-SearchBot`, `Bytespider`, `TelegramBot`, `Discordbot`, `ClaudeBot`, `Perplexity-User`) spoofed by scanning infrastructure. One request carries `Referer: http://5.223.80.17:80/...`, proving the caller knew the origin IP and was not going through Cloudflare.

### Why it matters more than the earlier Cloudflare data suggested

Cloudflare's 30-day path rollup did not show these because it rounds to multiples of 10 and had no data before 2026-10-06. The origin log covers 82 days and shows the truth. This is exactly the "missing logs ≠ no exploitation" trap, inverted: the third-party data was too coarse, and the first-party data is decisive.

---

## 2. Cloudflare was bypassed — 8,065 requests went straight to the origin

The origin IP `5.223.80.17` appears as an absolute URI / Host in **8,065** logged requests, spanning **2026-08-14 17:07 → 2026-11-04 06:14** — the entire log.

Top direct-origin callers:

| Address | Direct-origin requests |
|---|---|
| 35.204.202.48 | 683 |
| 34.80.5.60 | 651 |
| 34.23.228.150 | 651 |
| 35.187.163.113 | 629 |
| 34.90.228.63 | 629 |
| 34.62.203.232 | 544 |
| 34.81.254.62 | 503 |
| 45.148.10.238 | 346 |
| 34.141.168.205 | 336 |
| 78.170.113.52 | 189 |

Additional direct evidence: `MGLNDD_5.223.80.17_443` (105× — a bare-TLS banner probe), `https://5.223.80.17/api/rsc` (102×), `https://5.223.80.17/_next` (51×). These are not Cloudflare-forwarded requests; they are clients speaking TLS directly to the VPS.

**Consequence: any containment placed only at Cloudflare would have been decorative.** The A-record is proxied, but the IP is discoverable via certificate transparency, historical DNS, or Hetzner ranges, and at least ten external networks already had it.

---

## 3. The running backend exposes 182 unauthenticated operations

Read directly from the live OpenAPI document inside the container (no external traffic generated):

- **324 total paths**
- **182 paths with no `security` requirement**

Confirmed present in the running build and unauthenticated:

| Method | Path | Reached in log? |
|---|---|---|
| GET | `/debug/state` | **0** |
| POST | `/deep-scan/scan` | **1 — GET → 405** |
| POST | `/file-intelligence/analyze` | **0** |
| GET | `/grc-dashboard` | **0** |
| GET/POST | `/lead-intel/stores`, `/lead-intel/stores/{id}`, `/lead-intel/scan`, `/lead-intel/scan/{id}`, `/lead-intel/scan/bulk`, `/lead-intel/discover/google`, `/lead-intel/discover/tranco`, `/lead-intel/pipeline/run` | **0** |
| POST | `/network-scanner/scan` | **0** |
| GET/PUT | `/widget/config/{org_id}` | **0** |
| GET | `/widget/stats/{org_id}`, `/widget/js/{org_id}` | **0** |
| POST | `/widget/consent` | **0** |
| GET | `/audit-status` | **0** |
| POST | `/webhooks/shopify/register-webhooks` | **0** |
| GET | `/connectors/{provider}/health` | **0** |
| GET | `/consent/widget/{org_id}` | 128 — **public by design** |

The `/api/deep-scan/scan` hit is a `GET` producing `405 31` (`{"detail":"Method Not Allowed"}`) from the `OpenCode-User` crawler on 2026-11-01. It proves the route is mounted; it did not invoke it.

**No POST ever reached `/deep-scan`, `/file-intelligence` or `/network-scanner`.**

### The one endpoint with real traffic is not a vulnerability

`GET /api/consent/widget/00000000-0000-0000-0000-000000000001` returned 200 on 114 of 128 requests. Source review (`backend/routers/consent.py:121-124`) shows this endpoint is **public by design** — it returns banner configuration (colours, position, category labels) for storefront embedding. It does not return personal data or organisation records.

The matching `PUT /widget/{org_id}` (`consent.py:145-152`) *does* require a JWT and enforces `token_org == path org_id`. So the write path is correct here.

The separate `PUT /widget/config/{org_id}` in `routers/widget.py` is **not** protected that way and is unauthenticated per the live spec — but it was never called.

---

## 4. Scale of the data actually at risk

Row counts from the live database (counts only; no column values read):

| Table | Rows |
|---|---|
| `lead_signals` | 4,127 |
| `lead_stores` | 4,127 |
| `public_scans` | 176 |
| `activity_logs` | 136 |
| `login_history` | 109 |
| `deep_scan_results` | 71 |
| `webhook_events` | 37 |
| `users` | 15 |
| `consent_records` | 9 |
| `organizations` | **7** |
| `pii_scans` | 4 |
| `site_claims` | 3 |
| `dsr_requests` | **2** |
| `connector_connections` | **1** (created 2026-08-31) |
| `connector_configs` / `connector_logs` | 0 / 0 |

**This bounds the impact materially.** There is no large merchant population. The exposed PII surface is roughly 15 user accounts, 7 organisations, 2 data-subject requests and 9 consent records. The 4,127 `lead_stores`/`lead_signals` are scraped prospect data for the lead-intel module — a regulatory question in its own right, but not merchant customer data.

`connector_connections` holds exactly one row, meaning the connector-exfiltration chain (S-34) had **one** credential to expose, not a population.

---

## 5. What is still not observable

| Gap | Why |
|---|---|
| 2026-07-11 → 2026-08-14 (34 days) | Containers were created 2026-08-14; no log exists before that. The vulnerable code predates the deployment by 34 days. |
| True client IP for Cloudflare-proxied requests | No `real_ip`/`CF-Connecting-IP` directive in nginx, so `$remote_addr` is the Cloudflare edge. Only direct-origin requests are attributable to a real address. |
| Request bodies | Default combined log format; no body logging. Whether `POST /deep-scan/scan` was ever *attempted* and dropped upstream cannot be distinguished from never attempted — but nginx logs the request line before proxying, so a POST would have appeared. It did not. |

---

## 6. Verdict

**Exploitation of the sensitive endpoints is not evidenced, and the negative evidence is now strong.** Across 82 days and 246,712 requests, with the full route map publicly available for most of that period, nobody sent a single request to `/debug/state`, `/lead-intel/*`, `/file-intelligence/analyze`, `/network-scanner/scan`, `/audit-status`, `/grc-dashboard`, `/register-webhooks`, or the unauthenticated `/widget/config/*` writes.

**The exposure itself is confirmed and was severe.** A 260 KB machine-readable inventory of 324 endpoints, 182 of them unauthenticated, was served 31 times to external hosts including active vulnerability scanners, both through Cloudflare and directly to the origin. The scanners took the document and then resumed generic wordlist probing (`/api/.env`, `/api/graphql`, `/api/v1/credentials`) rather than using the paths they had just been given. That is the observed behaviour; it is not a guarantee about every recipient.

**Incident classification: UNDETERMINED — exposure confirmed, unauthorised data access not established.** Notification obligations are unaffected by this finding: the endpoints were reachable, the map was public, and 34 days remain unlogged.

---

## 7. Preservation record

`/root/incident-2026-11-04/` — 123 MB, 15 files, `SHA256SUMS` generated.

```
config/nginx-T.txt                     (246 lines, full effective config)
logs/nginx-json.log                    (61 MB, 82 days — primary evidence)
logs/shopify-project-compliance-backend-1.log     (172 KB, 9 days)
logs/shopify-project-compliance-frontend-1.log    (12 KB, 9 days)
logs/shopify-project-shopify-orchestrator-1.log   (308 KB, 9 days)
logs/shopify-project-db-1.log                     (336 KB)
logs/shopify-project-orchestrator-db-1.log        (316 KB)
meta/containers.txt, images.txt, container-lifecycle.txt,
meta/host.txt, hostkeys.txt, capture-time-utc.txt, nginx-log.sha256
```

Only `nginx-json.log` has meaningful history (82 days). The application containers were recreated 2026-10-26 and their logs cover 9 days. The database container log (336 KB) covers its own start 2026-10-10.

**Do not start the nginx container's replacement, do not run `docker compose down`, and do not `docker system prune` — the 61 MB file is the only copy of the 82-day record.**

---

## 8. Corrections to earlier findings

| Earlier statement | Corrected |
|---|---|
| "No evidence of bulk use of exposed endpoints; targeted 1–9 request access invisible" (Cloudflare) | **Wrong by omission.** Origin logs show the spec was served 200 thirty-one times. Cloudflare's rounding hid it. |
| "Origin IP not published in DNS — direct access not tested" | **Tested and confirmed: 8,065 direct-origin requests, ten or more external networks knew the IP.** |
| "Cloudflare containment would help" | **Insufficient on its own.** nginx is the only effective control point. |
| "`/api/consent/widget/...` null-UUID probes look like org enumeration" (Cloudflare) | **Benign.** Endpoint is public by design and returns banner config only. |
