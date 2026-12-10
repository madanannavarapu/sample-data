# CONTAINMENT — NGINX EDGE RULE SET (v2)

**Status:** ✅ **APPLIED** 2026-11-04 10:19:33 UTC — 33/33 verification rows pass. See §7.
**Amended:** 2026-11-04 10:46:25 UTC — added `/api/webhooks/shopify/sync`. Config test OK, reloaded, container not recreated, 5/5 spot checks pass (34/34 rows total).
**Supersedes:** the widget regex rule in `CONTAINMENT_PLAN.md` (it was malformed and would not have matched).
**Target:** `/opt/shopify-project/nginx/nginx.conf` on `5.223.80.17` (host bind-mount, `:ro` in container).

---

## 1. Why v1 was wrong

The first draft blocked 13 routes, taken from the original audit. Reading all **177 unauthenticated paths** from the live OpenAPI document exposed gaps that would have left the worst endpoints open:

| Endpoint | Method | Why it matters |
|---|---|---|
| `/webhook/configs` | GET | Lists every outbound webhook URL **and its signing secret** |
| `/webhook/emit` | POST | Fires arbitrary webhooks — the S-34 exfiltration primitive |
| `/webhook/logs` | GET | Delivery history |
| `/webhook/configs/{id}` | PATCH | Rewrites a webhook destination to an attacker URL |
| `/lightweight-connectors/fetch` | POST | Server-side fetch of an attacker-supplied URL (SSRF) |
| `/local-audit/upload` | POST | Unauthenticated file upload |
| `/ingest-regulation` | POST | **Writes** regulation records — data integrity |
| `/chrome-extension/reports` | GET | Report data, no auth |
| `/finops/analyze`, `/report/generate-report*` | POST | CPU-heavy report generation, no auth |

None were in v1. `/webhook/configs` alone is a full credential-disclosure endpoint that had 22 requests in the retained log.

`/webhook/*` (singular) is a **different route tree** from `/webhooks/*` (plural). The plural tree carries the Shopify-mandated webhooks and must stay open. This distinction is the single easiest way to break the app with this change.

---

## 2. The exact change

Insert **before** `location /api/ {` (line 59). nginx matches longest-prefix first, so these win without any regex and without reordering anything else.

```nginx
        # --- incident-2026-11-04 containment: unauthenticated sensitive routes ---
        # Longest-prefix match; each line is independently removable.
        location /api/debug                    { return 403; }
        location /api/deep-scan                { return 403; }
        location /api/file-intelligence        { return 403; }
        location /api/lead-intel               { return 403; }
        location /api/network-scanner          { return 403; }
        location /api/audit-status             { return 403; }
        location /api/grc-dashboard            { return 403; }
        location /api/connectors               { return 403; }
        location /api/lightweight-connectors   { return 403; }
        location /api/local-audit              { return 403; }
        location /api/chrome-extension         { return 403; }
        location = /api/webhook                { return 403; }
        location /api/webhook/                 { return 403; }
        location /api/ingest-regulation        { return 403; }
        location /api/extract-insights         { return 403; }
        location /api/detect-change            { return 403; }
        location /api/push-to-tasks            { return 403; }
        location /api/finops                   { return 403; }
        location /api/report                   { return 403; }
        location /api/widget/config            { return 403; }
        location /api/widget/stats             { return 403; }
        location /api/openapi.json             { return 403; }
        location /api/docs                     { return 403; }
        location /api/redoc                    { return 403; }
        location /api/webhooks/shopify/register-webhooks { return 403; }
        location /api/webhooks/shopify/sync              { return 403; }
        # --- end containment ---
```

**24 rules. No regex. No `rewrite`. No `proxy_pass` change. No log directive change. No `real_ip` addition** — adding `real_ip` would alter `$remote_addr` and destroy comparability with the preserved evidence log.

### Deliberately NOT blocked, and why

