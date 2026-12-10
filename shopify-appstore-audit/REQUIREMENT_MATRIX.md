# REQUIREMENT MATRIX — NiaDat Compliance Engine

**Source of truth:** https://shopify.dev/docs/apps/launch/shopify-app-store/app-store-requirements (fetched 2026-11-03), plus the protected-customer-data and API-versioning docs where cited.
**Rule applied:** a requirement is PASS only where the code demonstrably satisfies it. Imports, headers and configuration alone are not proof.

Verdict key: **PASS** / **FAIL** / **PARTIAL** / **UNVERIFIED** / **N/A**

---

## Section 1 — Policy

| # | Requirement (official text, abridged) | Implementation evidence | Verdict |
|---|---|---|---|
| 1.1.1 | "Your embedded app must function properly without relying on third-party cookies or local storage, including when accessed in incognito mode." | Server auth is not session-token based. `middleware/validate-session.ts:7-27` tries `JWT_SECRET` only; App Bridge session tokens verify **only** in `routes/auth.ts:212-228` for `/api/auth/me`. All other routes fall through to `req.query.shop` (`validate-session.ts:30`). Client stores JWT in `localStorage` (`api/shopify.ts:7-9`). | **FAIL** |
| 1.1.4 | "Your app and app listing should only include factual information. Apps that falsify data to deceive merchants…" | DSR notify/anonymize/complete log and set timestamps without performing the action (`dsr-service.ts:79-105`). Compliance score is driven by defaults and record counts (`dashboard-service.ts:38-54`). | **FAIL** |
| 1.1.12 | "Your app must not require a desktop app to function." | Web-only. | PASS |

## Section 2 — Functionality

| # | Requirement | Implementation evidence | Verdict |
|---|---|---|---|
| 2.1.1 / 2.1.2 | Free from critical and minor errors during review | Webhook HMAC path is broken (`routes/webhooks.ts:9` re-serialises a Buffer); `appInstallations` refresh errors; `dsr-service` mislabels data. Cannot assert clean. | **UNVERIFIED (leaning FAIL)** |
| 2.1.3 | Operational through a UI; no web errors | UI exists (`App.tsx`, Polaris). Multiple API endpoints return 500 on normal actions (e.g. `consent-service.ts:111-124` writes purpose ID into `email`). | **PARTIAL** |
| 2.1.4 | "If your app synchronizes data with Shopify… accurate and correct transfer" | Consent and inventory do not synchronise with Shopify at all. Where sync exists (`webhooks.py:420-470`) it targets a retired API version and one hardcoded org. | **FAIL** |
| **2.2.1** | **"Your app must be configured to use Shopify's API… Apps that don't use or need any Shopify APIs are not permitted."** | Orchestrator: all findings from local DB (`compliance-scanner.ts:126-133`); only API call is `appInstallations` (`bulk-operations.ts:4-25`), which requires ungranted `read_apps`. Python: client exists but pinned to retired `2024-01` (`shopify_admin.py:14`), so every call fails. Non-Shopify entry points exist (`auth.ts:151-179`). | **FAIL — the pause reason** |
| 2.2.2 | Consistent embedded experience; off-platform features integrated in Admin | Standalone SPA (`LandingPage`, `AuthPage`, `/install`) coexists with the embedded route. `App.tsx:55-162` renders a full non-embedded product. | **FAIL** |
| 2.2.3 | Latest App Bridge via `app-bridge.js` before any other script | `frontend/index.html` loads `https://cdn.shopify.com/shopifycloud/app-bridge.js` with `shopify-api-key` meta, before the module script. | **PASS** |
| 2.2.4 | GraphQL Admin API exclusively for new public apps | Python client is GraphQL-only (`shopify_admin.py:62-91`). Orchestrator uses `shopify.clients.Graphql`. No REST calls found. | **PASS (technically), undermined by F-04** |
| 2.2.5–2.2.9 | Admin extensions / Sidekick rules | No admin extensions configured (`shopify.app.toml` declares none). | N/A |

## Section 2.3 — Installation

| # | Requirement | Implementation evidence | Verdict |
|---|---|---|---|
| **2.3.1** | "Your app must not request the manual entry of a myshopify.com URL or a shop's domain during the installation or configuration flow." | `frontend/src/components/InstallPage.tsx:45-57` — a `TextField` labelled "Store name", help text "Enter just the store name (e.g. mystore) or full domain", posting to `/auth?shop=`. Route registered at `App.tsx:21`. | **FAIL** |
| 2.3.2 | "Authenticate immediately after install… Merchants should not be able to interact with the UI before OAuth." | `App.tsx:63-66` — `shop=demo` sets `pageState='app'` and renders the full product with no OAuth. `validate-session.ts:35-48` mints `demo-token`. | **FAIL** |
| 2.3.3 | Redirect to app UI after accepting permissions | `auth.ts:129` redirects to `/orchestrator/?shop=…&connected=1`. Present. | PASS |
| 2.3.4 | Immediate OAuth on reinstall | OAuth runs when `shop` is present and `connected` absent (`App.tsx:82-91`). Reinstall path re-enters `/auth`. No explicit reinstall handling but behaviour is acceptable. | PARTIAL |

