# RESUBMISSION DECISION — NiaDat Compliance Engine

**Decision date:** 2026-11-03
**Decision:** **NO-GO**
**Submission under consideration:** the paused App Store submission, reference `128517`, resubmission window ending **2026-11-06**
**Basis:** findings register of 51 items — 10 CRITICAL, 22 HIGH — of which at least eight are independently fatal to a public App Store submission.

---

## 1. The decision

> **NO-GO. Do not resubmit on 2026-11-06.**

This is not a conditional decision. A CONDITIONAL GO would require that only explicitly acceptable items remain outstanding. Here the central requirement — 2.2.1 — fails structurally, and the code that makes it fail is the product's own architecture, not a defect inside it.

**Why not INSUFFICIENT EVIDENCE.** Insufficient evidence would be correct if the verdict depended on Partner Dashboard data, production logs or a live store. It does not. `compliance-scanner.ts:126-133` reads a local table; `bulk-operations.ts:4-25` calls a root the app has no scope for; `auth.ts:151-179` mints a shop from an email address. Those three reads decide the question. Missing evidence (submitted commit, granted scopes, listing copy, screencast) makes the *surrounding* findings less precise; it does not make this one uncertain.

**Why not GO.** Ten CRITICAL findings; any one would justify rejection.

---

## 2. What the reviewer saw, and why it will be seen again

The pause notice says the app "does not need to connect to Shopify in any way to automate its functionality". This audit can name the three mechanisms that make that true, and they are all still present:

| Mechanism | Code | What a reviewer sees |
|---|---|---|
| Demo session | `App.tsx:63-66`, `validate-session.ts:35-48` | `?shop=demo` renders the full product with a fabricated `demo.myshopify.com` shop and `accessToken: 'demo-token'` |
| Email registration | `auth.ts:151-179` | A login form that creates `<name>.webapp.local` and issues a working JWT |
| Manual inventory | `compliance.ts:662` | A form that lets the merchant type the apps to be audited |

All three terminate in the same local tables the scan reads. Resubmitting without removing all three reproduces the rejection exactly, and the notice's phrase "multiple failures to resolve a core requirement issue" indicates the next one is unlikely to be a pause.

**Additionally:** the second review would surface findings the first did not mention — 2.3.1 (manual domain entry at `/install`), 1.1.1 (JWT in `localStorage`, session tokens unverified), 3.2 (`write_customers` requested and unused), 1.1.4 (simulated DSR actions, arbitrary score), plus a token-disclosure endpoint and an unauthenticated PII endpoint. A reviewer who finds those after a 2.2.1 rejection is not going to treat the next submission generously.

---

## 3. What must be true before any resubmission

Grouped as four gates. All four must close; the first cannot be closed by editing the current architecture.

### Gate 1 — Shopify must be load-bearing (the reason for the pause)

| # | Requirement | Finding |
|---|---|---|
| 1.1 | The compliance assessment consumes data obtained from the Admin API, and its output changes when store data changes | F-01 |
| 1.2 | The inventory is populated from `appInstallations` (with `read_apps` justified in the listing) — or the feature is removed and the listing corrected | F-02 |
| 1.3 | No identity path exists that is not a Shopify OAuth exchange: delete `/api/auth/register`, the `webapp.local` convention, `?shop=demo`, and `AuthPage` | F-03 |
| 1.4 | Manual inventory entry is either removed or clearly separated and excluded from scores | F-28 |
| 1.5 | At least one remediation performs a real Shopify write and is verifiable in the store | F-22 |
| 1.6 | The bundle serves only the embedded surface | F-25 |
| 1.7 | One canonical Shopify integration — not two | F-26 |

**Test that closes Gate 1:** the fresh-store journey reaches step 13 with a real change visible in Shopify admin. Until that happens, nothing else matters.

### Gate 2 — Nothing a reviewer finds in ten minutes

F-14 (2.3.1 manual domain entry) · F-20 (1.1.1 session/storage) · F-21 (3.2 unused scope) · F-17 (arbitrary score) · F-15 (simulated DSR) · F-07 (`?shop=` auth) · F-06 (token disclosure) · F-08 (tokens in query strings) · F-19 (unauthenticated connectors) · F-23 (version drift) · F-24 (manifest/code mismatch).

### Gate 3 — Data protection, because these are reportable, not merely rejectable

F-09 (unauth PII endpoint) · F-10 (unauth SSRF) · F-11 (hardcoded secret) · F-12 (cross-tenant token) · F-13 (single-org collapse) · F-16 (uninstall/redact retain PII) · F-34 (PCD declaration mismatch) · S-14, S-15, S-16, S-17, S-18.

