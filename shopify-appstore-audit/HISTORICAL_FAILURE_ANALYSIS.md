# HISTORICAL FAILURE ANALYSIS — Why the previous audit passed a build Shopify rejected

**Audit date:** 2026-11-03
**Question under investigation:** the previous review examined OAuth, Admin API connectivity, token refresh, webhooks, installation and infrastructure health, concluded the app was ready, and Shopify then paused the submission under Requirement 2.2.1 — *"the app does not need to connect to Shopify in any way to automate its functionality."* How did a review that checked all of those things miss that?

---

## 0. Evidence base (and its limit)

| Source | State at audit time |
|---|---|
| Prior audit report | **Does not exist on disk.** No file in the workspace matches an audit/readiness report for the Shopify submission. The root `*.md` inventory contains only unrelated documents (AI gateway phase reports, astrology/ MCP reports, astrology/fixd token documents). |
| Git history | **Unavailable.** `compliance-engine/`, `shopify-orchestrator/` and `woocommerce-plugin/` are not under version control (F-05). `git log` in the workspace belongs to an unrelated Vedic astrology repository. There is therefore no commit history to review, no diff of what was submitted, and no way to date a fix. |
| Test reports | Only the checked-in test files. No run output, no CI artefact, no coverage report. |
| Conversation/project records | `.omo/plans/shopify-credential-exposure-fix.md` (2026-10-19) is the only pre-submission Shopify document that survives. It records a *security* fix plan, not a readiness assessment. |
| Shopify's own findings | The pause notice (quoted in the brief) plus the reviewer's screencast description: a working compliance audit with no store data. |

**Consequence for this report:** question 1 in the brief ("what did the October 30 audit actually verify?") **cannot be answered from evidence.** Any statement about what it checked would be reconstruction, not history. That inability is itself a finding (F-05, F-32) — an audit whose output cannot be re-examined cannot be audited.

What can be established is the *shape* of the review, from the brief's own list of what it covered: OAuth, Admin API connectivity, token refresh, webhook delivery, installation, infrastructure health. Every one of those is a **plumbing** check. Not one of them asks what data the product's output is made of.

---

## 1. The structural reason 2.2.1 was invisible to a plumbing checklist

A plumbing check and a provenance check answer different questions:

| Check | Question it answers | Passes on this build? |
|---|---|---|
| OAuth | Does the handshake complete and store a token? | **Yes** (`auth.ts:14-134`) |
| Admin API connectivity | Can the client reach `*.myshopify.com`? | **Yes** — `ApiVersion.October24`, valid host |
| Token refresh | Do expiring tokens refresh before expiry? | **Yes** (`index.ts:84-128`) |
| Webhooks | Are mandatory topics registered and HMAC-verified? | **Partly** — registered in the manifest; HMAC path broken in the orchestrator (S-10), present in Python |
| Installation | Can a merchant install it? | **Yes** |
| Infrastructure health | Are the containers up and answering? | **Yes** (per `nginx.conf`, `docker-compose.yml`, and the brief) |
| **Provenance** | **Does removing Shopify change the product's output?** | **No — and this was never asked** |

Every checked item can be green while the product is a local database with a Shopify login screen. Requirement 2.2.1 is not a connectivity requirement. It is a requirement about **what the automation is made of**. Checking connectivity and concluding compliance is a category error, not an oversight of detail.

The specific chain that a provenance check would have exposed, in four code reads:

1. `compliance-scanner.ts:126-133` — the scan reads `prisma.app.findMany`.
2. `bulk-operations.ts:4-25` — the only writer of that table from Shopify needs `read_apps`, which is not in `shopify.app.toml:8`.
3. `routes/compliance.ts:662` — the *other* writer is a manual-entry form.
4. `routes/auth.ts:151-179` — a third writer of shop identity is email registration, fabricating `accessToken: 'web-token'`.

Read in isolation each file looks fine. Read in that order, the product's data supply is fully accounted for and Shopify is not in it. That ordering — "follow the data, not the integration" — is the check that was absent.

---

## 2. Answers to the ten questions

**1. What did the October 30 audit actually verify?**
Not recoverable — no artefact exists. What can be said with evidence: the checks named in the brief are all presence/health checks, and each of those specific mechanisms is present and largely working in the current code. The review verified what it set out to verify. It set out to verify the wrong things.

**2. Which critical checks were absent?**
(a) Data-provenance trace per feature; (b) execution of a clean-store journey; (c) granted-vs-declared scope comparison; (d) "does the output change when Shopify data changes?" test; (e) audit of manual/demo data entry points; (f) a review of the screencast against the code that would produce it; (g) a version-control baseline, without which (b) and (c) cannot be tied to a build.

**3. Why did the readiness process consider the app ready?**
Evidence-backed reconstruction, stated as hypothesis: the readiness criteria were satisfied by *observable state* — the app installed, the dashboard rendered with data, the API returned 200, tokens refreshed, containers healthy. That state is producible without Shopify (§4). A readiness gate that asks "does it work?" and not "what is it working on?" returns green. Confirming hypothesis: `dashboard-service.ts:165-178` reports the platform as "connected" from the existence of a database row, not from an API call — a status surface that asserts connectivity it never tested.

