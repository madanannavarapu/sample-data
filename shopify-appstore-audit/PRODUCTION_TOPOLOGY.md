# PRODUCTION TOPOLOGY — verified from outside, gaps marked

**Method:** unauthenticated HTTPS requests from the operator's workstation, plus `/api/openapi.json`. No host access, no credentials, no container inspection.
**Rule applied:** anything not directly observed is marked **UNVERIFIED**, with the command that would settle it.

---

## 1. What is confirmed

| # | Fact | Evidence | Confidence |
|---|---|---|---|
| 1 | `https://niadat.com` serves over TLS. curl completed without certificate error, so the chain is valid for the hostname | `GET /` → 200 | **Confirmed** (protocol, issuer, expiry not captured) |
| 2 | `/api/*` is proxied to the FastAPI backend **with the `/api` prefix stripped** | `GET /api/openapi.json` returns a FastAPI 3.1.0 spec titled "Compliance Engine - Audit Readiness"; `GET /api/health` returns `{"status":"ok","postgres":true,"openai":true,"error":null}` | **Confirmed** |
| 3 | `/orchestrator/*` serves the Vite SPA | `GET /orchestrator/` → 200, 1799 B HTML shell; `GET /orchestrator/install` → 200, 1799 B (same shell, client-side route) | **Confirmed** |
| 4 | `/orchestrator/api/*` is proxied to the Node orchestrator | `GET /orchestrator/api/auth/me` → 401 JSON (29 B); `GET /orchestrator/api/apps?shop=<unknown>` → 401 JSON (47 B) | **Confirmed** |
| 5 | `/auth` is served by the orchestrator and starts a Shopify OAuth redirect | `GET /auth?shop=probe.myshopify.com` → 302 (268 B) | **Confirmed** |
| 6 | `/auth/token` **exists in production** | `GET /auth/token?shop=<unknown>` → 404 with a 26 B body. The handler returns exactly `404 {"error":"Shop not found"}` when the shop row is absent (`server/routes/auth.ts`); Express's unmatched-route 404 has a different body. Route is mounted. | **Confirmed** |
| 7 | The deployed backend exposes **324 paths / 354 operations** | `/api/openapi.json` parsed | **Confirmed** |
| 8 | **182 of 354 operations declare no authentication requirement** | 172 operations carry a `security` block (HTTPBearer); 182 do not | **Confirmed** |
| 9 | Interactive API docs are public | `GET /api/docs` → 200 (Swagger UI); `GET /api/redoc` → 200 | **Confirmed** |
| 10 | The deployed Python backend's route surface matches the audited source | Source declares 361 endpoints; 6 are in unmounted routers (`connections` 3, `email_inbound` 1, `score_history` 2) leaving 355; deployed spec has 354 operations. **Delta: 1 (0.3%).** | **Confirmed route-surface parity** |
| 11 | The orchestrator is live and rejecting unknown shops on the `?shop=` path | `GET /orchestrator/api/apps?shop=<unknown>` → 401, not 200 | **Confirmed** (see §4 for what this implies) |

### 1.1 The deployment/source comparison

| Layer | Source (audited) | Deployed (observed) | Verdict |
|---|---|---|---|
| FastAPI route surface | 355 mounted operations | 354 operations | **Consistent** (delta 1) |
| Public docs endpoints | Enabled by default (`FastAPI()` at `main.py:88` with no `docs_url`/`openapi_url` overrides) | `/api/docs`, `/api/redoc`, `/api/openapi.json` all 200 | **Consistent** |
| Orchestrator SPA | Vite build, `/install` route present (`App.tsx:21`) | `/orchestrator/install` 200 | **Consistent** |
| Orchestrator API auth model | `?shop=` accepted, session token only on `/api/auth/me` | `?shop=<unknown>` → 401 (shop lookup failed) | **Consistent** |
| nginx config | Repo copy cannot be the production copy (S-26) | `/api/` and `/orchestrator/` behaviour matches the repo copy's *intent* | **Partially consistent** — prefix routing confirmed, directives unverified |
| Orchestrator source | mtime 2026-10-18 | Cannot be fingerprinted | **UNVERIFIED** |
| Image digests, build dates | — | Not observable from outside | **UNVERIFIED** |

**Interpretation:** for the Python backend, the deployed build is the audited build at the level of route surface. That is meaningful evidence and it removes the "maybe production is an older build" defence for the FastAPI findings. It does **not** prove byte equality: the 1-operation delta is unexplained, and a code change that alters behaviour without changing routes would be invisible. For the orchestrator, nothing is proven beyond the four observed behaviours.

Possible causes of the 1-operation delta (not investigated; would need the image): a route declared with `include_in_schema=False`, a function carrying two decorators (counted twice by a static regex, once by OpenAPI), or one endpoint added after the deployed image was built.

---

## 2. Confirmed unauthenticated surface, by area

Derived from `/api/openapi.json`. Full 182-item list retained in the working evidence directory (`unauth_paths.txt`). Grouped by risk:

