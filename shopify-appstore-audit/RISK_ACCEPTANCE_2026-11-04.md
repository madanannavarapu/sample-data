# RISK ACCEPTANCE — 2026-11-04

## Decision

The account owner has reviewed and **declined** the following remediation actions:

| # | Action | Status |
|---|---|---|
| 1 | Enable 2FA on the Cloudflare account | **Declined** |
| 2 | Change the Cloudflare account password | **Declined** |
| 3 | Roll the Global API Key | **Declined** |

Reason given: no functional impact to the project was identified, and the credentials had already been disclosed in a chat transcript.

**Completed before this decision:**
- All seven user-scope API tokens deleted (verified 0 remaining), including two with account-wide `Workers Scripts Write` and one with `SSL and Certificates Write`.

---

## What remains exposed

| Item | State |
|---|---|
| Cloudflare Global API Key `cfk_LIC…6738c` | **Live.** Full control of account `4d7b628f…096b` and zone `2b6e588c…898f`. Disclosed in chat ≥2 times. Legacy keys bypass 2FA regardless of action 1. |
| Cloudflare account password | **Unchanged.** `Cloudflare@2011` — brand-plus-year pattern. Disclosed in chat. |
| Two-factor authentication | **Disabled.** Account is Super Administrator with a single member. |

## Functional impact of the decision

**None.** Verified 2026-11-04:

- `niadat.com` → `104.21.95.65`, `172.67.143.121` (unchanged)
- No file in the repository references `X-Auth-Key`, `X-Auth-Email`, `CLOUDFLARE_API`, `CF_API_TOKEN`
- `compliance-engine/start-dev.bat:25` uses `cloudflared tunnel --url` — an unauthenticated quick tunnel; no credential dependency
- No application, container or deployment step reads the Global API Key

The decision affects account security only, not project operation.

## Evidence base for the risk assessment

| Source | Finding |
|---|---|
| Origin nginx log, 82 days / 246,712 requests | No account-level abuse observed |
| Cloudflare account audit log (151 entries, zone lifetime) | No token created, no member added, no firewall/ruleset/DNS change by anyone other than the owner |
| User-scope API tokens | 7 found, all dormant since 2026-07-30, all now deleted |

**Probability of misuse: assessed low.** No evidence any third party holds these credentials.
**Impact if misused: high.** DNS control of `niadat.com` permits redirecting merchant traffic, issuing certificates, and reading email routing.

## Consequences acknowledged

1. If the key is used, the owner has no compensating control — no 2FA, no key rotation, single-member account.
2. In any future breach notification (DPDP) or Shopify security review, this record shows a known full-control credential disclosure was assessed and deliberately left in place. That is an aggravating fact, not a mitigating one.
3. This decision does not affect any other remediation track. The unauthenticated-endpoint findings (Problem 1) are independent of credential disclosure (Problem 2) and remain open.

## Review trigger

Re-open this decision if any of the following occurs:
- Any unexpected DNS change, zone settings change, or new token/member appears
- Shopify requests evidence of credential hygiene during resubmission
- Any sign of account access from an unfamiliar IP
- A breach is reported anywhere the transcript may have been stored

---

**Recorded:** 2026-11-04
**Decided by:** account owner
**Documented by:** audit operator (advice given: enable 2FA as the minimum; declined)
