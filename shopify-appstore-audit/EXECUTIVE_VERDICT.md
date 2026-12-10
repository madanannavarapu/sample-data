# EXECUTIVE VERDICT — NiaDat Compliance Engine (Shopify App Store)

**Audit date:** 2026-11-03
**Auditor scope:** independent, read-only forensic audit of the three repositories and the production topology
**App under review:** NiaDat Compliance Engine — Partner reference `128517`, app handle `compliance-engine`, client ID `dfe404fb62677a08df393f0bfc702b21`
**Status at audit:** Paused until 2026-11-06 under Requirement 2.2.1

---

## 1. Overall verdict

**NO-GO.**

The app cannot pass a fresh App Store review in its current architecture, and the 2026-11-06 resubmission window is not reachable with a fix of the kind the pause notice implies. This is not a bug-fix situation. It is a product-shape problem that Shopify has now flagged twice ("multiple failures to resolve a core requirement issue").

The reviewer's sentence — *"the app does not need to connect to Shopify in any way to automate its functionality"* — is **factually correct** about the submitted build, and this audit can point to the exact code that makes it true.

## 2. The five facts that decide this

**F-01 — The compliance engine never reads Shopify.**
`shopify-orchestrator/server/services/compliance-scanner.ts:126-133` builds every finding from `prisma.app.findMany(...)`. In the entire orchestrator backend, actual Admin API calls (`shopify.clients.*`) exist in exactly **one file, two call sites**: `bulk-operations.ts:32` and `:75`. Thirty-odd services read local Postgres tables only. A compliance scan of a store with zero Shopify connection is indistinguishable from one with a live connection.

**F-02 — The one Shopify call that would create the inventory cannot succeed.**
`bulk-operations.ts:4-25` queries the `appInstallations` GraphQL root. That root requires the protected `read_apps` scope, which is not requested anywhere (`shopify.app.toml:8`, `config.ts:10`, `docker-compose.yml:83` all list `read_customers,write_customers,read_orders`). The inventory is therefore populated by hand through `POST /api/apps/custom` (`compliance.ts:662`) — or, on the demo shop only, by `seed-demo.ts`, which refuses to run unless a `demo.myshopify.com` row exists (`seed-demo.ts:13-14`). A reviewer following the demo path sees a populated, scored app inventory that never came from Shopify.

**F-03 — There is a first-class "use this without Shopify" path.**
`routes/auth.ts:151-179` lets anyone register with email and password. The handler fabricates `Shop { accessToken: 'web-token', myshopifyDomain: '<name>.webapp.local' }` and issues a JWT that satisfies `validateSession`. There is also `validate-session.ts:35-48`, which mints a session for `?shop=demo`, and `App.tsx:63-66`, which routes `shop=demo` straight into the full UI. Three independent doors into the product with no Shopify store attached.

**F-04 — The only live Shopify integration is dead on arrival.**
`compliance-engine/backend/services/shopify_admin.py:14` pins `SHOPIFY_API_VERSION = "2024-01"`. Shopify supports each stable version for twelve months; 2024-01 fell out of support in early 2025. Every customer read, order read, webhook registration and GDPR `customerDelete` issued by this client in November 2026 fails. The failure is swallowed (`_graphql` returns `None`, callers return `[]`/`False`), so the app presents an empty or unchanged state rather than an error.

**F-05 — The submitted code is not in version control.**
`git log` in the workspace resolves to a Vedic astrology repository (`origin: madanannavarapu/vedic-astrology`). `git ls-files` tracks 30 files; **zero** files from `compliance-engine/`, `shopify-orchestrator/` or `woocommerce-plugin/`. There is no nested `.git` in any of them. The submitted commit, the reviewed build and the deployed build cannot be established. Every subsequent consistency claim in this audit is therefore bounded by that limit.

## 3. Is the product genuinely Shopify-native?

**No.**

| Layer | Shopify dependency | Evidence |
|---|---|---|
| App inventory / audit / scoring | None | `compliance-scanner.ts`, `scoring-engine.ts`, `dashboard-service.ts` |
| Theme cleanup | None (client imported, never called) | `theme-cleanup.ts:1-2,41` |
| Consent | None (local records only) | `consent-service.ts` (134 lines, no Shopify call) |
| DSR | Nominal only, and broken | `dsr-service.ts`; `shopify_admin.py` on a retired API version |
| Remediation | None (DB status changes) | `remediation.ts` |
| Dashboard score | Derived from local counters and DB defaults | `dashboard-service.ts:38-54` |

Without the one broken bulk query, the Shopify role in this build is: OAuth once, store a token, then ignore it.

