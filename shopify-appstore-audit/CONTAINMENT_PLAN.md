# CONTAINMENT PLAN — NiaDat production exposures

**Status: NOTHING IN THIS DOCUMENT HAS BEEN EXECUTED.** Read-only investigation only.
**Prerequisite:** `EVIDENCE_PRESERVATION.md` §3 steps 3.1-3.6 must complete first. Restarting or recreating the nginx container destroys the only copy of the request history.

---

## 1. Why the order matters more than the items

Three constraints fix the sequence:

1. **Container recreation destroys logs.** Any fix deployed by `docker compose up -d --build` replaces containers. Therefore: preserve → contain at the edge → only then change code.
2. **Edge containment needs no rebuild.** `nginx` reload re-reads config without destroying the container. That makes edge blocking the only containment action with zero evidence cost.
3. **Blocking an endpoint at the edge leaves it exploitable from inside the origin network** (e.g. via SSRF from `/deep-scan/scan` if that is still reachable, or from any co-located service). Edge blocking is containment, not a fix. It buys time; it does not close findings.

Order: **P0-1 edge block → P0-2 verify → P0-3 rotate only what the block makes safe → P1 code fix → P2 architecture.** No step may be reordered to make a fix land sooner.

---

## 2. Exposure inventory being contained

Confirmed reachable today (see `PRODUCTION_TOPOLOGY.md` §1-2). "Edge path" is the pattern to block; nginx strips `/api` when proxying, so blocking happens on the *public* path.

| # | Exposure | Public path | Method | Severity | What it gives an attacker |
|---|---|---|---|---|---|
| C-1 | `/auth/token` token disclosure | `/auth/token` | GET | CRITICAL | Live access token **and refresh token** for any installed shop, by domain name |
| C-2 | Unauthenticated PII dump | `/api/debug/state` | GET | CRITICAL | Consent records + DSR personal data for the hardcoded org |
| C-3 | Credential injection receiver | `/api/webhooks/shopify/register-webhooks` | POST | CRITICAL | Writes attacker-supplied `access_token`/`refresh_token` into `connector_connections` — hijacks the merchant's own integration |
| C-4 | Headless-browser SSRF | `/api/deep-scan/scan` | POST | CRITICAL | Server-side requests to any URL, rendered in a browser, response returned |
| C-5 | Cross-tenant token fallback | (no single path) | — | CRITICAL | Any shop's token used when the caller's mapping is absent — see §6 |
| C-6 | `?shop=` authorisation | `/orchestrator/api/*`, `/api/*` | any | CRITICAL | Shop-domain-as-credential across the whole orchestrator API |
| C-7 | 178 other unauthenticated operations | see §7 | any | HIGH aggregate | Read/write across leads, connectors, widget, audit, exports |

C-2 onward are all reachable from a residential IP with plain `curl` and no challenge. Cloudflare is not currently blocking scripted access (`/api/openapi.json` → 200, 266 KB).

---

## 3. P0-1 — Edge containment (single nginx change, hot reload)

### 3.1 The block list

Insert **above** the existing `location` blocks in the production nginx config. Production config must be taken from `docker exec nginx nginx -T`, not from the repo copy (`shopify-orchestrator/docker-compose.yml:98` mounts a path that does not exist → S-26).

```nginx
# --- INCIDENT CONTAINMENT 2026-11-03 — remove only after P1 fixes are verified live ---
# Returns 403 for the confirmed CRITICAL exposures. Exact/default only: no regex backrefs.
location = /auth/token                                   { return 403; }
location = /api/debug/state                              { return 403; }
location = /api/webhooks/shopify/register-webhooks       { return 403; }
location = /api/deep-scan/scan                           { return 403; }
location = /api/network-scanner/scan                     { return 403; }
location = /api/file-intelligence/analyze                { return 403; }
location = /api/docs                                     { return 403; }
location = /api/redoc                                    { return 403; }
location = /api/openapi.json                             { return 403; }
location ^~ /api/lead-intel/                             { return 403; }
location ^~ /api/lightweight-connectors/                 { return 403; }
location ^~ /api/webhook/                                { return 403; }
location = /api/audit-status                             { return 403; }
# --- end containment ---
```

Notes on specific lines:

- `location = /api/docs`, `/api/redoc`, `/api/openapi.json`: these serve the attack map. Blocking them costs the team nothing (the spec is in the repo) and removes the reconnaissance step.
- `/api/webhook/` (singular, the connectors router) is blocked wholesale because the routers' config CRUD, `emit`, `test` and `logs` are all unauthenticated and one of them (`emit`) triggers outbound delivery to attacker-named targets. Blocking the path is smaller than enumerating twelve operations.
- `^~` is used so a later regex `location ~` cannot re-claim the path.
- `GET /widget/config/{org_id}` and `PUT /widget/config/{org_id}` (S-28) are **deliberately not blocked**: the same prefix serves the consent widget loaded on merchants' storefronts. Blocking it takes customer-facing consent offline. Handle in P1 behind a method/path split (§5.3).
- `PUT` on widget config *is* an active cross-tenant write and should be blocked narrowly even at P0, because storefronts only ever `GET`:

```nginx
location ~ ^/api/widget/config/[^/]+$ { limit_except GET { deny all; } }
```

### 3.2 Also block at Cloudflare (same window, if dashboard access exists)

A WAF custom rule blocking the nine exact paths plus `/api/lead-intel/*`, `/api/webhook/*`, `/api/lightweight-connectors/*` adds a second, independent layer and survives an nginx misconfiguration. It does **not** replace the nginx rule: if the origin IP is reachable directly, Cloudflare rules do nothing (see §3.5).

### 3.3 Apply and verify

```bash
# 1. Back up the live config
docker exec nginx cat /etc/nginx/conf.d/default.conf > /root/incident-2026-11-03/meta/nginx.conf.bak
docker exec nginx nginx -T > /root/incident-2026-11-03/meta/nginx.before.conf 2>&1

# 2. Validate before reloading — a bad config takes the whole site down
#    (copy edited file in, then)
docker exec nginx nginx -t

# 3. Reload, do NOT restart — reload keeps the container and its log file
docker exec nginx nginx -s reload
```

Verification matrix — every row must pass before P0-1 is called done:

| # | Check | Expected | If it fails |
|---|---|---|---|
| V1 | `curl -s -o /dev/null -w '%{http_code}' https://niadat.com/auth/token?shop=x` | `403` | Rule not matched — check `location` precedence; do not proceed to P0-2 |
| V2 | `.../api/debug/state` | `403` | as above |
| V3 | `.../api/webhooks/shopify/register-webhooks` (GET, no body) | `403` (not 405) | 405 means the location matched but nginx forwarded; re-check the block |
| V4 | `.../api/deep-scan/scan` (GET) | `403` | as above |
| V5 | `.../api/docs`, `.../api/redoc`, `.../api/openapi.json` | `403` | as above |
| V6 | `.../api/lead-intel/stores` | `403` | prefix rule malformed |
| V7 | `.../api/webhook/configs` | `403` | as above |
| V8 | `.../api/health` | `200` `{"status":"ok",...}` | **STOP — you broke the app; roll back immediately** |
| V9 | `https://niadat.com/` | `200` | **STOP — roll back** |
| V10 | `.../api/widget/js/<known-org>` | `200` | widget must stay up |
| V11 | A real merchant login through the embedded admin | works | login path must not be in the block list |
| V12 | `GET .../api/widget/config/<known-org>` | `200` | must stay readable |
| V13 | `PUT .../api/widget/config/<known-org>` with no body | `403`/`405`, not `200` | method split not applied |
| V14 | `docker exec nginx tail -5 /var/log/nginx/access.log` (or container stdout) | new lines appearing | confirms logging still flows post-reload |

Rollback is `cp` the `.bak` over the live file and `nginx -s reload`. Both take seconds and destroy nothing.

### 3.4 What P0-1 does not fix