## Section 3 — Security

| # | Requirement | Implementation evidence | Verdict |
|---|---|---|---|
| 3.1.1 | Valid TLS | nginx terminates TLS 1.2/1.3 with configured certs (`nginx.conf:15-24`). Cert validity not verified from here. | **UNVERIFIED** |
| 3.1.2 | Expiring offline access tokens | `auth.ts:75` sends `expiring: 1`; refresh loop `index.ts:84-128`. Present and correct in shape. | PASS |
| 3.2 | Request only necessary access scopes; may be asked to prove necessity | `write_customers` is requested (`shopify.app.toml:8`, `docker-compose.yml:83`) but **never used to write**. Grep across both repos: the only `customerDelete` is Python (`shopify_admin.py:222-238`) and needs no `write_customers` for the app's own record; the orchestrator never writes customers. `read_orders` is consumed only by a dead client. | **FAIL** |

## Section 4 — Listing

| # | Requirement | Evidence | Verdict |
|---|---|---|---|
| 4.3.3 / 4.3.4 | No unsubstantiated stats or guarantees | Listing copy not accessible from this environment. | **UNVERIFIED** |
| 4.3.8 | Indicate geographic / API-permission requirements | Not accessible. | **UNVERIFIED** |
| 4.4.4 | Screenshots show actual UI | Not accessible. | **UNVERIFIED** |
| 4.5.3 | Demo screencast of onboarding and features | The screencast is reported by Shopify to show the audit working without store data — consistent with F-01/F-02. | **FAIL (in effect)** |
| 4.5.4 / 4.5.5 | Working test credentials, no external auth | `POST /api/auth/register` (`auth.ts:151-179`) can mint a test account with no Shopify connection — but it produces a fabricated shop, which is itself the 2.2.1 problem. | **PARTIAL** |

## Section 5 — Category specific

| # | Requirement | Evidence | Verdict |
|---|---|---|---|
| 5.1.1 | Theme changes only via theme app extensions | No theme write path exists. `theme-cleanup.ts` only reads a JSON blob from the DB. Consent widget is served by the app (`routers/widget.py:199 /js/{org_id}`). | N/A (no theme modification) |
| 5.1.5 | Data collected in Online Store returned to merchant admin | Consent records are stored; no write-back to Shopify metafields. | PARTIAL |

## Cross-cutting platform requirements

| Requirement | Source | Evidence | Verdict |
|---|---|---|---|
| API versions supported for 12 months | https://shopify.dev/docs/api/usage/versioning | `shopify_admin.py:14` pins `2024-01`, >20 months past support. Tests assert this URL (`tests/test_shopify_admin.py:125`). | **FAIL** |
| Protected customer data declaration and approval | https://shopify.dev/docs/apps/launch/protected-customer-data | App requests `read_customers`, stores `email`, `ipAddress`, `userAgent` (`schema.prisma:360-377`), and queries customer `email`/`firstName`/`lastName` (`shopify_admin.py:99-102`). The code comment at `:94-98` states the Partners declaration covers Name + Email only — i.e. IP address and user agent are collected without a matching declaration. | **FAIL / UNVERIFIED approval** |
| Mandatory GDPR webhooks (`customers/data_request`, `customers/redact`, `shop/redact`) | https://shopify.dev/docs/apps/webhooks/configuration/mandatory-webhooks | Declared in `shopify.app.toml:19-29` and implemented in `routers/webhooks.py:517-700`. HMAC enforced (`:511-514`). Implementation is real but incomplete (`F-16`: `webhook_events` not erased). | **PARTIAL** |
| Uninstall data deletion | App Store requirement 3.1 + privacy policy commitment (`main.py:426`) | `shopify.app.toml:52` points `app/uninstalled` at `/webhooks/shopify/uninstall` → compliance-backend. That handler exists. The orchestrator's own handler (`routes/webhooks.ts:29-57`) deletes only `prisma.app` and is never called (wrong URI). Consent, DSR, findings, permissions, evidence remain. | **FAIL** |
| Email/password login not required for review | 2.3.2 | A parallel email/password identity exists (`auth.ts:151-199`) that creates non-Shopify shops. | **FAIL** |

---

## Unresolved gaps requiring Partner Dashboard access

1. Actual granted scopes on the review install (declared vs granted).
2. Whether Protected Customer Data access was approved, and for which fields.
3. Listing copy, screenshots, screencast content and test credentials.
4. Whether the submitted version was the orchestrator, the Python app, or both.
5. Exact submission timestamp / version identifier tied to reference `128517`.

Each is marked **UNVERIFIED**, not assumed.
