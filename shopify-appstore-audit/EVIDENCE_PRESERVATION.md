# EVIDENCE PRESERVATION — NiaDat production security exposures

**Purpose:** capture everything needed to determine whether the exposures were used, before any containment action, deploy or restart destroys it.
**Hard rule:** this document contains no secret values and no customer data. Where a location holds secrets or PII, only the location is cited.

---

## 1. Current retention state — confirmed

| Fact | Evidence |
|---|---|
| nginx has no `access_log` or `log_format` directive | `shopify-orchestrator/nginx.conf` — grep returns neither; only `proxy_set_header` lines reference `$remote_addr` |
| nginx has no real-IP module configured | Same file — no `set_real_ip_from`, no `real_ip_header`. Behind Cloudflare, `$remote_addr` will be a **Cloudflare edge IP**, not the client |
| nginx service has no log volume and no logging driver | `docker-compose.yml:91-105` — volumes are config, html, ssl, certs only; no `logging:` block anywhere in the file |
| Logs therefore live only in container stdout | Docker default `json-file` driver writes under `/var/lib/docker/containers/<container-id>/` on the host |
| Container recreation discards them | `docker compose up -d --build`, `docker compose down`, or `docker system prune` replace the container and its log directory |
| The repo's compose is not the production compose | `docker-compose.yml:98` mounts `./nginx/nginx.conf`, but no `nginx/` directory exists in the tree (S-26). Production compose is on the VPS only |

**Conclusion: the only copy of request history is on the VPS host filesystem, in Docker's container log directory, and it disappears the moment the nginx container is recreated.** This is finding S-25 and it is the reason Part A must precede Part C.

---

## 2. What evidence exists today

| Artefact | Status | Location | Notes |
|---|---|---|---|
| Production nginx access logs | **Possibly on VPS only**; not verified | `/var/lib/docker/containers/<nginx-id>/<nginx-id>-json.log` | Untested whether they exist or how far back |
| Cloudflare request/security logs | **Unknown plan/retention** | Cloudflare dashboard; Logpush if configured | Must be checked before assuming anything is retained |
| Application logs (`compliance-backend`, `shopify-orchestrator`) | Possibly on VPS | Same Docker container-log path | Python `print()` calls (e.g. `routers/webhooks.py`, `local_audit.py`) land here |
| PostgreSQL rows written by exposed endpoints | Live in both DBs | `db`, `orchestrator-db` | E.g. `connector_connections` (S-03 injection), `email_drafts`, `clients`/leads (S-32). These are the durable record of *writes*, even if reads left no trace |
| Deploy history | **None** | — | No VCS, no image digests captured, no CI |
| Local source trees | Present | workspace | mtimes only; they bound code existence, not deployment |
| Local browser console logs | Present | `.playwright-mcp/console-*.log` (40+ files, 2026-09-22 to 2026-10-01) | **Not** access logs. May contain URLs visited in testing, possibly including `?shop=demo`. Handle as untrusted: console output can contain tokens. Do not open casually; if used, treat as sensitive |
| This investigation's production probes | Recorded | §6 below | 10 unauthenticated GETs, 18:00-18:11 UTC |

Nothing on the local machine constitutes production access evidence.

---

## 3. Preservation procedure (run before anything else)

Execute in this order on the VPS. Every command is read-only. **Do not** run `docker compose`, `docker restart`, `docker system prune`, `docker image prune`, or edit nginx config until step 6 completes.

### 3.1 Freeze the metadata first (seconds)

```bash
mkdir -p /root/incident-2026-11-03/{meta,logs,db,cf}
cd /root/incident-2026-11-03

docker ps -a --no-trunc --format '{{json .}}' > meta/docker-ps.json
docker inspect $(docker ps -aq) > meta/docker-inspect.json
docker images --no-trunc --digests > meta/docker-images.txt
docker info > meta/docker-info.txt
docker version > meta/docker-version.txt
date -u > meta/capture-time-utc.txt
```

`docker inspect` records, per container: image digest, creation time, started time, restart count, logging driver and options, mounts. That is what makes the log files interpretable later, and it is the only way to date the deployed build.

### 3.2 Copy the log files with their directories intact