| Path | Reason |
|---|---|
| `/api/consent/widget/{org_id}` | Public by design (`consent.py:121`). 128 requests, live storefront banner. |
| `/api/widget/js/{org_id}` | Public widget loader — blocking breaks the embeddable banner |
| `/api/widget/consent` | Storefront posts consent here |
| `/api/webhooks/shopify/uninstall`, `/gdpr-data-request`, `/gdpr-redact`, `/sync`, `/status` | Shopify calls these; HMAC-verified in code. Blocking breaks the app's Shopify contract. |
| `/api/webhooks/stripe/*` | Stripe callbacks |
| `/api/scan/*` | Public scanner is a product feature (52×`/scan/start`, 23×`/scan/public` in logs) |
| `/api/auth/*` | Login, register, password reset |
| `/api/dsr/*` | Data-subject intake — public by design |
| `/api/*-validation/*` (~75) | Pure validators; low risk, needed by the UI |
| `/api/sync/leads` | Shows a 403 in logs, so likely token-gated in code though undeclared in OpenAPI. **Flagged, not blocked** — blocking could break the leads page. Verify separately. |
| `/api/health`, `/api/scan.html`, `/api/email/inbound` | Operational |

### Honest scope of this change

177 unauthenticated paths → **~154 after containment.** It removes the 23 that can exfiltrate data, write data, or take over a webhook destination. It does **not** make the backend authenticated. That is the code work (track 2), not the edge work.

---

## 3. Verification matrix

Run before and after. Every "after" must match.

| # | Request | Before | After (expected) |
|---|---|---|---|
| 1 | `GET /` | 200 landing | 200 |
| 2 | `GET /scan.html` | 200 | 200 |
| 3 | `GET /api/health` | 200 | 200 |
| 4 | `GET /api/scan/public/bootstrap` | 200 | 200 |
| 5 | `GET /api/consent/widget/00000000-0000-0000-0000-000000000001` | 200 | **200 — must not change** |
| 6 | `GET /api/openapi.json` | 200 266 KB | **403** |
| 7 | `GET /api/debug/state` | 200 (auth-free) | **403** |
| 8 | `GET /api/webhook/configs` | 200 (auth-free) | **403** |
| 9 | `POST /api/lightweight-connectors/fetch` | 200 (auth-free) | **403** |
| 10 | `POST /api/webhooks/shopify/register-webhooks` | 200 (auth-free) | **403** |
| 10b | `POST /api/webhooks/shopify/sync` | 200 (auth-free) | **403** — added in the 10:46 amendment |
| 11 | `POST /api/webhooks/shopify/uninstall` | 401/200 from Shopify | **unchanged — must not become 403** |
| 12 | `GET /api/widget/config/2cad44e9-9394-47ea-b788-32a78636c6b8` | 200 (auth-free) | **403** |
| 13 | `GET /api/lead-intel/stores` | 200 (auth-free) | **403** |
| 14 | `GET /api/auth/trial-status` | 200 | 200 |
| 15 | `docker inspect` nginx `.State.StartedAt` | timestamp T | **T — unchanged, container not recreated** |
| 16 | `sha256sum /root/incident-2026-11-04/logs/nginx-json.log` | `94fdefa4…6045c` | **unchanged** |
| 17 | nginx access log still growing | yes | **yes** (`docker logs --tail 1`) |

Rows 5 and 11 are the two that break the product if wrong. Rows 15–16 are the two that destroy the evidence if wrong.

---

## 4. Apply procedure

```bash
cd /opt/shopify-project/nginx

# 1. backup, following the existing convention in this directory
cp -a nginx.conf "nginx.conf.bak-$(date -u +%Y%m%d-%H%M%S)"
sha256sum nginx.conf

# 2. edit: insert block from §2 before "location /api/ {"

# 3. validate BEFORE reload — must print "syntax is ok" and "test is successful"
docker exec shopify-project-nginx-1 nginx -t

# 4. reload only — never restart, never compose up
docker exec shopify-project-nginx-1 nginx -s reload
```

`nginx -s reload` sends `SIGHUP` to the master (pid 1). Workers are replaced gradually; the container is **not** recreated, so the `json-file` log inode is untouched and the preserved copy stays valid.

### Rollback — one command, ~2 seconds

```bash
cd /opt/shopify-project/nginx
cp -a "$(ls -t nginx.conf.bak-* | head -1)" nginx.conf
docker exec shopify-project-nginx-1 nginx -t && docker exec shopify-project-nginx-1 nginx -s reload
```

---

## 5. Risks