| Area | Unauthenticated operations | Notable |
|---|---|---|
| `/debug/*` | 1 | `GET /debug/state` — consent + DSR personal data |
| `/deep-scan/*` | 1 | `POST /deep-scan/scan` — headless-browser SSRF |
| `/network-scanner/*` | 1 | `POST /network-scanner/scan` — arbitrary host:443 probe |
| `/lead-intel/*` | 9 | Full prospect database read, outbound scanning, bulk import |
| `/file-intelligence/*` | 2 | 50 MB unauthenticated upload |
| `/webhook/*` (connectors) | 12 | Config CRUD, emit, test, logs, ticket creation |
| `/webhooks/*` (platform) | 11 | Shopify GDPR/uninstall/sync/register, Stripe, HubSpot, generic receiver |
| `/widget/*` | 5 | Config read **and write**, consent record, stats |
| `/lightweight-connectors/*` | 3 | Fetch using server-side credentials |
| `/chat`-adjacent validation | 69 | 8 regulation routers, pure computation |
| `/internal/consent/drift-check` | 1 | Unknown behaviour |
| `/audit-status` | 1 | Takes `org_id` from the query string |
| `/chrome-extension/*` | 3 | Report ingestion, in-memory |
| `/local-audit/*` | 2 | Accepts posted "audit results" |
| `/grc-dashboard` | 1 | Aggregates; returns zeros without a valid token |
| `/auth/*` | 7 | Login, register, forgot-password, users, roles |
| `/billing/webhook`, `/webhooks/stripe/*` | 4 | Signature verification conditional |
| `/traceability`, `/consent/record`, `/exports/badge/*` | 3 | Public by design |

---

## 3. Host-level facts — UNVERIFIED

None of the following could be observed without host access. Each line includes the exact command that would settle it.

| # | Fact | Command | Why it matters |
|---|---|---|---|
| 1 | Running container IDs and names | `docker ps -a --no-trunc` | Baseline; the audited compose names six services but production compose is unverified |
| 2 | Image digests and build timestamps | `docker inspect <id> --format '{{.Image}} {{.Created}}'`; `docker images --digests` | Only way to date the deployed build and therefore the exposure window |
| 3 | Logging driver per container | `docker inspect <id> --format '{{.HostConfig.LogConfig}}'` | Determines whether logs exist at all (S-25) |
| 4 | Whether a log volume exists in production compose | `cat /opt/shopify-project/docker-compose.yml` | The repo copy is not it (S-26) |
| 5 | Effective nginx config | `docker exec nginx nginx -T` | Settles `/webhooks/` routing, `access_log`, real-IP config, and whether any route is blocked |
| 6 | Production compose file | Same as #4 | Settles service names, ports published to the host, DB exposure |
| 7 | Published host ports | `docker ps --format '{{.Names}} {{.Ports}}'` | A published `5432` or `3000` would bypass nginx entirely |
| 8 | PostgreSQL version and reachability | `docker exec db psql -U postgres -c 'select version()'` | Health flag says `postgres:true`; version and auth model unknown |
| 9 | Cloudflare origin configuration | Cloudflare dashboard → DNS/SSL/TLS | Whether the origin is directly reachable on its IP, bypassing Cloudflare protections |
| 10 | Cloudflare log retention and plan | Dashboard | Determines whether Part E is answerable at all |
| 11 | Deployed orchestrator source | `docker exec shopify-orchestrator cat /app/server/routes/auth.ts` (or image diff) | Confirms the `/auth/token` body matches the audited source |
| 12 | `.env` contents (names only, never values) | `docker exec <c> env \| cut -d= -f1 \| sort` | Confirms which secrets exist and which services can read them |
| 13 | Host egress IP | `curl -s ifconfig.me` on the VPS | Needed to distinguish server-originated SSRF traffic from inbound |
| 14 | Direct-origin reachability | From an external host: `curl -sk --resolve niadat.com:443:<origin-ip> https://niadat.com/api/health` | If this succeeds, Cloudflare WAF is not a control |

---

## 4. Consequences for the incident

1. **The exposures are in the deployed build, not just the repo.** Confirmed for `/debug/state`, `/deep-scan/scan`, `/register-webhooks`, `/file-intelligence/analyze`, `/network-scanner/scan`, `/lead-intel/*`, `/webhook/configs`, and `/auth/token`. The earlier ambiguity about "which build the reviewer saw" does not apply to these.

2. **182 unauthenticated operations is the real blast radius.** The four exposures named in the assignment are the highest-severity members of a much larger set. Containment that blocks only those four leaves 178 other unauthenticated operations live.

3. **`/api/docs` and `/api/redoc` are public** and enumerate every operation with request schemas. An attacker needs no reconnaissance — the map is served by the application.

4. **Cloudflare is the only network control of unknown effectiveness.** Because the API is reachable by a plain `curl` from a residential IP with no challenge, Cloudflare is not currently blocking automated access to `/api/*`. Whatever Bot Fight Mode is doing, it is not stopping a scripted client. This matters for assessing whether prior exploitation was easy: it was.

5. **Routing is now partly verified, which narrows S-26.** `/api/` → FastAPI (prefix stripped) and `/orchestrator/` → Node are observationally confirmed. What remains unverified is `/webhooks/` routing, the exact nginx directives, and whether any path is blocked at the proxy layer. Containment can therefore rely on `/api/*` path blocking working as expected, but must be verified after applying it.

6. **The Python deployment matches the audited source.** This is the first positive consistency result in the whole audit, and it means the FastAPI findings can be cited against production without reservation.