```bash
for id in $(docker ps -aq); do
  src=$(docker inspect -f '{{.LogPath}}' "$id" 2>/dev/null)
  [ -n "$src" ] && mkdir -p "logs/$id" && cp -a "$src" "logs/$id/"
done
```

Copying the host file (rather than `docker logs`) preserves rotation state and avoids re-reading through the daemon. Then, as a second, independent capture:

```bash
for n in nginx compliance-backend compliance-frontend shopify-orchestrator db orchestrator-db; do
  docker logs --timestamps "$n" > "logs/${n}.stdout.log" 2>&1
done
```

### 3.3 Nginx: capture the effective config and routing

```bash
docker exec nginx nginx -T > meta/nginx-effective.conf 2>&1
docker exec nginx ls -la /var/log/nginx > meta/nginx-logdir.txt 2>&1
```

`nginx -T` is the authoritative configuration. The repo copy is known not to be it (S-26). This also settles whether an `access_log` exists that the repo file does not show.

### 3.4 Database: preserve the write-record, without exporting PII

Do **not** dump customer tables to a shared location. Capture structure and counts only:

```bash
docker exec db psql -U postgres -d compliance_engine -c \
  "select relname, n_live_tup from pg_stat_user_tables order by n_live_tup desc;" \
  > db/compliance_counts.txt

docker exec db psql -U postgres -d compliance_engine -c \
  "select platform, organization_id, created_at, updated_at, metadata->>'shop_domain' as shop from connector_connections order by updated_at desc;" \
  > db/connector_connections_meta.txt   # shop domain only; no token columns
```

`connector_connections` timestamps are the best available evidence of when a `register-webhooks` call last wrote credentials (S-03). Keep shop domains out of any report that leaves the incident team.

### 3.5 Cloudflare

In the dashboard, before anything else: confirm **which plan** and therefore **what retention applies**. Export the request log coverage for the exposure window if the plan provides it; enable Logpush if it does not and the data still exists. Record the exact export range and timezone. Do not assume 24 hours, 72 hours or 30 days — check.

Capture, at minimum: request counts by path for `/auth/token`, `/api/debug/state`, `/api/deep-scan/scan`, `/api/webhooks/shopify/register-webhooks`, `/api/lead-intel/*`, `/api/webhook/configs`; and the top client IPs/user agents hitting them.

### 3.6 Integrity and chain of custody

```bash
cd /root/incident-2026-11-03
find . -type f -exec sha256sum {} \; > SHA256SUMS
sha256sum SHA256SUMS
chmod -R a-w logs meta db cf      # originals read-only
cp -a /root/incident-2026-11-03 /root/incident-2026-11-03-working
```

Record: who ran it, from which host, at what UTC time, and the hash of `SHA256SUMS`. Work only in the `-working` copy. Originals stay untouched.

### 3.7 Handle secrets inside the evidence

`register-webhooks` logs may contain `access_token` and `refresh_token` in query strings. Application logs may contain customer email addresses (`routers/webhooks.py:451-458` logs payload identifiers). Therefore:

- Evidence files are **secret-bearing artefacts**. Restrict to the incident team.
- When quoting a log line in any report, redact query parameters and any value matching a token prefix, and redact email addresses.
- Never paste raw log lines into a ticket, chat, LLM session or this audit directory.

---

## 4. What will destroy evidence (do not do these yet)

| Action | Effect |
|---|---|
| `docker compose up -d --build` | Recreates containers; container log directories are removed |
| `docker compose down` / `down -v` | Same, plus volumes on `-v` |
| `docker restart nginx` | Container keeps its log file, but in-flight buffer is lost; avoid until §3.2 done |
| `docker system prune -a` | Removes stopped containers and their logs; also removes the images you need for digest dating |
| Applying a code fix and deploying | Loses the exact vulnerable build; capture the image digest **and** a copy of the running source first |
| Rotating secrets before capturing logs | Invalidates the tokens that prove whether S-03/S-01 were used |
| Editing `connector_connections` rows | Destroys the write-record of credential injection |

Deploying a fix is the correct end state. It is only safe after §3.1-§3.6.

---