**These are live in production now.** They are not contingent on the submission decision and must be fixed whether or not the App Store path is pursued.

### Gate 4 — Accountability

F-05 (version control) · F-32 (no retained audit artefact) · F-33 (deployment consistency unprovable) · F-27 (tests cannot detect integration failure) · F-29 (`db push` instead of migrations) · F-04 (retired API version).

---

## 4. Prioritised remediation roadmap

Effort figures are estimates for one senior engineer, and are stated so the sequence can be argued with rather than to be relied on.

### Phase 0 — Containment (immediately; 1-2 days; independent of the submission decision)

| # | Action | Closes | Why first |
|---|---|---|---|
| 0.1 | Rotate `SHOPIFY_API_SECRET`; invalidate refresh tokens; purge secret-bearing logs and proxies | F-11, part of F-08 | The credential is compromised; every day of delay widens exposure |
| 0.2 | Delete `GET /auth/token` | F-06 | Live Admin API tokens are readable by anyone who knows a shop domain |
| 0.3 | Delete `routers/debug.py` and its registration | F-09 | Unauthenticated PII endpoint |
| 0.4 | Authenticate `POST /deep-scan/scan`; block private ranges on the **resolved** IP; disable the browser flags | F-10 | Unauthenticated SSRF into a network holding both databases |
| 0.5 | Remove the `?shop=` branch from `validate-session.ts`; verify the session token on every route | F-07, F-20 | Cross-tenant PII read |
| 0.6 | Remove the cross-tenant token fallback in `shopify_admin.py:34-59` | F-12 | Wrong-merchant data is a reportable incident |
| 0.7 | Stop accepting credentials in query strings on `/webhooks/shopify/register-webhooks`; require a service secret | F-08 | Credential injection |

**Note:** 0.5 will break the embedded app until App Bridge session-token verification is wired through. That is correct — the current behaviour is an auth bypass. Ship them together.

### Phase 1 — Establish a baseline (week 1; 3-5 days)

| # | Action | Closes |
|---|---|---|
| 1.1 | Recover both trees from the VPS, `git init`, commit the deployed state, tag it, push. Record the tag. | F-05, F-33 |
| 1.2 | Replace `prisma db push` with committed migrations and `migrate deploy` | F-29 |
| 1.3 | Add CI: secret scan, dependency audit, API-version expiry check, authz matrix generation | F-27, F-11 (recurrence) |
| 1.4 | Retain the audit artefacts (this directory) in the repo | F-32 |

This is not busywork dressed as governance: without 1.1, no reviewer — internal or Shopify — can tell whether the next build is the one that was fixed.

### Phase 2 — The product decision (before any engineering; 1 day)

Two shapes are possible. Choose one before writing code, because they lead to different products.

**Shape A — Shopify-native compliance app.** The App Store is the distribution channel, so the Shopify integration *is* the product. The core loop becomes: install → `appInstallations` + theme + consent queries → persist raw payload → assess → findings that cite the real store record → a remediation that writes to the store → re-scan proves the change. Everything that cannot reach that loop is cut from the listing.

**Shape B — standalone GRC platform with Shopify as a connector.** Withdraw the App Store submission. Keep `compliance-engine` as the product, keep the WooCommerce distribution (`woocommerce-plugin/` already exists and does exactly this), and let Shopify merchants integrate through a **custom app** (merchant-installed, no listing). *This path must be checked against current Shopify policy before relying on it — custom-app distribution rules and protected-data obligations still apply, and were not verified in this audit.*

This audit does not choose for the business. It does say that the current build is neither shape: it is Shape B's product wearing Shape A's listing.

### Phase 3 — Build the load-bearing loop (Shape A only; 3-6 weeks)

| # | Action | Closes |
|---|---|---|
| 3.1 | Implement the inventory ingest against `appInstallations`; add `read_apps` only after writing its listing justification; handle the error state visibly | F-02 |
| 3.2 | Rewrite the scan to consume the persisted payload; delete the local-table read | F-01 |
| 3.3 | Delete every non-Shopify identity path (registration, `?shop=demo`, `webapp.local`) and the standalone routes | F-03, F-25, F-14 |
| 3.4 | Remove or clearly segregate manual inventory; exclude it from scoring | F-28 |
| 3.5 | Implement one real remediation (consent via a theme app extension; DSR erasure against the Admin API) and verify it end-to-end | F-22, F-15 |
| 3.6 | Derive the score from evidence; show "not assessed" when there is none | F-17, F-38 |
| 3.7 | Single Shopify integration; single token store; single uninstall routine with a full purge | F-26, F-16 |
| 3.8 | Align scopes, manifest topics and PCD declaration with what is actually called and stored | F-21, F-24, F-34 |

