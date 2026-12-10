# CREDENTIAL ROTATION PLAN — NiaDat

**Status: NOTHING ROTATED.** Prepared for approval.
**Rule for this document:** locations and classifications only. No secret value, prefix, suffix, length or hash appears anywhere below. `SCRUBBED` marks a value deliberately withheld.

---

## 1. The two-axis model

A secret is dangerous in proportion to *how it leaked* (axis 1) and *what it unlocks* (axis 2). Rotation order follows axis 1 first — a secret that never left the host does not gate anything.

| Exposure class | Meaning | Rotation urgency |
|---|---|---|
| **E1 — published** | Committed in a file that has been transmitted (repo, image layer, OneDrive-synced tree, or any archive shared outside the host) | Immediate |
| **E2 — reachable** | Readable by an unauthenticated HTTP caller (returned in a response body) | Immediate |
| **E3 — injected** | Could have been *overwritten* by an unauthenticated caller (attacker supplies the value) | Immediate, plus integrity check |
| **E4 — on-host only** | Lives only in VPS `.env` / container env, never entered a repo or a response | Only if the host is suspect |
| **E5 — derived** | Recoverable from another secret already listed | Follows its parent |

E1 and E2 make rotation mandatory regardless of whether exploitation is proven: a leaked secret has no expiry.

---

## 2. Inventory (location only)

| # | Secret | Class | Where it lives | Where it leaked / is reachable | Unlocks |
|---|---|---|---|---|---|
| K-1 | Shopify app client secret | **E1** | VPS `.env`; also present verbatim in a committed source file under `shopify-orchestrator/` | The committed file is in the audited tree, in the Docker image (`COPY . .`, no `.dockerignore` — S-15), and in a OneDrive-synced directory | Minting/verifying OAuth, HMAC webhook validation, **and therefore forging webhook signatures** |
| K-2 | PostgreSQL password (`db`) | **E1** | VPS `.env`; committed alongside K-1 in the same file | Same as K-1 | Full read/write of every consent record, DSR, evidence row, connector credential |
| K-3 | PostgreSQL password (`orchestrator-db`) | **E4** (verify) | VPS `.env` | Not observed in a committed file — **UNVERIFIED**, confirm by grep before rotating | Every Shopify access token in `Shop` |
| K-4 | `JWT_SECRET` (orchestrator) | **E1** if committed; falls back to a literal dev string when unset (S-23) | VPS `.env`; code fallback at `server/routes/auth.ts:10` | The fallback literal is in source and therefore in the image | Forging any merchant session token |
| K-5 | `JWT_SECRET` (compliance backend) | **E4** | VPS `.env` | No committed value observed | Forging any API bearer token |
| K-6 | Shopify **access tokens** | **E2 + E3** | `orchestrator-db`.`Shop`.`accessToken`; `db`.`connector_connections` | Returned in a JSON body by `/auth/token` (C-1); overwritable by `register-webhooks` (C-3) | Admin API on the merchant's store (per granted scopes) |
| K-7 | Shopify **refresh tokens** | **E2 + E3** | Same two tables | Same | Indefinite re-minting of K-6 — **survives access-token expiry, which is why this is the worst secret in the set** |
| K-8 | `OPENAI_API_KEY` | **E4** | VPS `.env` | `/api/health` reports `openai: true` only — no value exposure observed | Billing abuse |
| K-9 | SMTP credentials | **E4** | VPS `.env` | None observed | Sending mail as the domain |
| K-10 | Stripe secret key / webhook secret | **E4**, with a fail-open caveat | VPS `.env` | If `stripe_webhook_secret` is unset, `handle_webhook` skips verification entirely (S-37) — the *absence* is the exposure | Payment events, subscription state |
| K-11 | Cloudflare API token | **E4** | VPS `.env` | None observed | DNS, WAF, and the logs being preserved in Part A |
| K-12 | Zoho credentials | **E4** | VPS `.env` | None observed | Mailbox access |
| K-13 | Connector creds (Slack/GitHub/Jira) | **E3** | `db`.`connector_connections` config JSON | Written by unauthenticated connector CRUD (S-34/S-09); **also readable** unauthenticated (config read returns the stored config) | Third-party tenant access |
| K-14 | Session/bearer tokens of end users | **E2-adjacent** | Browser `localStorage` (F-20) | Readable by any XSS; not server-disclosed | User impersonation until expiry |

