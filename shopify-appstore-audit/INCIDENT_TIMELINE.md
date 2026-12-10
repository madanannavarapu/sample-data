# INCIDENT TIMELINE — NiaDat production security exposures

**Investigation date:** 2026-11-03, 17:30-18:15 UTC
**Investigator:** independent audit agent, read-only, no production credentials, no host access
**Status:** initial timeline. Contains confirmed facts, inferred dates and unverified gaps, labelled explicitly.

---

## 1. What this timeline can and cannot establish

| Question | Answer | Basis |
|---|---|---|
| Do the exposures exist in production right now? | **YES — confirmed** | `/api/openapi.json` (200, 324 paths) lists `/debug/state`, `/deep-scan/scan`, `/webhooks/shopify/register-webhooks`, `/file-intelligence/analyze`, `/network-scanner/scan`, `/lead-intel/*`, `/webhook/configs`; `/auth/token` returns the handler's own `404 {"error":"Shop not found"}` branch for an unknown shop, proving the route is mounted |
| When did the vulnerable code first exist? | **Bounded from local file mtimes** — 2026-07-11 at the earliest | Source timestamps below |
| When was any of it first deployed? | **UNVERIFIED** | No deploy log, no image digest, no git history, no host access |
| Has any exposure actually been exploited? | **UNVERIFIED** | No access logs are durably retained (S-25) |
| When did the app enter Shopify review / get paused? | Paused before 2026-11-03; resubmission window 2026-11-06 | Provided in the assignment; no artefact on disk confirms exact dates |

**The single most important line in this document:** the code has contained these exposures since at least **2026-07-11**, and the currently deployed build demonstrably contains all of them. The gap between those two facts — how many days of live exposure — is the one number nobody can currently produce, because the logs that would show it are not retained.

---

## 2. Source-introduction dates (local snapshot, mtimes)

These are upper bounds on when a defect could first have been reachable in *any* build, not proof that it was deployed then.

| Date (local mtime) | File | Relevant exposure |
|---|---|---|
| 2026-07-11 14:21 | `compliance-engine/backend/routers/file_intelligence.py` | Unauthenticated 50 MB upload, no decompression limits (S-33) |
| 2026-07-11 16:11 | `compliance-engine/backend/routers/lightweight_connectors.py` | Unauthenticated use of server-side connector credentials (S-30) |
| 2026-07-11 16:27 | `compliance-engine/backend/routers/network_scanner.py` | Unauthenticated arbitrary-host probe (S-31) |
| 2026-07-11 18:54 | `shopify-orchestrator/server/middleware/validate-session.ts` | `?shop=` authorisation (F-07 / S-02) |
| 2026-07-21 22:35 | `compliance-engine/backend/routers/debug.py` | Unauthenticated PII endpoint (F-09 / S-05) |
| 2026-07-28 13:59 | `compliance-engine/backend/routers/lead_intelligence.py` | Unauthenticated prospect database + outbound scanning (S-32) |
| 2026-08-08 17:19 | `compliance-engine/backend/routers/deep_scan.py` | Unauthenticated SSRF (F-10 / S-06) |
| 2026-08-12 23:19 | `compliance-engine/backend/routers/widget.py` | Unauthenticated cross-tenant widget write (S-28) |
| 2026-10-10 17:58 | `compliance-engine/backend/routers/webhooks.py` | Unauthenticated credential-injection endpoint (F-08 / S-03) |
| 2026-10-13 09:01 | `compliance-engine/backend/main.py` | Router mounts — decides which of the above are reachable (S-27, S-38, S-39) |
| 2026-10-18 20:47 | `shopify-orchestrator/server/routes/auth.ts` | `/auth/token` disclosure (F-06 / S-01); email-registration backdoor (F-03) |

The mtimes cluster in two waves: an early July-August build and an October hardening pass. The October pass did not remove any of the earlier exposures.

---

## 3. Investigation timeline