## 4. Does the architecture *permit* a compliant version?

Qualified yes — but not this one, and not in three days.

The plumbing that a compliant app needs is partly present: correct `frame-ancestors` header (`index.ts:21-27`), App Bridge CDN script in the correct position (`frontend/index.html`), `expiring: 1` offline tokens (`auth.ts:75`), GraphQL-only client on the Python side, mandatory GDPR endpoints, HMAC verification on webhooks. That is real groundwork.

It is undermined by choices that cannot be patched cosmetically: a second, parallel non-Shopify identity system; a UI load path that authenticates with `?shop=`; a data model in which the "compliance score" is a function of local defaults; and a customer-data surface that is declared but not implemented.

## 5. Most serious findings

Full detail in `FINDINGS_REGISTER.md`.

| ID | Severity | Finding |
|---|---|---|
| F-01 | CRITICAL | Core scan independent of Shopify (2.2.1) |
| F-04 | CRITICAL | Admin API pinned to retired version 2024-01 |
| F-05 | CRITICAL | Both Shopify repositories outside version control |
| F-06 | CRITICAL | `GET /auth/token` returns live access + refresh tokens unauthenticated |
| F-07 | CRITICAL | `?shop=` query parameter bypasses authentication for every `/api/*` route |
| F-08 | CRITICAL | Shopify credentials transmitted in query strings; receiver accepts arbitrary shop+token unauthenticated |
| F-09 | CRITICAL | Unauthenticated `GET /debug/state` returns consent and DSR personal data |
| F-10 | CRITICAL | Unauthenticated SSRF via `POST /deep-scan/scan`; no URL guard exists in the repo |
| F-11 | CRITICAL | Live Shopify client secret and DB password hardcoded in source |
| F-02 | HIGH | Inventory refresh requires ungranted `read_apps`; never returns data |
| F-03 | HIGH | Email/password registration fabricates a Shop and JWT |
| F-12 | CRITICAL | Cross-tenant token fallback returns another shop's token |
| F-13 | HIGH | Entire Shopify integration writes to one hardcoded org UUID |
| F-14 | HIGH | Manual myshopify domain entry at `/install` violates 2.3.1 |
| F-15 | HIGH | DSR anonymize/complete/notify are simulated |

## 6. Second review outcome if resubmitted unchanged

The pause notice says "multiple failures to resolve a core requirement issue". That phrase indicates escalation, not routine rejection. Resubmitting the same build introduces new, independently disqualifying findings that this audit can enumerate:

- 2.3.1 — manual store-domain entry at `/install`.
- 1.1.1 — session tokens not verified server-side; JWT in `localStorage`.
- 3.2 — `write_customers` requested, never used.
- 2.1.3 / 4.3.3 — DSR features that report completion while doing nothing.
- 3.1 / data protection — hardcoded secret, token in query string, unauthenticated PII endpoint.

A rejection on any one of these would consume the remaining goodwill on this app record.

## 7. Recommendation

**Do not submit on 2026-11-06.** See `RESUBMISSION_DECISION.md` for the decision and the remediation sequence.

The commercial question should be settled before any engineering starts: this product is a general GRC platform (`compliance-engine` exposes 60+ routers covering DPDP, GDPR, CCPA, LGPD, PIPEDA, PDPA, UK GDPR, AU privacy, website scanning, PII scanning, vendor management, lead intelligence) with Shopify as one connector among many. If the standalone platform is the business, App Store distribution forces the Shopify half to carry the product. If App Store distribution is the objective, the Shopify half must be rebuilt as the product.

---

### Evidence limitations

- No Partner Dashboard access in this session; submission status, listing copy, screenshots, screencast and "Installed app scopes" are **UNVERIFIED**.
- No production host access; live behaviour inferred from source + `nginx.conf` + `docker-compose.yml`.
- No Shopify store available; the fresh-store journey was **not executed** (`FRESH_STORE_TEST_PLAN.md`).
- Repositories are untracked, so "submitted commit" cannot be recovered (F-05).
- Secret values were observed in files but are **withheld** from every report; only locations are cited.
- **Correction added post-audit (2026-11-03):** `docker-compose.yml:98-99` mounts `./nginx/nginx.conf`, but no `nginx/` directory exists in that tree, so the repo compose is not the production compose. The routing table in `FEATURE_PROVENANCE.md` §0 — and every "reachable at" URL in `SECURITY_AUDIT.md` — is therefore **inferred**. No finding depends on it; the blast radius does (S-26). Two further findings were added in the same pass: S-25 (access logs are not durable and do not record the real client IP, which blocks incident attribution) and S-26. Register totals are now 51.
