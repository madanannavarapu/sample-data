# FRESH-STORE TEST PLAN — NiaDat Compliance Engine

**Status: NOT EXECUTED.** No Shopify development store was available and no Partner Dashboard session was provided for this audit. Every step below is therefore **UNVERIFIED by execution**. Where the source code proves an outcome without needing to run it, that step is marked **FAIL (static proof)** and the proof is cited — this is code evidence, not a simulated test.

**Purpose:** the plan a reviewer effectively performs. It is written so it can be executed later by one engineer in under two hours, and so that the result of each step is unambiguous.

---

## 0. Test environment and rules

| Item | Requirement |
|---|---|
| Store | Disposable Shopify **development** store, created for this test. Partner org member access. Not the production store. |
| Pre-state | Fresh store, no apps installed, no prior data. Orchestrator DB: **zero rows** in `Shop`, `App`, `AppPermission`, `AppEvent`, `ComplianceFinding`, `ConsentRecord`, `DataSubjectRequest` for the test domain. Compliance DB: zero rows in `connector_connections` for the domain. |
| Verification of pre-state | `SELECT count(*)` on each table filtered by the test domain — must return 0. Screenshot the query output. |
| Browser | Clean profile, third-party cookies blocked, then a second run in incognito (Requirement 1.1.1). |
| Capture | Browser HAR for the whole journey; container logs (`docker compose logs compliance-backend shopify-orchestrator --since <start>`); DB queries after every write step. |
| Prohibitions | Do not touch the production store. Do not run `seed-demo.ts`. Do not call `POST /api/apps/custom`. Do not use `?shop=demo`. Do not use email/password registration. |
| Teardown | Uninstall via Shopify admin, then verify deletion (§15). Keep logs before teardown. |

**Two runs are required:** Run A on `master` as-is (baseline), Run B after remediation. The same script, the same assertions.

---

## 1. Install the application

- **Expected:** Merchant installs from the App Store listing or the app's install link. Shopify shows the scope consent screen listing exactly the scopes in `shopify.app.toml:8` — `read_customers, write_customers, read_orders`. Merchant is never asked to type a domain.
- **API requests:** `GET https://admin.shopify.com/store/<store>/oauth/install?client_id=…` → Shopify-hosted consent → `GET https://niadat.com/auth?shop=<store>.myshopify.com&hmac=…&timestamp=…`
- **DB records:** none yet.
- **Logs:** nginx access log entry for `/auth`.
- **Actual:** not executed.
- **Result:** **UNVERIFIED.**

## 2. Complete OAuth

- **Expected:** `/auth` (`server/routes/auth.ts:14-33`) generates state, sets the state cookie, redirects to `https://<shop>/admin/oauth/authorize`. Callback (`:35-134`) verifies HMAC, verifies state, exchanges the code with `expiring: 1` (`:75`), upserts `Shop` with `accessToken` + `refreshToken` + `tokenExpiresAt`, then redirects to `/orchestrator/?shop=…&connected=1`.
- **API requests:** `POST https://<shop>.myshopify.com/admin/oauth/access_token` with `{client_id, client_secret, code}` → expect `{access_token, scope, expires_in, refresh_token, refresh_token_expires_in}`.
- **DB records:** exactly one `Shop` row; `myshopifyDomain` = test domain; `accessToken` non-null; `tokenExpiresAt` ≈ now + `expires_in`.
- **Assertions:** granted scope string returned by Shopify **equals** the requested string. Record it verbatim — this is the "actually granted scopes" evidence for the permissions matrix.
- **Known risk (static):** `auth.ts:58-65` only checks state `if (state && storedState)`; a callback missing the cookie performs no CSRF check. Also `shop` is interpolated into the authorize URL without a `*.myshopify.com` assertion (`:22`).
- **Actual:** not executed.
- **Result:** **UNVERIFIED.** (Static risk: **PARTIAL** — S-16.)