**Determination needed before rotation:** grep the *entire* audited tree and the built image for each of K-1…K-13. Class E4 is an assumption, not a finding, until that grep is done.

---

## 3. Dependency order

Rotation is constrained, not free-form. Rotating out of order breaks production in ways that cost more than the exposure.

### 3.1 Hard dependencies

```
K-1 client secret  ──depends on──> P1 5.3 (register-webhooks no longer takes tokens)
K-7 refresh tokens ──depends on──> a tested reinstall/reauthorization path
K-6 access tokens  ──depends on──> K-7 rotation (rotating K-6 alone is cosmetic: K-7 re-mints it)
K-2 db password    ──depends on──> every service that reads it restarted in the same window
K-4 orchestrator JWT ──depends on──> acceptable mass logout
K-5 backend JWT    ──depends on──> acceptable mass logout
K-13 connector creds ──depends on──> the human who owns each third-party tenant
```

### 3.2 The order, and why

| Step | Action | Why here | Breaks what |
|---|---|---|---|
| 0 | Complete `EVIDENCE_PRESERVATION.md` | Rotation destroys the tokens that prove whether C-1/C-3 were used. Rotating first makes the incident permanently unclassifiable | nothing |
| 1 | **K-4** (orchestrator `JWT_SECRET`) — set a real value, remove the literal fallback | Independent of everything. Closes S-23. Does not touch Shopify | every logged-in orchestrator session |
| 2 | **K-5** (backend `JWT_SECRET`) | Same, independent | every logged-in API session |
| 3 | **K-2** (`db` password) — update `.env`, restart `compliance-backend` **and** any other consumer in one window | Depends only on services that read it; nothing else is waiting | brief backend downtime if the restart window is missed |
| 4 | **K-1** (Shopify client secret) — regenerate in Partner Dashboard, update `.env`, restart orchestrator **only after** P1 5.3 is deployed | If rotated while `register-webhooks` still accepts tokens, the new secret is used to forge the *next* injection with a fresh, valid signature | webhook delivery until `.env` updated; old HMACs rejected |
| 5 | **K-13** (connector creds) — per-tenant rotation by the owning human | Cannot be automated end to end; needs each third party's console | each connector until reconfigured |
| 6 | **K-7/K-6** (Shopify tokens) — **last, and only after** the reinstall path is proven on a test store | These are the only secrets whose rotation forces merchant-visible action. Doing it before the path exists strands every merchant | every installed merchant must reauthorize |
| 7 | **K-10** Stripe — set `stripe_webhook_secret` (it may currently be unset, which is the fail-open, S-37) | Configuration, not rotation; closes the fail-open | webhook delivery until the endpoint secret matches |
| 8 | K-3, K-8, K-9, K-11, K-12 — rotate on the same schedule, lower urgency | E4 unless the grep in §2 proves otherwise | mail/dns/openai briefly |

### 3.3 What must never happen

- **Do not revoke K-6/K-7 before step 6's prerequisite exists.** Revoking first leaves merchants with an app that cannot read their store and no automated way back. That is a production outage, not a security win.
- **Do not rotate K-2 before K-1's dependents are known.** If any service reads the DB password from a *committed* file rather than `.env`, rotating the DB leaves that service with the old, still-valid-elsewhere password and a broken connection.
- **Do not rotate and deploy a code fix in the same window.** If something breaks you will not know which change did it.

---

## 4. Per-secret procedure

### K-1 — Shopify client secret

1. Partner Dashboard → app → Client credentials → rotate. Note: this invalidates the current secret immediately for HMAC verification.
2. Update `/opt/shopify-project/.env` (the file, not the repo).
3. Remove the committed copy from the source file that holds it, and from git history if that tree ever gains version control.
4. Restart **only** `shopify-orchestrator`. Do not rebuild anything else.
5. Verify: a Shopify webhook delivery returns 200 (HMAC passes with the new secret); a delivery signed with the old secret returns 401.

