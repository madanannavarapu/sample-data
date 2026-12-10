# FEATURE PROVENANCE — NiaDat Compliance Engine

**Method:** every advertised feature traced from UI entry point → API route → service → data source → Shopify call (or absence of one).
**Rule applied:** a feature is Shopify-native only if removing Shopify changes its output. A `shopify` import is not evidence.

Classification: **SHOPIFY_NATIVE** / **SHOPIFY_ENHANCED** / **PLATFORM_INDEPENDENT** / **DEMO_ONLY** / **INCOMPLETE** / **UNVERIFIED**

---

## 0. Topology (establishes what the reviewer actually loads)

`nginx.conf` (shopify-orchestrator/nginx.conf):

| Path | Upstream | Role |
|---|---|---|
| `/orchestrator/` | `shopify-orchestrator:3000` | Embedded app UI + its `/api/*` |
| `/auth` | `shopify-orchestrator:3000` | OAuth + `/auth/token` |
| `/api/` | `compliance-backend:8000` (prefix stripped) | Python platform |
| `/webhooks/` | `compliance-backend:8000` | Shopify webhooks |
| `/` | `compliance-frontend:3000` | Standalone Next.js site |

`shopify.app.toml:4` sets `app_url = "https://niadat.com/orchestrator"`. **The reviewer-facing embedded app is the orchestrator.** Its API base is `/orchestrator`, and its data comes from the `shopify_orchestrator` Postgres database (`docker-compose.yml:72-89`).

---

## 1. Master provenance matrix