### Phase 4 — Evidence (2-3 days, after Phase 3)

| # | Action |
|---|---|
| 4.1 | Execute `FRESH_STORE_TEST_PLAN.md` on a disposable dev store; retain HAR, container logs, DB dumps per step |
| 4.2 | Record the screencast against that run, showing store data before and after a change |
| 4.3 | Rebuild the requirement matrix with a file:line per line; no UNVERIFIED except Partner-controlled facts |
| 4.4 | Re-run this audit against the new tree, with the same evidence standard |

### Phase 5 — Submission

Only after Gates 1-4 are closed and Phase 4 evidence exists. At that point the decision becomes CONDITIONAL GO or GO against the evidence, not against intent.

### Sequence summary

```
Phase 0  containment            days 1-2      do now, either shape
Phase 1  baseline + CI          week 1
Phase 2  product decision       1 day         before Phase 3
Phase 3  load-bearing loop      weeks 3-8     Shape A only
Phase 4  evidence               +2-3 days
Phase 5  submit                 earliest ~9-10 weeks from today
```

**2026-11-06 is three days away.** No subset of this roadmap fits in three days. Even Phase 0 alone — which fixes security defects, not the rejection reason — is two days of careful work plus rotation coordination.

---

## 5. What would change this verdict

Not opinions or assurances. These specific artefacts:

| To move to | Required evidence |
|---|---|
| **CONDITIONAL GO** | A fresh-store run in which steps 6-13 of the test plan pass with real Shopify data, a real finding naming a real installed app, and a remediation visible in Shopify admin; plus all Gate 2 items closed with file:line proof. |
| **GO** | The above, plus Gates 3 and 4 closed, plus Partner Dashboard confirmation of granted scopes and PCD approval matching the field inventory, plus the requirement matrix free of FAIL. |
| **Anything at all** | The submitted commit must be identifiable (F-05). Without it, no reviewer — including this one — can confirm that what was fixed is what was reviewed. |

---

## 6. Commercial framing

The engineering decision above is downstream of a commercial one that has not been made explicitly. Stated plainly:

- `compliance-engine` is a general GRC platform: 60+ routers across DPDP, GDPR, CCPA, LGPD, PIPEDA, PDPA, UK GDPR and Australian privacy, plus website scanning, PII scanning, vendor management and lead intelligence. Shopify is one connector among several, and the WooCommerce plugin proves the product was designed to be platform-independent.
- The App Store listing, however, asks a reviewer to judge the whole product by its Shopify integration. Under 2.2.1, a connector is not enough; the integration must carry the product.
- Therefore: **either the Shopify half becomes the product for this listing, or the listing goes away.** Keeping the standalone platform and the App Store listing while the connector stays thin is the exact configuration that has now been rejected twice.

Three viable commercial paths, in order of cost:

1. **Withdraw the listing; sell the platform directly.** Fastest to revenue, no dependency on Shopify review. Shopify merchants integrate via a custom app. Cost: loses App Store discovery.
2. **Rebuild as Shape A and resubmit in ~10 weeks.** Keeps distribution, requires the Phase 3 work and a genuine product decision that the Shopify integration is the core.
3. **Split the product.** A Shopify-specific compliance app that is genuinely native (installed apps, theme, consent, DSR against the store) plus the broader platform sold separately. Most work; cleanest long-term story.

Path 1 is available this week. Paths 2 and 3 are not.

---

## 7. Standing recommendation

1. **Do not submit on 2026-11-06.** Withdraw or let the window lapse; a third rejection on the same record is worse than a pause.
2. **Execute Phase 0 this week regardless of the commercial decision.** Six CRITICAL security findings are live in production; they are not waiting for a product strategy.
3. **Make Phase 2's decision in writing before any Phase 3 code is written.** The most expensive outcome available is another 10 weeks spent making the current architecture pass a review it cannot pass.
4. **Keep this audit directory.** It is the only reproducible artefact in the project's history (F-32) and it should be re-run, not rewritten, after remediation.

---

**Verdict: NO-GO.** The app is not Shopify-native, the architecture does not permit it to become so without the changes above, and the evidence required for any other verdict does not exist.