## 5. Evidence gaps that no procedure can close

1. **Retroactive retention.** If Docker's log files were already rotated or the container already recreated, that history is gone. Nothing recovers it.
2. **No client IP at origin.** Even with logs, behind Cloudflare without real-IP config the origin records edge IPs. Attribution then depends entirely on Cloudflare's copy. If Cloudflare's retention has lapsed for the window, per-client attribution is impossible.
3. **Read-only access is invisible in the database.** `GET /debug/state` leaves no row. Only the access log can show it.
4. **Deploy dates.** Without VCS or recorded digests, "when did this build go live" stays unknown even with full logs.
5. **The reviewed Shopify build.** Unrelated to this incident, but the same absence of VCS applies (F-05).

---

## 6. This investigation's own production access (for log correlation)

These are the only production requests made during this audit. They are unauthenticated GETs, made from the operator's own egress IP. **They will appear in the same logs being preserved and must not be mistaken for attacker activity.**

| # | Time (UTC, 2026-11-03) | Request | Status |
|---|---|---|---|
| 1 | ~18:04 | `GET https://niadat.com/` | 200 (17972 B) |
| 2 | ~18:04 | `GET https://niadat.com/orchestrator/` | 200 (1799 B) |
| 3 | ~18:04 | `GET https://niadat.com/auth?shop=probe.myshopify.com` | 302 |
| 4 | ~18:05 | `GET https://niadat.com/api/openapi.json` | 200 (266079 B) |
| 5 | ~18:05 | `GET https://niadat.com/orchestrator/api/auth/me` | 401 |
| 6 | ~18:05 | `GET https://niadat.com/api/health` | 200 (58 B) |
| 7 | ~18:08 | `GET https://niadat.com/auth/token?shop=probe-nonexistent-audit.myshopify.com` | 404 |
| 8 | ~18:08 | `GET https://niadat.com/auth/callback` | 400 |
| 9 | ~18:08 | `GET https://niadat.com/orchestrator/install` | 200 (1799 B) |
| 10 | ~18:08 | `GET https://niadat.com/orchestrator/api/apps?shop=probe-nonexistent-audit.myshopify.com` | 401 |
| 11 | ~18:09 | `GET https://niadat.com/api/docs` | 200 (2075 B) |
| 12 | ~18:09 | `GET https://niadat.com/api/redoc` | 200 (2035 B) |
| 13 | ~18:09 | `GET https://niadat.com/docs` | 404 (frontend 404 page) |
| 14 | ~18:10 | `GET https://api.ipify.org` (egress IP determination) | 200 |

**Auditor egress IP at time of capture: `106.51.161.135`** (the operator's own address, recorded solely so these 14 requests can be excluded from the attacker set).
**User agent:** `curl/<version>` (default).
**Deliberately not requested:** `/api/debug/state`, `/api/deep-scan/scan`, `/api/webhooks/shopify/register-webhooks`, `/api/lead-intel/*`, `/api/widget/config/<real-org>`. Reasons: they return personal data or perform outbound actions, and any such request would (a) expose PII to the auditor and (b) contaminate the very evidence under preservation. Their existence and reachability are proven from `/api/openapi.json` instead, which is sufficient for containment planning.

**No response body containing personal data was retrieved, stored or displayed during this investigation.** The 266 KB `/api/openapi.json` contains route schemas only.

---

## 7. Preservation checklist

- [ ] `docker ps -a --no-trunc` captured
- [ ] `docker inspect` for all containers captured (digests, created times, logging driver)
- [ ] `docker images --digests` captured
- [ ] Container log files copied from host paths
- [ ] `docker logs --timestamps` captured for all six services
- [ ] `nginx -T` effective config captured
- [ ] `nginx` log directory listing captured
- [ ] DB table counts and `connector_connections` metadata (no token columns) captured
- [ ] Cloudflare plan, retention and export range recorded
- [ ] Cloudflare export completed for the exposure window
- [ ] `SHA256SUMS` generated and its hash recorded out-of-band
- [ ] Originals set read-only; working copy created
- [ ] Capture time, operator and host recorded in UTC
- [ ] Auditor's §6 requests noted for exclusion
