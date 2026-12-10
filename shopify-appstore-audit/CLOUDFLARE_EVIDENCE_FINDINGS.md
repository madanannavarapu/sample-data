# CLOUDFLARE EVIDENCE FINDINGS

**Collected:** 2026-11-04, ~09:00 UTC, via Cloudflare API v4 (read-only calls only).
**Authorised by:** account owner, 2026-11-04.
**Credential used:** account-level Global API Key (since rotated — see §7).
**Calls made:** zone list, zone settings (read), DNS records (read), rulesets (read), audit logs (read), GraphQL analytics (read). No write, no zone setting change, no DNS change, no ruleset change.

---

## 1. Retention — what Cloudflare can and cannot answer

The zone is on **Free Website**. Retention is far less than assumed, and it differs by dataset:

| Dataset | Coverage | Fidelity | Usable for incident scope? |
|---|---|---|---|
| **Daily request totals** | **2026-07-26 → 2026-11-04 (102 days)** | Exact | **Yes** — full window |
| Path breakdown, recent | ~last 24-48 h | Exact (sample sum 1,482 vs day total 1,448 ≈ 1:1) | Yes, but only for yesterday |
| Path breakdown, older | up to **30 days** (2026-10-06 →) | Rounded to multiples of 10; **anything under ~10 requests in the period disappears** | Partially — top 918 paths ≈ 95 % of traffic |
| Path breakdown before 2026-10-06 | **none** | Hard query limit (4w2d) | **No** |
| Hourly totals | at least 48 h | Present | Yes, short window only |
| Account audit log | **full — 151 entries, 2026-07-25 → now** | Complete | **Yes** |

**Consequence:** Cloudflare cannot answer "was `/auth/token` used?" for the first ~72 days of the exposure window at all, and cannot answer it reliably for the last 30 unless the traffic exceeded ~10 requests.

A single targeted harvest is invisible in this data. That is a limitation of the plan tier, not of the query.

**Calibration evidence:** the auditor's own request to `/api/openapi.json` on 2026-11-03 (~18:05 UTC) is visible in the recent tier with count 2. The data path is proven functional; the gaps above are retention, not breakage.

---

## 2. Account-level compromise — negative result (strong)

Audit log is complete for the zone's entire life (151 entries, oldest = zone creation).

**Zero occurrences of:**
- API token creation or deletion
- Member / user addition
- Firewall or ruleset modification by any actor
- Zone settings change by any actor other than `system`

Human actors in the entire log: **one** — `madan.annavarapu@gmail.com`, from an Indian ISP IPv6, creating a DNS record on 2026-10-14 07:30 UTC. Everything else is `system`.

The only repeated pattern is seven `zone.settings` updates on 2026-10-11 at exact six-minute intervals (15:19 → 15:55), actor `system`. That periodicity is automated, not human, and does not indicate intrusion.

**Conclusion: no evidence the Cloudflare account itself was accessed or modified by a third party.**

---

## 3. Edge protection state — confirmed absent

Rulesets present (4, all Cloudflare defaults):
- `http_request_sanitize` — Cloudflare Normalization Ruleset
- `http_response_firewall_custom` — Managed Response Firewall Default
- `http_request_firewall_managed` — Managed Free Ruleset
- `ddos_l7` — DDoS L7 ruleset

**No custom firewall rules. No custom WAF rules. No rate-limiting rule.**

Zone settings: `security_level: medium`, `browser_check: on`, `ssl: strict`, `min_tls_version: 1.2`, `automatic_https_rewrites: on`, `challenge_ttl: 1800`. No bot-management setting present on this plan.

This settles a previously inferred point: **Cloudflare was never blocking scripted access to `/api/*`**, because nothing was configured to. The observed `curl` behaviour was the expected behaviour, not a policy failure.

---

## 4. Origin exposure

| Record | Type | Proxied |
|---|---|---|
| `niadat.com` | A | **yes** |
| `www.niadat.com` | CNAME | **yes** |
| MX / TXT (`resend`, `zoho`, `_dmarc`) | — | not proxied (normal — mail cannot be proxied) |

The origin IP is **not published in DNS**. Direct-to-origin access would require the IP from another source (historical DNS, certificate transparency, or provider ranges). Not tested — testing it requires the origin IP, which is not available without host access.

---

## 5. Traffic shape and the exposure window

**Zone created 2026-07-25T10:40:37Z.** This is a genuine narrowing: Cloudflare-observable traffic begins 2026-07-25, which is **14 days after** the earliest vulnerable source mtime (2026-07-11). Whatever happened before 2026-07-25 left no Cloudflare trace at all, because the zone did not exist.