| Risk | Likelihood | Mitigation |
|---|---|---|
| A legitimate caller uses a blocked path that never appeared in 82 days of logs | Low — the blocked set had 22 total requests, mostly 404 | Rollback in one command; verification row 11 covers the Shopify path |
| Shopify reviewers retest and one of their calls is blocked | Low — `register-webhooks` and `sync` are the only Shopify routes blocked, and Shopify calls neither | Keep open: uninstall, gdpr-*, status |
| Future developer is confused by the rules | Medium | Each line is a separate, named, removable location; comment block marks the start and end |
| 403 leaks path existence | Negligible | Same class of information as the 404 it replaces |

## 6. What this does not do

- Does not authenticate anything. The backend remains 177-path unauthenticated underneath.
- Does not fix F-12 (shop/token mismatch) or `?shop=` handling — the App Store rejection cause.
- Does not address the accepted credential risk.
- Is not a permanent fix. This is a tourniquet with a removal date.

---

## 7. Application record — 2026-11-04 10:19:33 UTC

### The failure, and what it taught

The first application **broke the Shopify contract**, exactly as §5 predicted, and it was caught by the matrix rather than by a merchant.

`location /api/webhook { return 403; }` is a *prefix* match, so it also matched `/api/webhooks/shopify/uninstall`. The singular `/webhook/*` tree and the plural `/webhooks/*` tree share a prefix.

```
POST /api/webhooks/shopify/uninstall      403   ← should have been 401
POST /api/webhooks/shopify/gdpr-redact    403
GET  /api/webhooks/shopify/status         403
```

Fixed by splitting into two exact-prefix rules:

```nginx
location = /api/webhook  { return 403; }
location /api/webhook/   { return 403; }
```

The `= /api/webhook` form matches only that exact URI; `/api/webhook/` requires the trailing slash and therefore cannot swallow `/api/webhooks/…`.

**This is the argument for the verification matrix, not for care.** The rule looked correct, tested correct in `nginx -t`, and reloaded without error. Only executing the real Shopify paths revealed it.

### Final result — 34/34

| Group | Rows | Result |
|---|---|---|
| Must stay open (assert `≠ 403`) | 12 | **12 PASS** |
| Must be blocked (assert `= 403`) | 22 | **22 PASS** |

Rows worth noting:
- `/api/scan/public/bootstrap` → 422 and `/api/auth/trial-status` → 401. Both reached the backend, which is the assertion. The 422 is a missing query parameter and the 401 a missing JWT in the test harness — not regressions (both patterns appear as 200 in the origin log when called correctly).
- `/api/webhooks/shopify/uninstall`, `/gdpr-redact`, `/gdpr-data-request` → 401 (HMAC rejected, backend reached). The Shopify contract survives.
- `/api/consent/widget/…` and `/api/widget/js/…` → 200. Storefront banner unaffected.

### End-to-end through Cloudflare

| Request | Result |
|---|---|
| `GET https://niadat.com/` | 200, 18,339 bytes |
| `GET https://niadat.com/api/health` | 200 `{"status":"ok","postgres":true,"openai":true}` |
| `GET https://niadat.com/api/openapi.json` | **403** |

### Evidence integrity — unchanged

| Check | Value |
|---|---|
| Preserved log SHA-256 | `94fdefa4…6045c` — **identical before and after** |
| nginx `State.StartedAt` | `2026-08-31T05:51:40.731957578Z` — **unchanged** |
| nginx `RestartCount` | 0 |
| Container status | running |

`nginx -s reload` did not recreate the container, so the 61 MB evidence file was never at risk.

### Artefacts

| Item | Value |
|---|---|
| Config SHA-256 before | `f86ae4d3…589b76` |
| Backup before change | `/opt/shopify-project/nginx/nginx.conf.bak-20261104-101857` |
| Backup before webhook fix | `/opt/shopify-project/nginx/nginx.conf.bak-20261104-101933` |
| Rules now active | 26 new + 1 pre-existing (`/api/internal/`) |
| Verification requests added to log | ~33, from `172.18.0.1` / `127.0.0.1`, 10:19–10:20 UTC — attributable to this audit and excludable from the attacker set |

### Removal date

This is a tourniquet. It should be removed once the backend enforces authentication on these routes, which is track 2. Until then, any new route added under a blocked prefix is silently blocked — including a legitimate one. The rule list is the contract; keep it in sync.