| # | Advertised feature | Entry point | Implementation | Data source | Actual Shopify call? | Works without Shopify? | Classification |
|---|---|---|---|---|---|---|---|
| 1 | App inventory / installed-app audit | `AppInventory.tsx`; `GET /api/apps` | `app-graph.ts:77` → `prisma.app.findMany` | Local DB | No | Yes — seed/manual | **DEMO_ONLY** |
| 2 | "Refresh from Shopify" | `api.apps.refresh()`; `POST /api/apps/refresh` | `bulk-operations.ts:4-68` | Would be `appInstallations` | Yes, but **requires ungranted `read_apps`** | Yes (silently no-op) | **INCOMPLETE** |
| 3 | Compliance scan (findings) | `POST /api/compliance/scan` | `compliance-scanner.ts:126-174`; rules at `:19-124` | `prisma.app` + `permissions` + `events` | **No** | Yes, identically | **PLATFORM_INDEPENDENT** |
| 4 | Four-pillar scoring | `POST /api/scoring/score-all` | `scoring-engine.ts:65-140` | Local DB + heuristics | No | Yes | **PLATFORM_INDEPENDENT** |
| 5 | Overall compliance score + trend | `Dashboard.tsx` → `/api/dashboard/score`, `/api/dashboard/score-history` | `dashboard-service.ts:34-64` | Constants + counters | No | Yes | **PLATFORM_INDEPENDENT (and arbitrary — F-17)** |
| 6 | Checklist | `/api/dashboard/checklist` | `dashboard-service.ts:66-111` | Hardcoded 15 items (`:66-72`) | No | Yes | **PLATFORM_INDEPENDENT** |
| 7 | API-version compliance | `/api/version-compliance` | `compliance.ts:100-128` | `shop.apiVersion` column, default `"2024-10"` | No | Yes — and always reports compliant | **DEMO_ONLY** |
| 8 | Performance / PageSpeed | `/api/performance/pagespeed` | `performance-scoring.ts` | Google PageSpeed API on store URL | No Admin API; public URL only | Yes | **PLATFORM_INDEPENDENT** |
| 9 | Theme asset cleanup | `ThemeCleanup.tsx`; `/api/theme-cleanup*` | `theme-cleanup.ts:14-64` | `app.themeAssets` JSON blob | **No** — client imported, never used; `:41` `isPresent: true // We'd need theme API access` | Yes | **INCOMPLETE** |
| 10 | App ownership / review cadence | `OwnershipTracker.tsx` | `ownership-tracking.ts` | Local DB | No | Yes | **PLATFORM_INDEPENDENT** |
| 11 | Data-conflict detection | `DataConflicts.tsx` | `data-reconciliation.ts` | Local DB comparisons | No | Yes | **PLATFORM_INDEPENDENT** |
| 12 | Remediation roadmap / approvals | `RemediationRoadmap.tsx` | `remediation.ts` | Local DB status changes | No | Yes | **PLATFORM_INDEPENDENT** |
| 13 | Recommendations / AI agents | `RecommendationsView.tsx` | `recommendation-agent.ts`, `ai-agent.ts` | Local DB + OpenAI | No | Yes | **PLATFORM_INDEPENDENT** |
| 14 | Evidence store / audit report | `/api/evidence*` | `compliance-evidence.ts` | Local DB (+ Supabase storage for uploads) | No | Yes | **PLATFORM_INDEPENDENT** |
| 15 | Consent purposes + records | `ConsentManager.tsx` | `consent-service.ts:1-134` | Local DB only | **No** | Yes | **PLATFORM_INDEPENDENT** |
| 16 | Consent widget on storefront | `getWidgetConfig` | `consent-service.ts:126-130` | Local template | No script-injection path, no metafield write | Yes | **INCOMPLETE** |
| 17 | DSR lifecycle | `DsrManager.tsx` | `dsr-service.ts:1-159` | Local DB | No | Yes | **PLATFORM_INDEPENDENT** |
| 18 | DSR anonymisation (erasure) | `POST /api/dsr/:id/anonymize` | `dsr-service.ts:79-85` — `console.log` + timestamp | None | **No** | Yes — and never erases anything | **DEMO_ONLY** |
| 19 | DSR customer notification | `POST /api/dsr/:id/notify` | `dsr-service.ts:87-91`, `:99-105` — log + `notifiedAt` | None | No | Yes — no email is sent | **DEMO_ONLY** |
| 20 | DSR templates | `/api/dsr/templates*` | `dsr-service.ts:125-159` | Local DB, 6 hardcoded bodies | No | Yes | **PLATFORM_INDEPENDENT** |
| 21 | Incident response | `IncidentResponse.tsx` | `incident-response.ts` | Local DB | No | Yes | **PLATFORM_INDEPENDENT** |
| 22 | Vendor negotiation | `VendorNegotiations.tsx` | `vendor-negotiation.ts` | Local DB + OpenAI draft | No | Yes | **PLATFORM_INDEPENDENT** |
| 23 | Multi-tenant policies | `TenantSettings.tsx` | `multi-tenant.ts` | Local DB | No | Yes | **PLATFORM_INDEPENDENT** |
| 24 | AgentOps tracing | `AgentOpsDashboard.tsx` | `agent-ops.ts` | Local DB | No | Yes | **PLATFORM_INDEPENDENT** |
| 25 | Chain-of-prompts audit | `ChainAuditRunner.tsx` | `chain-of-prompts.ts` | Local DB + OpenAI | No | Yes | **PLATFORM_INDEPENDENT** |
| 26 | Query assistant | `QueryAssistant.tsx` | `query-router.ts` | Cache + local DB | No | Yes | **PLATFORM_INDEPENDENT** |
| 27 | Platform status | `PlatformStatusCard.tsx` | `dashboard-service.ts:165-178` | `shop` row existence | No | Reports "connected" from a DB row | **DEMO_ONLY** |
| 28 | GDPR data request webhook | `/webhooks/shopify/gdpr-data-request` | `webhooks.py:517-573` | Shopify customer + local tables | Yes — **retired 2024-01** | Yes (returns empties) | **INCOMPLETE** |
| 29 | GDPR redact webhook | `/webhooks/shopify/gdpr-redact` | `webhooks.py:576-633` | `customerDelete` + local anonymisation | Yes — **retired version** | Partially | **INCOMPLETE** |
| 30 | Mandatory uninstall webhook | `/webhooks/shopify/uninstall` | `webhooks.py:636+` | Local DB | No | — | **PARTIAL (F-16)** |
| 31 | Webhook self-registration | `/webhooks/shopify/register-webhooks` | `webhooks.py:360-417`; `shopify_admin.py:258-307` | Shopify `webhookSubscriptionCreate` | Yes — **retired version, unauthenticated** | — | **INCOMPLETE + F-08** |
| 32 | Customer/order sync | `POST /webhooks/shopify/sync` | `webhooks.py:420-470` | `list_customers` / `list_orders` | Yes — **retired version, unauthenticated** | — | **INCOMPLETE + F-08** |
| 33 | Public website privacy scan | `public_scan.py` (6 routes) | `services/website_scraper.py`, `deep_scanner.py` | Target website HTML | No | Yes, by design | **PLATFORM_INDEPENDENT** |
| 34 | Deep browser scan | `POST /deep-scan/scan` | `deep_scanner.py`, `browser_fallback.py` | Playwright on arbitrary URL | No | Yes | **PLATFORM_INDEPENDENT (unauthenticated — F-10)** |
| 35 | PII scan | `pii_scan.py` | Presidio in-memory | Uploaded/derived text | No | Yes | **PLATFORM_INDEPENDENT** |
| 36 | Regulation validators (DPDP/GDPR/CCPA/LGPD/PIPEDA/PDPA/UK/AU) | 8–14 routes each | `routers/*_validation.py` | Questionnaires + control library | No | Yes | **PLATFORM_INDEPENDENT** |
| 37 | Connector config management | `connectors.py` | `connector_configs` table | Local DB | No | Yes | **PLATFORM_INDEPENDENT (unauthenticated — F-19)** |