**Prerequisite:** P1 5.3 deployed, otherwise step 5's success proves the new secret is *valid*, not that the injection channel is closed.

### K-2 — Database password

1. New password generated on the host, never transmitted through chat or the repo.
2. `ALTER USER` in `db`.
3. `.env` updated.
4. Restart `compliance-backend` (and `db` consumers in the same window).
5. Verify: `/api/health` returns `"postgres": true`; a read-only query through the API succeeds.

### K-4 / K-5 — JWT secrets

1. Generate, set in `.env`.
2. Remove the literal fallback in `server/routes/auth.ts:10` so a missing value aborts startup (S-23).
3. Restart the respective service.
4. Verify: an existing token is rejected; a fresh login works.

Expect and announce the mass logout. It is one event, not an incident.

### K-6 / K-7 — Shopify access and refresh tokens

**Do not start until:** a test store has completed install → authorize → uninstall → reinstall → authorize with sessions verified, and the reinstall path has been run end to end at least once against the *current* code.

1. Ship the session-token verification fix (P1 5.6).
2. Revoke per shop in Partner Dashboard / via the app's uninstall flow, one shop at a time.
3. Reinstall and reauthorize each merchant.
4. Verify per shop: a dashboard read returns real data (not the hardcoded org's — see F-13), and `connector_connections` holds a token whose `updated_at` is post-rotation.

### K-13 — Connector credentials

Per tenant. Rotate at the source (Slack app, GitHub PAT, Jira token), then re-enter through an **authenticated** config endpoint — which requires P1 5.7 or the scoped fix in 5.3's pattern, otherwise the re-entry uses the same unauthenticated write path that leaked them.

---

## 5. Verification for the whole rotation

| Check | Pass condition |
|---|---|
| No old value remains in the tree | `grep -r` for each old value across all three trees returns nothing (to be deleted after the check, never committed) |
| No old value remains in the image | `docker history --no-trunc <image>` shows no layer containing the value; `.dockerignore` exists (S-15) |
| No old value in any response | `POST /api/webhooks/shopify/register-webhooks` and `GET /auth/token` are gone or 403 (§5.1-5.3 of the containment plan) |
| HMAC still validates | A real Shopify webhook delivery → 200 |
| Every service starts | `docker compose ps` all healthy after the restart window |
| Every merchant still works | Dashboard loads real data for at least two shops |
| Nothing rotated is still accepted | Each old credential is rejected by its provider |

---

## 6. If the host is compromised (unknown today)

If any host-level indicator suggests filesystem access (unexpected cron, unknown SSH key in `authorized_keys`, unexplained `.env` read), then **every** secret is E1 regardless of §2's classification, and K-6/K-7 must be rotated without waiting for the reinstall path — accepting the merchant outage, because a compromised host means the attacker can mint tokens faster than revocation.

Host-integrity checks that would settle it (read-only, no changes):

```bash
last -a | head -50
cat /root/.ssh/authorized_keys
crontab -l; ls -la /etc/cron.*
docker ps --format '{{.Names}} {{.Image}} {{.CreatedAt}}'
find / -xdev -newer /root/incident-2026-11-03/meta/capture-time-utc.txt -type f -name '*.py' 2>/dev/null | head
```

None of these has been run.

---

## 7. Approval checklist

- [ ] Grep for every secret across all three trees and the image, to confirm E4 classifications
- [ ] P0-1 edge containment verified (rotation before containment leaks the new secret on the same schedule)
- [ ] Evidence preserved and hashed
- [ ] P1 5.3 deployed before K-1
- [ ] Reinstall path proven on a test store before K-6/K-7
- [ ] Maintenance window agreed for K-2 (DB) and K-4/K-5 (mass logout)
- [ ] Each third party notified for K-13
- [ ] Verification table §5 complete, signed, dated UTC