- **C-5 (cross-tenant token fallback) has no path to block.** It is not an endpoint; it is a code path inside any caller. It remains live after P0-1. Its blast radius is however bounded by whichever token-consuming endpoints remain reachable — which is why the code fix is P1, not P2.
- **C-6 (`?shop=`) remains open on `/orchestrator/api/*`.** Blocking it would break the app for every installed merchant, since that is currently the only auth model. It cannot be contained without a fix. Documented as accepted risk for the containment window; the exposure requires knowing an installed shop's domain.
- **In-origin reachability.** Edge rules do nothing for requests originating inside the Docker network. If any remaining unauthenticated endpoint can be made to issue a server-side request (the SSRF in C-4 is blocked; `lead-intel/scan` is blocked; `network-scanner` is blocked), the internal surface is not reachable from outside. Re-check after P1 for any *new* egress primitive.
- **Direct-to-origin access.** If the origin IP is reachable without Cloudflare (unverified — `PRODUCTION_TOPOLOGY.md` §3 #14), the Cloudflare rule is decorative and the nginx rule is the only control.

### 3.5 If the origin is directly reachable

Test from an external host:

```bash
curl -sk --resolve niadat.com:443:<origin-ip> https://niadat.com/api/health
```

If that returns 200, add a host firewall rule allowing only Cloudflare's published ranges to 443, or configure `nginx` with `allow`/`deny` per Cloudflare's IP list. This is a second P0 item, not optional — otherwise an attacker who learns the origin IP bypasses every edge rule above.

---

## 4. P0-2 — Close the write-channel evidence question (no config change)

Before rotating anything, answer: **has `register-webhooks` or `/auth/token` been used?**

```bash
docker exec db psql -U postgres -d compliance_engine -c \
  "select organization_id, platform, created_at, updated_at,
          metadata->>'shop_domain' as shop
   from connector_connections
   where platform ilike '%shopify%'
   order by updated_at desc limit 200;"
```

Read: rows whose `created_at`/`updated_at` do not correspond to a known install. Those are candidate injections. **Do not delete or edit them yet** — they are evidence, and P0-3 needs to know which credentials to distrust.

Same for the orchestrator DB: compare `Shop.updatedAt` against the merchant install dates in the Partner Dashboard.

If a row's timestamp cannot be tied to a legitimate install, treat that shop's credentials as compromised and move it to the front of P0-3.

---

## 5. P1 — Code fixes (after P0-1 verified, after logs preserved)

Each item states the minimal change and the test that proves it. These are the *only* changes needed to close the P0 findings; broader refactors belong to P2.

### 5.1 C-1 `/auth/token` — delete the route, do not gate it

The route's only legitimate consumer is a debugging workflow. Gating it behind auth leaves the same disclosure one credential away. Delete the handler (`shopify-orchestrator/server/routes/auth.ts`), and delete any caller.

**Test:** route returns Express's default 404 (not the handler's 26 B `{"error":"Shop not found"}`), and no file in the tree references `auth/token`.

### 5.2 C-2 `/debug/state` — delete the router mount

`main.py:78` imports it; `debug.py` hardcodes `DEFAULT_ORG`. Delete the mount and the file. Nothing in the frontend calls it (verified: no reference outside `main.py`).

**Test:** `/api/debug/state` → 404; `openapi.json` no longer lists it.

### 5.3 C-3 `register-webhooks` — remove the credential-accepting parameters

The endpoint exists to register webhooks for a shop that is already installed. It therefore needs no caller-supplied tokens: it must read the token from `connector_connections` (or the orchestration DB) by `organization_id`, resolved from the *authenticated* session. Concretely: drop `access_token` and `refresh_token` from the query signature, add `Depends(require_org_admin)`, derive `shop` from the caller's org.

**Test:** a POST carrying `access_token=` is rejected (unexpected parameter or 422); a POST with no auth is 401; a POST as the org admin registers using stored credentials and never echoes them.

### 5.4 C-4 `/deep-scan/scan` — authenticated + egress guard

Two separate defects: no auth, no URL guard. Fixing only the first leaves an authenticated SSRF (any merchant can scan internal hosts). Required: auth dependency **and** a host allowlist/denylist that rejects RFC1918, loopback, link-local, metadata endpoints, and resolves-then-rechecks DNS.

**Test (offline, not against production):** `http://127.0.0.1:8000/api/health`, `http://169.254.169.254/`, `http://db:5432` all rejected; a public URL accepted.

### 5.5 C-5 F-12 cross-tenant token fallback — remove the fallback

Locate every place a token is resolved and confirm none returns "any shop's token" when the per-org lookup misses. The fallback must become an exception. This is the item that cannot be contained, so it is the highest-priority *code* change.

**Test:** an org with no `connector_connections` row gets a 4xx, not another org's token.