**Tally:** 1 Shopify-native feature. 0 working Shopify-native features.

---

## 2. The required end-to-end trace, executed for the flagship journey

The brief asks for: OAuth → authenticated shop identity → Admin API → real store data → normalisation → persistence → assessment → findings → evidence → remediation → independent verification.

| Step | Code | Result |
|---|---|---|
| OAuth | `routes/auth.ts:14-134` | **Works** (HMAC + state cookie + `expiring:1`). Token stored in `Shop.accessToken`. |
| Authenticated shop identity | `middleware/validate-session.ts:35-59` | **Broken.** Accepts `?shop=` with no token proof. |
| Admin API call | `bulk-operations.ts:32` | **Fails** — `appInstallations` needs `read_apps`. |
| Real store data | — | **Never arrives.** |
| Normalisation | `app-graph.ts:25-75` (`ingestAppInstallations`) | Correct shape, never invoked with real payloads (only from `bulk-operations.ts:144-145`, after the failing call). |
| Persistence | `prisma.app.upsert` | Only via `seed-demo.ts` or `POST /api/apps/custom`. |
| Assessment | `compliance-scanner.ts:126` | Runs, on seed/manual data. |
| Findings | `prisma.complianceFinding.create` | Created; duplicates accumulate (F-18). |
| Evidence | `compliance-evidence.ts` | Local audit rows. |
| Remediation | `remediation.ts` | Status updates only; no Shopify mutation. |
| Independent verification | — | **Impossible.** Nothing to verify against Shopify. |

The chain breaks at step 3 and every step after it is a simulation.

---

## 3. Where the reviewer's screencast almost certainly came from

Three reachable states produce a fully populated, scored, auditable product with no Shopify store:

1. **`/orchestrator/?shop=demo`** — `App.tsx:63-66` sets the app state directly; `validate-session.ts:35-48` creates `demo.myshopify.com` with `accessToken: 'demo-token'`.
2. **Email registration** — `auth.ts:151-179` creates a shop `<name>.webapp.local` with `accessToken: 'web-token'`, returns a JWT, and every `/api/*` route then authorises.
3. **`/install` with a domain typed in** — `InstallPage.tsx:45-57`. If OAuth is abandoned at the consent screen, the app still renders its landing/auth states.

In states 1 and 2 the dashboard, inventory, findings, score, consent, DSR and reports all work. That is the product behaving exactly as built.

---

## 4. Features advertised but not implemented as described

| Claim | Reality | Evidence |
|---|---|---|
| "DSR automation" | Status transitions and log lines. No Shopify deletion, no email. | `dsr-service.ts:79-105` |
| "Consent management" tied to the store | Local record store. No Customer Privacy API, no metafields, no script injection. | `consent-service.ts` (entire file) |
| "Theme cleanup verification" | Reads a JSON blob and marks assets present. | `theme-cleanup.ts:19-53` |
| "Installed app inventory" | Manual/seed data. | `compliance.ts:662`; `seed-demo.ts` |
| "Compliance monitoring" | Rule engine over locally-entered apps. | `compliance-scanner.ts:19-124` |
| "Audit trail and evidence collection" | Local `ComplianceEvidence` rows, no external anchor. | `compliance-evidence.ts` |

---

## 5. Verdict

The product is a **PLATFORM_INDEPENDENT GRC dashboard with a Shopify-shaped coat of paint**. The coat is a functioning OAuth handshake, correct embedded headers, an App Bridge script tag, and one broken bulk query.

This is precisely the condition Requirement 2.2.1 exists to reject, and it is why the reviewer's screencast could demonstrate a working audit with no store data.