## 3. Confirm authenticated shop identity

- **Expected:** after redirect, the embedded app boots, App Bridge supplies a session token, and the server derives the shop from that token.
- **Test:** open `https://niadat.com/orchestrator/?shop=<test>.myshopify.com&connected=1`, then **remove** `shop` from the URL and reload. The app must still work, because identity should come from the session token, not the query string.
- **API requests:** `GET /orchestrator/api/auth/me` with `Authorization: Bearer <session token>`.
- **Expected DB:** read-only.
- **Actual:** not executed.
- **Static prediction:** removing `shop` **breaks** the app. `frontend/src/api/shopify.ts:3-15` builds `shopFromUrl` from `window.location.search` and appends it to every request; `middleware/validate-session.ts:29-59` authorises on that parameter; only `/api/auth/me` verifies a session token (`routes/auth.ts:212-228`).
- **Result:** **FAIL (static proof)** — see F-07 / S-02, F-20.

## 4. Confirm granted permissions

- **Expected:** the scopes shown in Shopify admin → Apps → Compliance Engine match `shopify.app.toml:8`, and every scope is used.
- **Procedure:** Shopify admin → app → "API access"; screenshot. Cross-check against the grant response in §2.
- **Actual:** not executed. Partner Dashboard "Installed app scopes" also **UNVERIFIED** (no access).
- **Static finding:** `write_customers` is requested and never used by any code path in either backend (repo-wide grep; only string literals in risk-classification lists and `seed-demo.ts`). See F-21.
- **Result:** **FAIL (static proof)** on necessity; granted-vs-declared **UNVERIFIED**.

## 5. Load the embedded application

- **Expected:** app renders inside the Shopify admin iframe, App Bridge active, no console errors, no third-party-cookie dependency.
- **Checks:** `Content-Security-Policy: frame-ancestors https://*.myshopify.com https://admin.shopify.com` present (`server/index.ts:21-27`); App Bridge script loaded from the CDN before any other script (`frontend/index.html`).
- **Second run:** incognito with third-party cookies blocked — must behave identically (Requirement 1.1.1).
- **Actual:** not executed.
- **Static note:** the app also serves a fully functional standalone SPA at `/orchestrator` (`App.tsx:22,55-162` — `LandingPage`, `AuthPage`) which renders outside the admin. A reviewer landing there sees a product that does not need Shopify.
- **Result:** **UNVERIFIED** for execution; **FAIL** for the embedded-only requirement (F-25 / 2.2.2).

## 6. Retrieve real store data

- **Expected:** the app issues an authenticated Admin API query for the store's installed apps, and the response is non-empty.
- **API request expected:** `POST https://<shop>.myshopify.com/admin/api/2024-10/graphql.json`
  `query { appInstallations(first: 50) { edges { node { id accessScopes { handle } } } } }`
- **Expected DB:** none yet.
- **Static prediction:** this call **returns an error**, two independent reasons:
  1. `appInstallations` requires the `read_apps` scope, which is not requested (`shopify.app.toml:8`, `config.ts:10`, `docker-compose.yml:83`).
  2. The GraphQL client is pinned to `ApiVersion.October24` (`server/shopify.ts:11`) — a supported version, but the manifest declares the same, so this is not the blocker; the missing scope is.
- **Assertion to record:** the exact GraphQL error body (`ACCESS_DENIED` / `Unauthorized`), and whether the UI surfaces it or swallows it. `bulk-operations.ts:32` catches and continues.
- **Actual:** not executed.
- **Result:** **FAIL (static proof)** — F-02. This is the pivot of the whole review: after this step there is no Shopify data in the product.

## 7. Populate the application inventory