### 5.6 C-6 `?shop=` — the decision, not the patch

`validate-session.ts:29-59` treats the `shop` query parameter as proof of identity. There is no partial fix: either the app verifies a Shopify session token (App Bridge JWT) on every request, or it keeps this model. Recommend: verify the session token, and keep `?shop=` only as a *hint* that must match the token's `dest` claim.

**Test:** request with `?shop=A` and a session token for shop B is rejected.

### 5.7 C-7 the remaining 178 operations

Do not fix these one by one. One change: a router-level default dependency applied at mount time, with an explicit allowlist of public routes (`/api/health`, `/api/widget/js/*`, `/api/consent/*` public reads, `/api/exports/badge/*`). This is the smallest diff that closes the class.

**Test:** a generated table of every operation → declared-public or 401-without-token; no blanks. Reconcile against `/api/openapi.json`.

---

## 6. Per-item risk and rollback

| Item | User-visible impact | Rollback | Irreversible? |
|---|---|---|---|
| P0-1 nginx block | API docs unavailable; leads/connector/debug endpoints 403. Merchant app flow unaffected if V11-V12 pass | `cp` backup + `reload` | No |
| P0-1 widget method split | `PUT` on widget config blocked — only affects admin config save until P1 | remove the one `location` | No |
| P0-2 DB query | none (read-only) | n/a | No |
| P0-3 rotation | see `CREDENTIAL_ROTATION_PLAN.md` | per-secret; some can cause logout or broken integrations | **Yes, some** — see that document's dependency order |
| P1 5.1 delete route | none known | git revert (once VCS exists — F-05 blocks this today) | No |
| P1 5.2 delete debug | none | same | No |
| P1 5.3 register-webhooks | webhook (re)registration must now come from the app, not a script. Any ops runbook calling it with a token breaks — check runbooks first | revert | No |
| P1 5.4 deep-scan guard | scans of internal hosts stop working (that is the point) | revert | No |
| P1 5.6 session tokens | **breaks every installed merchant until reinstall** if done without the App Bridge path in place | do not deploy without a tested reinstall path | Effectively yes |
| P1 5.7 default auth dependency | any public route not on the allowlist breaks | add to allowlist | No |

**F-05 interaction:** with no version control on these trees (F-05 / S-13), "revert" is a manual restore. Copy the exact deployed source into the evidence directory before changing anything (§3.3 of `EVIDENCE_PRESERVATION.md`), so a bad fix can be undone byte-for-byte.

---

## 7. Residual exposure after P0-1 only

| Exposure | After P0-1 |
|---|---|
| C-1 `/auth/token` | Blocked at edge. **Exploitable from inside the origin network and via direct origin IP if reachable.** |
| C-2 `/debug/state` | Same. |
| C-3 register-webhooks | Same. Existing injected rows remain. |
| C-4 `/deep-scan/scan` | Same. |
| C-5 cross-tenant fallback | **Still live.** No path to block. |
| C-6 `?shop=` | **Still live** on `/orchestrator/api/*`. |
| C-7 178 operations | 30-ish blocked; the rest (auth, consent, exports, billing, validation) **still open**. |
| Credentials already leaked | **Unaffected by any containment.** Only rotation addresses this. |

Containment stops new exploitation from the internet. It does not undo what has already happened, and it does not close a single finding. Findings close per the closure rule: reproducible test + verified correction + regression coverage + independent evidence.

---

## 8. Execution checklist

- [ ] `EVIDENCE_PRESERVATION.md` §3.1-3.6 complete, `SHA256SUMS` recorded
- [ ] Production nginx config extracted via `nginx -T` (not the repo file)
- [ ] Backup of live config stored in the evidence directory
- [ ] Block list inserted, `nginx -t` passes
- [ ] `nginx -s reload` (never `restart`)
- [ ] V1-V14 all pass
- [ ] Cloudflare WAF rule applied (if dashboard access available)
- [ ] Origin bypass test (`--resolve`) run; firewall rule added if 200
- [ ] P0-2 DB query run; anomalous `connector_connections` rows identified and recorded (not deleted)
- [ ] Incident commander sign-off recorded with UTC timestamp
- [ ] `CREDENTIAL_ROTATION_PLAN.md` step 1 started
- [ ] P1 items scheduled; none deployed before P0-1 verified