| Time (UTC) | Event |
|---|---|
| before 2026-07-11 | Compliance backend reaches a feature set that includes unauthenticated file upload, connector fetching, network scanning, lead generation and debug state. |
| 2026-07-21 | `/debug/state` exists in source. |
| 2026-08-08 | `/deep-scan/scan` exists in source. |
| 2026-08-12 | `PUT /widget/config/{org_id}` exists in source without an auth dependency. |
| 2026-10-10 | `POST /webhooks/shopify/register-webhooks` accepts `shop` + `access_token` + `refresh_token` as query parameters, unauthenticated. |
| 2026-10-18 | `/auth/token` handler in the orchestrator returns `accessToken` and `refreshToken` in a JSON body. |
| 2026-10-19 | `.omo/plans/shopify-credential-exposure-fix.md` documents two of these exposures (token-in-URL, hardcoded secret) with an ordered fix plan. **No code change follows.** |
| 2026-10-30 (approx., unverified) | Internal pre-submission review covers OAuth, connectivity, token refresh, webhooks, installation, infrastructure health. No artefact retained. |
| 2026-11-0x | Shopify pauses the submission under 2.2.1 ("multiple failures to resolve a core requirement issue"). Exact date UNVERIFIED. |
| 2026-11-03 ~17:40 | Forensic audit of the repositories completes (51 findings). |
| 2026-11-03 18:00-18:11 | **This investigation's production probes** (10 unauthenticated GETs, listed in `EVIDENCE_PRESERVATION.md` §6). All returned status codes only; no response body containing personal data was read or stored. |
| 2026-11-03 18:10 | `/api/openapi.json` retrieved (266 KB) — proves 354 deployed operations, 182 of them without a declared security scheme. |
| 2026-11-03 18:15 | Containment plan and rotation plan drafted; **nothing executed**. |

---

## 4. Exposure window

| Bound | Value | Confidence |
|---|---|---|
| Earliest possible code presence | 2026-07-11 | High (file mtime) |
| Earliest possible *deployment* | Unknown — no earlier than the code existed | — |
| Latest confirmed presence | 2026-11-03 18:10 UTC | **Confirmed** (openapi + live handler behaviour) |
| Earliest possible *exploitation* | Same as earliest deployment of a build containing the code | — |
| Latest possible exploitation | Ongoing until containment | **Confirmed ongoing exposure** |
| Duration of exposure | **Unbounded below. At least "the current deployed build"; plausibly 3.5+ months.** | Inferred |

No artefact establishes a deploy date. `compliance-engine/AGENTS.md` documents deploys via `git pull` on the VPS, but neither tree is under version control locally (F-05), so the deployed revision has no recoverable identity.

---

## 5. Why the timeline is this thin

1. **No version control** (F-05) — no commit dates, no tag, no diff history for any of the three trees.
2. **No durable logs** (S-25) — nginx writes to container stdout with no volume and no log driver configuration; container recreation discards it. There is no real-client-IP capture behind Cloudflare.
3. **No deploy record** — no image digests, no release notes, no CI artefacts.
4. **No retained audit** (F-32) — the pre-submission review left no artefact, so its date and scope are reconstructed from the assignment text.

Consequence: the incident cannot be dated from evidence. It can only be dated from assumption. That is a finding in its own right, and it is the reason `INCIDENT_IMPACT_ASSESSMENT.md` cannot classify the incident.

---

## 6. What would extend this timeline

| Missing artefact | Where it would be | What it would establish |
|---|---|---|
| Docker image digests + creation timestamps | `docker image inspect`, `docker ps --format` on the VPS | First deploy of each vulnerable revision |
| nginx access logs (if any survive) | container stdout, Docker json-file on host `/var/lib/docker/containers/<id>/` | Actual access to exposed endpoints |
| Cloudflare request/security logs | Cloudflare dashboard or Logpush | Client IPs, user agents, request counts for the exposure period |
| Deploy shell history | VPS `~/.bash_history`, `journalctl` | Deploy dates |
| Shopify Partner Dashboard | App submission history | Submission dates, review cycles |
| PostgreSQL `pg_stat` / audit (if enabled) | `db`, `orchestrator-db` | Whether `/debug/state` reads actually hit the tables |

The first four are obtainable from the VPS today. None require any code change.