- **Expected:** apps returned in §6 are normalised by `ingestAppInstallations` (`app-graph.ts:25-75`) and persisted via `prisma.app.upsert`.
- **Verification:** `SELECT name, "shopId" FROM "App" WHERE "shopId" = '<shop.id>'` — names must equal the apps actually installed in the dev store (screenshot both).
- **Static prediction:** zero rows. `ingestAppInstallations` is called only from `bulk-operations.ts:144-145`, after the failing query. The only other writers are `POST /api/apps/custom` (`routes/compliance.ts:662`, manual entry) and `seed-demo.ts` (which refuses to run unless a `demo.myshopify.com` shop row exists — `seed-demo.ts:13-14`).
- **Result:** **FAIL (static proof)** — F-02. An empty inventory is the mathematically correct output of this build on a real store.

## 8. Run the compliance assessment

- **Expected:** the assessment consumes the inventory from §7 and produces findings that reference real installed apps.
- **Entry:** `POST /orchestrator/api/compliance/scan` → `runBuiltInComplianceScan` (`compliance-scanner.ts:126-174`).
- **Expected DB:** `ComplianceRule` rows (upserted, `:141`), `ComplianceFinding` rows (`:155`).
- **Static prediction:** the scan **runs successfully** and returns `scannedApps: 0`, `totalFindings: 0`. With an empty inventory every rule evaluates over an empty array.
- **Result:** **FAIL (static proof)** — not because the scan crashes, but because it produces a *successful, scored, empty* assessment with no Shopify involvement whatsoever. F-01.

## 9. Generate findings

- **Expected:** findings whose text names real store apps and real scopes.
- **Procedure (to make the failure visible):** install two third-party apps in the dev store that request `write_orders` before running the scan. A compliant build must flag them. This build cannot see them.
- **Expected DB:** `SELECT count(*) FROM "ComplianceFinding" WHERE "appId" IN (…)`.
- **Static prediction:** 0 findings, because §7 wrote 0 apps.
- **Result:** **FAIL (static proof)** — F-01, F-02.

## 10. Open an individual finding

- **Prerequisite:** requires a finding. On a fresh store there is none. To exercise the UI the tester must first either type an app into the manual form (`POST /api/apps/custom`) or seed the demo shop — **both of which are the defect under investigation.**
- **Test to run once a finding exists (post-remediation):** open the finding, confirm it names the app, the rule, the evidence and the affected scope.
- **Result:** **UNVERIFIED / NOT REACHABLE on a fresh store.**

## 11. Inspect source evidence

- **Expected:** the finding links to the actual store record it came from — e.g. the app's granted scopes as returned by Shopify.
- **Static prediction:** evidence is the local `AppPermission` row only (`app-graph.ts`, `compliance-evidence.ts`). There is no stored Shopify response, no request ID, no timestamped API payload. Nothing can be independently re-verified against Shopify.
- **Test:** attempt to reconcile one finding against Shopify admin's own app-permission screen. Record whether the two can be matched.
- **Result:** **FAIL (static proof)** — F-01, and the "independent verification" column of `FEATURE_PROVENANCE.md`.

## 12. Execute an available remediation

- **Expected:** an action that changes the store, or at minimum a documented manual step with verification.
- **Entry:** `remediation.ts` (roadmap/approval), `theme-cleanup.ts` (asset removal), `dsr-service.ts:79-105` (erasure).
- **Static prediction:** every remediation is a local status change. `theme-cleanup.ts:41` contains `isPresent: true // We'd need theme API access`; the Shopify client is imported at `:1-2` and never called. There is no `metafield`, `scriptTag` or theme-asset write anywhere in either repository (repo-wide grep returns only an interface name in `performance-scoring.ts:51`).
- **Test:** perform the "remediation" the UI offers, then check the Shopify admin for any change. Expect none.
- **Result:** **FAIL (static proof)** — F-22, F-15.

## 13. Verify the actual change

- **Expected:** after remediation, a re-scan reflects the change, and the change is independently visible in Shopify.
- **Static prediction:** the re-scan output is unchanged (it re-reads the same local rows), and Shopify shows nothing because nothing was written.
- **Result:** **FAIL (static proof).**