**4. Were mocked tests mistaken for integration tests?**
**Yes — and it is stated in the test file itself.** `compliance-engine/backend/tests/test_shopify_admin.py:3`: *"All tests mock httpx and database. No real Shopify API calls."* The Shopify test suite exercises wire-format mapping against a mocked transport. It proves the client is *shaped* correctly; it cannot prove the client *works*. Stronger evidence that it was never treated as a limitation: `tests/test_shopify_admin.py:125` asserts `url.endswith("/admin/api/2024-01/graphql.json")` — the suite is pinned to a version that has been retired for over a year (F-04). The tests pass precisely because they never contact Shopify.

**5. Were API health checks mistaken for feature verification?**
**Yes.** Three concrete mechanisms:
- `dashboard-service.ts:165-178` — "connected" is `Boolean(shop)`.
- `compliance.ts:100-128` — "API version compliance" reads `shop.apiVersion`, a column defaulting to `"2024-10"` (`schema.prisma:29`). The app checks a field it wrote itself, labelled as a compliance verdict.
- `runBuiltInComplianceScan` returns a success-shaped object with `scannedApps: 0` (`compliance-scanner.ts:126-174`) rather than an error, so a completely empty store reads as a clean scan.

**6. Were demo data and manual insertion overlooked?**
Every populated dashboard observed before submission had to come from one of exactly three sources, because there is no fourth: `seed-demo.ts`, `POST /api/apps/custom` (`routes/compliance.ts:662`), and the `?shop=demo` / email-registration identity paths. `seed-demo.ts:13-14` refuses to run unless a `demo.myshopify.com` shop row exists, which is created by `validate-session.ts:35-48` — i.e. the demo data path and the demo identity path are designed to work together. The most likely reading of the reviewer's screencast is that it showed this path working. **This cannot be confirmed** without the screencast; what is confirmed is that no other path can produce the observed result.

**7. Were permission discrepancies known?**
**UNVERIFIED** (no artefact). Two observations bearing on it: `write_customers` appears in the scope string, in risk-classification arrays, in the manual-entry form's placeholder text (`AppInventory.tsx:218`) and in `seed-demo.ts:38,60` — but is used by no mutation anywhere. That pattern is characteristic of a scope list copied from an example rather than derived from the calls the app makes. Separately, the code comment at `shopify_admin.py:94-98` states the Partners declaration covers Name and Email while the client also collects IP address and user agent (`schema.prisma:360-377`) — a discrepancy recorded *in the source*, which suggests someone noticed and left it.

**8. Did anyone verify the reviewer's user journey?**
No. The journey is specified in `FRESH_STORE_TEST_PLAN.md` and fails at step 6 on static proof alone. A reviewer-facing run-through of install → inventory → finding → remediation would have stopped there in minutes.

**9. Which earlier warnings were not closed?**
`.omo/plans/shopify-credential-exposure-fix.md` (2026-10-19) lists four exposure paths with severities, an ordered fix plan (P1 "AUTHORIZED"), and a rotation step. At audit time:
- `auth.ts:118-126` still puts `access_token` and `refresh_token` in a query string (S-03).
- `routers/webhooks.py:360-391` still accepts them unauthenticated (S-03).
- `refresh_shopify_token.py:27` still contains the literal client secret (S-04).
- No rotation is evidenced.

So a written, authorised, ordered security plan produced no code change. Whatever the cause, the process can produce a plan and cannot produce a diff — and that same process then declared a build ready.

**10. What must change in the methodology?**
Section 5 below.

---

## 3. Failure table