| Metric | Value |
|---|---|
| Total requests, full window | **100,446** over 102 days |
| Mean | ~985/day |
| Highest day | 2026-10-14 — 6,224 (coincides with the one human audit-log action: a DNS record creation) |
| Next highest | 2026-07-29 (3,638), 2026-08-28 (3,535), 2026-08-15 (3,409) |
| 2026-11-01 | 2,842 requests, 36 threats — the only threat-count outlier |

**Scanner noise:** ~8,400 of 28,210 counted requests in the sampled 30-day window (~30 %) is automated vulnerability scanning.

Observed probe paths include:
`/.env.staging`, `/application/.env`, `/media/.env`, `/klaviyo.env`, `/dump.sql`, `/wp-json/`, `//blog/wp-includes/wlwmanifest.xml`, `/..%5c..%5c..%5c…var/log/apache2/access.log`, `/%252froot%252f.env`, `/amplifyconfiguration.json`, `/firebase-debug.log`, `/debug.php`, `/stripe/webhook_secret.env`

Under `/api/` specifically: `/api/env`, `/api/.env`, `/api/v2/.env`, `/api/dev/.env`, `/api/shared/.env`, `/api/.env/public/.env`, `/api/.env.production`, `/api/resetpassword` (~1,500 estimated over 30 days).

**Significance:** the host is under continuous automated probing that explicitly targets `.env`, backups and API enumeration. The exposed endpoints were reachable by generic scanners, not only by a targeted actor. This raises the prior that someone found `/api/openapi.json`, which would then have enumerated all 354 operations for them.

One path worth a second look: `GET /api/consent/widget/00000000-0000-0000-0000-000000000001` — ~800 estimated requests over 30 days. That is a null-UUID probe of the widget endpoint, consistent with automated enumeration of org IDs rather than legitimate storefront traffic.

---

## 6. What the data shows about the sensitive endpoints

None of the following appears anywhere in the top 918 paths (≈95 % of traffic) for the sampled 2026-10-06 → 2026-11-04 window:

`/auth/token`, `/api/debug/state`, `/api/webhooks/shopify/register-webhooks`, `/api/deep-scan/scan`, `/api/openapi.json`, `/api/docs`, `/api/redoc`, `/api/audit-status`, `/api/network-scanner/scan`, `/api/file-intelligence/analyze`, `/api/grc-dashboard`, `/api/lead-intel/stores`, `/api/webhook/configs`

**What this supports:** no evidence of **bulk or automated** use of any exposed endpoint in the sampled period. A scraper making tens or hundreds of requests would have crossed the ~10-request floor and appeared.

**What this does not support:** absence of access. A targeted actor making 1-9 requests per endpoint is below the rounding floor and is invisible. `/auth/token` requires exactly one request per shop.

**Verdict for the sampled period: no evidence of mass exploitation; targeted low-volume access cannot be excluded.**

For 2026-07-25 → 2026-10-05 there is no path data, so the question is **not observable** for that 72-day span.

---

## 7. Housekeeping required

1. **Rotate the Global API Key.** The key used for this collection was transmitted in chat and must be treated as compromised. Rotation is in progress / complete per the owner; confirm the old key returns 401.
2. Create a **scoped read-only token** if further Cloudflare reads are needed (Zone Analytics:Read + Account Audit Logs:Read only). Never re-use the Global Key.
3. **Enable Logpush or a paid plan** if per-path retention beyond 30 days is needed. On Free, this question can never be answered for future incidents either.

---

## 8. Access record (for exclusion from the attacker set)

| Fact | Value |
|---|---|
| Collection window | 2026-11-04, ~09:00 UTC |
| Source | account owner's authorisation, API calls from the audit operator's egress |
| Requests made against the site itself | **none** — all calls were to `api.cloudflare.com`, not to `niadat.com` |
| Effect on site analytics | none; API reads are not HTTP requests to the zone |

The only requests this audit has made *to* the zone remain the 14 unauthenticated GETs of 2026-11-03 listed in `EVIDENCE_PRESERVATION.md` §6, of which two (`/api/openapi.json` count 2) are visible in the recent tier.

---

## 9. Effect on the incident determination

| Before | After |
|---|---|
| Cloudflare retention unknown | **Known: daily totals complete, path detail partial, 72-day gap** |
| Account compromise unknown | **No evidence of account compromise (complete audit log)** |
| Edge protection unknown | **Confirmed: no custom rules, scripted access unhindered** |
| Origin exposure unknown | **Confirmed: A record proxied, IP not published** |
| Exploitation | **Still UNDETERMINED** — narrowed to "no bulk use; low-volume use unobservable" |

The classification moves from *undetermined for lack of data* to *undetermined for lack of granularity*. That is a real improvement: one can now state, defensibly, that nobody scraped these endpoints at scale during the sampled period, and that the remaining uncertainty is a small number of targeted requests.