## 14. Uninstall the application

- **Expected:** merchant clicks Uninstall in Shopify admin. Shopify sends `app/uninstalled` to the URI in `shopify.app.toml:52` → `/webhooks/shopify/uninstall` → compliance-backend.
- **Expected behaviour:** shop-scoped data is purged or scheduled for purge; the app disappears from the admin; the embedded app no longer loads.
- **Static note:** the orchestrator's own uninstall handler (`routes/webhooks.ts:29-57`) is **dead code** — the manifest points at the Python route, not at `/webhooks/app_uninstalled`. Even that handler would only delete `prisma.app`, leaving `Shop.accessToken`, consent records, DSR records, findings, permissions and evidence in place.
- **Actual:** not executed.
- **Result:** **FAIL (static proof)** — F-16 / S-11.

## 15. Verify webhook handling and data deletion

- **Expected:** within the published window (the privacy policy says 30 days — `compliance-engine/backend/main.py:426`), all shop-scoped data is gone from both databases.
- **Verification queries, all of which must return 0:**
  - orchestrator DB: `Shop`, `App`, `AppPermission`, `AppEvent`, `ComplianceFinding`, `ComplianceRule`, `ConsentTemplate`, `ConsentPurpose`, `ConsentRecord`, `DataSubjectRequest`, `ComplianceScoreSnapshot`, `ComplianceEvidence`, `Incident`, `VendorNegotiation`, `AgentExecution` filtered by the test shop id/domain.
  - compliance DB: `connector_connections`, `webhook_events`, `consent_records`, `dsr_requests`, `activity_logs` filtered by the test domain.
- **Static prediction:** `connector_connections` retains the shop + token; `webhook_events` retains full customer payloads (`routers/webhooks.py:452-458`); the orchestrator retains everything except `App`. The redact handler anonymises only three tables (`:604-617`).
- **Additional assertion:** confirm the `app/uninstalled` delivery was received and HMAC-verified — check logs for the topic and the signature check result.
- **Result:** **FAIL (static proof)** — F-16 / S-11 / S-12.

---

## Summary of the journey

| Step | Result | Basis |
|---|---|---|
| 1 Install | UNVERIFIED | not executed |
| 2 OAuth | UNVERIFIED (PARTIAL risk) | S-16 |
| 3 Shop identity | **FAIL** | static: `?shop=` is identity |
| 4 Granted scopes | **FAIL** (necessity) / UNVERIFIED (granted) | F-21 |
| 5 Embedded UI | **FAIL** (standalone surface) | F-25 |
| 6 Retrieve store data | **FAIL** | static: `read_apps` not granted |
| 7 Populate inventory | **FAIL** | static: no writer path |
| 8 Run assessment | **FAIL** (runs, on nothing) | F-01 |
| 9 Generate findings | **FAIL** | F-01 |
| 10 Open a finding | NOT REACHABLE | no findings exist |
| 11 Inspect evidence | **FAIL** | local rows only |
| 12 Execute remediation | **FAIL** | no Shopify write path |
| 13 Verify change | **FAIL** | nothing changed |
| 14 Uninstall | **FAIL** | dead handler |
| 15 Data deletion | **FAIL** | PII retained |

**Reading:** the journey fails at step 6 and cannot recover. Steps 8-13 are not merely unverified — they are *expected to succeed* while operating on data that never came from Shopify, which is precisely the condition Requirement 2.2.1 describes.

## Minimum evidence needed to change any UNVERIFIED to PASS

1. Partner Dashboard: submission record for reference `128517` — submitted version, timestamp, declared and installed scopes, PCD approval.
2. A dev-store run of this script with HAR + logs + DB dumps for all 15 steps.
3. The OAuth grant response for §2 (proves granted scopes).
4. Shopify admin screenshots for §4, §9, §13, §15.
5. The reviewed screencast, to compare against §6-§9.

None of 1-5 was available during this audit.