| Missed issue | Why it was missed | Earlier warning / evidence | Consequence | Prevention |
|---|---|---|---|---|
| **2.2.1 — no genuine Shopify dependency** | Readiness criteria asked "does the integration exist?", never "is it load-bearing?" | Three non-Shopify data/identity doors in code: `auth.ts:151-179`, `validate-session.ts:35-48`, `compliance.ts:662` | Submission paused; escalated to "multiple failures to resolve a core requirement issue" | Provenance trace is a mandatory gate: for each feature, remove Shopify and show the output changes (see §5, G1) |
| Inventory refresh cannot work (`read_apps`) | Scope list never reconciled against the queries issued | `bulk-operations.ts:4-25` vs `shopify.app.toml:8` | Inventory is always manual/seed; the flagship feature has no data | Scope table generated *from* the query inventory, not typed by hand (G2) |
| Client pinned to retired API version | Tests assert the URL instead of asserting behaviour; all transport mocked | `shopify_admin.py:14`; `tests/test_shopify_admin.py:125`, `:3` | Every live Shopify call fails silently in production | Version support is a CI check against Shopify's release calendar, with a test that fails on expiry (G3) |
| Unauthenticated token disclosure | Review covered "is the token stored correctly?", not "who can read it?" | `auth.ts:136-147` | Full merchant Admin API access for anyone who knows a shop domain | Authz matrix per route, reviewed as a list (G4) |
| `?shop=` auth bypass | Session handling reviewed at the OAuth boundary only | `validate-session.ts:29-59` | Cross-tenant read of consent and DSR PII | Same authz matrix; negative test per route (G4) |
| Hardcoded secret not removed after a written plan | Plan produced, code never changed; no tracker closed the loop | `.omo/plans/shopify-credential-exposure-fix.md:26` vs `refresh_shopify_token.py:27` | Credential compromise | Secret scan in CI + each plan item becomes a failing test until fixed (G5) |
| Uninstall/redact retains PII | Deployment checked for webhook *registration*, not webhook *effect* | `routes/webhooks.ts:29-57` (dead); `routers/webhooks.py:604-617` | Privacy-policy breach, reportable | Deletion is verified by query, as a test, before submission (G6) |
| No version control | Not on any checklist | workspace `git ls-files` = 30 unrelated files | Reviewed build unidentifiable; fixes un-diffable; this audit bounded | Release gate: submission tag exists and resolves (G7) |
| Manual domain entry at `/install` | Install flow reviewed for "does OAuth complete?" | `InstallPage.tsx:45-57` | Separate 2.3.1 violation queued for the next reviewer | Requirement matrix is checked line-by-line against docs, not from memory (G8) |
| Standalone SPA shipped alongside the embedded app | Not asked which surface the reviewer loads | `App.tsx:22,55-162` | Reinforces "this is a web app with a Shopify login" | Single entry surface per app type (G9) |
| Zero tests touch a real store | Accepted as normal for unit tests; no integration tier existed | `tests/test_shopify_admin.py:3` | A dead client and a live one are indistinguishable to the suite | One recorded sandbox integration run per release (G10) |

---

## 4. Why "it worked in the demo" was true and irrelevant

The prior review was not lying. The app really did work. The failure is that "works" was evaluated on a state produced by the product's own scaffolding:

```
?shop=demo  ──► demo.myshopify.com shop row ──► seed-demo.ts ──► App rows ──► scan ──► findings ──► score
email login ──► <name>.webapp.local shop row ──► manual /api/apps/custom ──► App rows ──► scan ──► findings
```

Both paths terminate in the same local tables that `compliance-scanner.ts:130` reads. Nothing in the output distinguishes them from a store-connected run — which is exactly the reviewer's point, stated in the opposite direction.

**The demo was the tell, not the cover story.** A pre-submission review that had asked "which of these three doors was used to produce the screenshots?" would have found the 2.2.1 problem before Shopify did.

---

## 5. Preventive controls (each is a gate, not a document)

| ID | Control | Pass condition |
|---|---|---|
| **G1** | Provenance gate | For every advertised feature, a written answer to "if Shopify returned nothing, what would this feature display?" Any answer other than "nothing / an error" is a 2.2.1 risk and blocks submission. |
| **G2** | Scope gate | Table generated from the query inventory: every scope maps to ≥1 call site, every call site maps to a requested scope. Both directions must close. `read_apps` and `write_customers` both fail this today. |
| **G3** | Version gate | CI check against Shopify's supported-version list; build fails when the pinned version is within 90 days of retirement. |
| **G4** | Authorisation matrix gate | Every HTTP route listed with its auth requirement; a route without one must be explicitly marked public with a reason. Generated from the router files, not maintained by hand. |
| **G5** | Plan-to-code gate | Every remediation plan item becomes a failing test (or a lint rule) on the day it is written. A plan with no failing test is a note, not a plan. |
| **G6** | Deletion gate | Uninstall and redact verified by querying every shop-scoped table, in an automated test, before submission. |
| **G7** | Release gate | The exact submitted tree is committed, tagged, and the tag recorded in the submission. No tag, no submission. |
| **G8** | Requirement matrix gate | Every line of the current App Store requirements doc is copied into a matrix with a verdict and a file:line. Unchecked lines block submission. |
| **G9** | Surface gate | One reviewer-facing surface per app type. Any additional entry point must be justified in writing. |
| **G10** | Integration gate | One recorded run against a disposable dev store per release, with HAR, logs and DB dumps retained. Unit tests cannot satisfy this gate. |

**The single change with the highest yield:** G1. It costs one afternoon per release and it would have caught this specific rejection, plus F-02, F-03 and F-25, before Shopify saw any of them.

---

## 6. What this analysis does not claim

- It does not claim the prior audit was dishonest or that it fabricated results. The mechanisms it checked are real and largely working.
- It does not identify individuals; the brief forbids attributing responsibility without evidence, and the only artefact that could attribute anything (the prior report) is not on disk.
- It does not claim deployment was inconsistent with the submission. It claims deployment consistency is **unprovable**, because neither tree is in version control and no production access was available.
- The 2024-01 client may or may not be the client that ran in production. Without git, that is unknowable — which is the point of G7.
