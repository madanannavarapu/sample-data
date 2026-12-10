# Adaptive Multi-AI Reasoning and Validation System — Design Proposal

> **Status:** DESIGN ONLY — No files modified, awaiting approval.
> **Inspected:** OpenCode 1.18.10, OmniRoute 3.8.50 (http://localhost:20128/v1 PID 12668), project-local opencode.json (provider omniroute + opencode-go), oh-my-openagent 8 agents/8 categories, AGENTS.md (ponytail), compliance-engine/ project structure, OmniRoute catalog 352 providers / ~1312 models / 38 free pools.
> **Date:** 2026-09-01
> **Principle:** Ponytail — deletion over addition, fewest files, reuse native mechanisms.

---

## 1. Proposed Architecture (Minimal / Native)

```
User prompt
  │
  ▼
[Sisyphus — main orchestrator]  // existing identity
  │
  ├─► Adaptive Gate (skill + hook) ──► LEVEL 0..4
  │
  ├─ L0/L1: Sisyphus direct → verify → DONE
  │
  ├─ L2: Sisyphus (draft) ──► 1× Critic (omniroute cheap) ──► Sisyphus implements → verify → post-review
  │
  ├─ L3: fan-out ──► Analyst-1, Analyst-2 (parallel, isolated) ──► Critics ──► Judge (strong) ──► Sisyphus implements → verify → post-review
  │
  └─ L4: fan-out 3× Analysts + Security Reviewer + Compliance Reviewer ──► Judge ──► Sisyphus implements → tests → independent Verifier → fix loop
```

**Why minimal:** No new app. Reuses:
- **oh-my-openagent** agents/categories (add 5 new agent definitions)
- **One skill** `.opencode/skills/adaptive-orchestration/SKILL.md` (gate + role prompts, sanitization)
- **Provider `omniroute`** already wired — add 2 model aliases (cheap/strong)
- **Hook:** `pre-tool` / `session_start` via oh-my-openagent (currently `disabled_hooks: ["anthropic-context-window-limit-recovery"]` — add `adaptive-gate`, not a daemon)
- **Sisyphus = Implementer authority** — external AIs advise only, never write files.

Fallback if hooks unstable: explicit skill invocation `/adaptive "Add overdue alerts..."` — same logic, zero infra.

---

## 2. Complexity-Classification Mechanism

**Risk-weighted score 0–100, deterministic, 0 deps.** Function `classify(prompt, repoContext)` in skill, ~5ms, no LLM for L0/L1.

Inputs auto-gathered by `explore` (2s):
- `files_affected` (git diff --stat, rg count), `services_affected` (backend/, frontend/, compliance-engine/)
- `db/schema` (migrate.py, models.py, Alembic, schema.sql)
- `apiImpact` (routers/, openapi)
- `auth/compliance/PII` (regex `PII|consent|DSR|DPDP|GDPR|payment|auth|audit|scoring` → +40)
- `blastRadius` (production, customer data, migration, irreversible)
- `reversibility`

Thresholds (overrideable via frontmatter):
- 0–14 L0 Trivial, 15–34 L1 Easy, 35–59 L2 Medium, 60–79 L3 Complex, 80+ L4 Critical
- **Hard rule:** `security|PII|compliance|payment` → min L4 even if 1 line. `ponytail:` comment ceiling.

LLM judge only for ambiguous 30–45 band (1 cheap call).

---

## 3. How OpenCode Will Invoke External AIs

Through OmniRoute, not direct SDKs.

New entries in `oh-my-openagent.json`:
```json
"agents": {
  "analyst":       { "model": "omniroute/auto", "variant": "default" },
  "critic":        { "model": "omniroute/auto", "variant": "default" },
  "judge":         { "model": "omniroute/gemini-3.6-flash", "variant": "high" },
  "sec-reviewer":  { "model": "omniroute/gemini-3.6-flash", "variant": "high" },
  "verifier":      { "model": "omniroute/auto", "variant": "default" }
}
```
Categories `quick`/`unspecified-low` → `auto` (cheap/free), `ultrabrain`/`deep` → strong.

Invocation = `task(category="deep", prompt="ANALYST: ...")` — Sisyphus fans out 2–3 parallel (`run_in_background=true`), collects via `background_output`, then `task(task_id="ses_...")` for judge. No new HTTP client — already via `provider.omniroute.options.baseURL`.

**Tool support note:** Free `big-pickle` via OmniRoute supports tools (verified: file-create via bash succeeded, 2 `tool_use` steps). `gemini/gemini-3.6-flash` failed with `Unknown name "prefixItems"` on OpenCode tool schemas (2020-12 `prefixItems` not in Gemini). Fix: 10-line JSON schema sanitizer (strip `prefixItems`/`unevaluatedProperties`) for gemini; fallback to big-pickle for tool-heavy roles. Skill contains sanitizer.

---

## 4. How OmniRoute Will Be Used

**Live catalog (2026-09-01):**
- 352 providers, ~1312 models, 38 free pools, ~1.51B free tokens/mo
- Configured now: `providers: []` (gemini removed for stability), free fallback `opencode/big-pickle` via `auto` works (POST /v1/chat/completions → 200 in 4–5s)
- Dashboard: http://localhost:20128/ (307 → dashboard, HTML ok) + /v1 (401 without key, 200 with dummy `Bearer local-dev-dummy-not-required` — REQUIRE_API_KEY=false anonymous fallback)

Strategy:
- Keep REQUIRE_API_KEY=false for DEV, dummy key `local-dev-dummy-not-required` in opencode.json (verified).
- Cheap tier: `omniroute/auto` → free `big-pickle` → analyst/critic/verifier
- Strong tier: re-add gemini as `gemini/gemini-3.6-flash` (or cerebras/groq if Gemini bug persists) with GOOGLE_API_KEY via `omniroute providers add gemini --credential-env GOOGLE_API_KEY` — isolated to judge/sec-reviewer only, not auto's 61-model combo (which caused 27-model sequential failure → 30s timeout). Fix: explicit combo `adaptive-strong` cost-optimized or direct `gemini/gemini-3.6-flash` model in opencode.json.
- Ops: `omniroute doctor` 9 ok, `omniroute serve --daemon` remains.

---

## 5. Model Roles

| Role | Model | Why |
|------|-------|-----|
| Analyst (L3) | `omniroute/auto` → big-pickle (cheap) + `opencode/big-pickle` explicit | Isolated understanding, free |
| Architect | `analyst` prompt variant | Design solution |
| Critic | `auto` (cheap) | Find weaknesses, failure cases |
| Security Reviewer | `gemini-3.6-flash` (strong) | OWASP ASVS checklist |
| Compliance Reviewer | `gemini-3.6-flash` (strong) | DPDP/GDPR |
| Judge | `gemini-3.6-flash` (strong) | Compare proposals, select strongest |
| Implementer | Sisyphus (OpenCode) | Only writer |
| Verifier | `auto` (cheap) | Inspect diff + tests |

Only roles necessary per level (see workflows).

---

## 6. Cost Control

| Level | Calls | Strong? | Tokens | Cost (free tier) |
|-------|-------|---------|--------|------------------|
| L0 Trivial | 1 (Sisyphus) | no | ~60K +0.5K | $0 (big-pickle) |
| L1 Easy | 1 + test-loop | no | ~60K×1.2 | $0 |
| L2 Medium | 1 +1 Critic +1 Verifier =3 | no | ~180K | $0 |
| L3 Complex | 2–3 Analyst +2 Critic +1 Judge +1 Verifier =6–7 | 1 strong | ~440K | $0 + ~$0.02 |
| L4 Critical | 3 Analyst +2 Critic +1 Judge +2 Specialist +1 Verifier +1 fix +1 re-verify ≈11 | 3 strong | ~940K | ~$0.06 + free |

Tokens per OpenCode trace: ~60K in (system+tools+cache 7K cached) +0.5–1K out (verified traces 63848 in, 23 out). Cheap tier 100% free via big-pickle; strong only for judge (L3/L4). Matches “minimum necessary AI usage.”

---

## 7. Conflict Handling

If all models agree → proceed efficiently.

If disagree → Sisyphus does not majority-vote. Judge prompt:
```
Identify: which assumptions differ, which evidence supports each, which solution has lower risk / simpler / easier maintain / safer.
If uncertainty high → request targeted analysis rather than implement.
```
Judge must cite evidence (file:line) and name `assumptions differing`. Uncertainty > threshold → one more `ANALYST` with narrow question, not blind implement.

---

## 8. Implementation

After reasoning: OpenCode is authority.

1. Understand selected solution (judge output)
2. Inspect repo (explore, read)
3. Implement (minimal diff, ponytail ladder)
4. Run tests (pytest / npm test)
5. Inspect diff
6. Check regressions (lsp_diagnostics)

External AIs never `write` files — they return markdown advice, Sisyphus translates to edits.

---

## 9. Post-Implementation Review

For L2+:
- Collect `git diff --stat`, `git diff`, changed files, test output, original requirement, selected architecture
- `task(verifier, model=auto, prompt="Does diff satisfy requirement? Check bugs/missing req/regressions/security/complexity. Reply PASS/PASS WITH FINDINGS/BLOCK + 3 fixes")`
- If BLOCK/FINDINGS → fix → re-test → re-verify (max 1 retry L2, 2 for L4)

User sees condensed result, not raw transcripts.

---

## 10. Sensitive Data

Before any OmniRoute call, skill redactor (<50 lines, no dep):
- Secrets: `sk-`, `AKIA`, `ghp_`, `AIza`, `-----BEGIN`, `Bearer ` → `***REDACTED***`
- PII: `\b\d{10,16}\b`, Aadhaar/PAN-like, customer emails in docs
- Paths: `*.env`, `storage.sqlite`, `creds/`

File-level: only relevance-filtered slices (diff +2 neighboring functions), not whole repo.

L4 compliance topics never go to free/web-cookie providers (pollinations, g4f); only gemini/cerebras with contract or local `opencode-go` via OPENCODE_API_KEY. Allow-list in skill.

If sanitization removes >30% or compliance tags present → prompt `External review would send <X lines> to <provider>. Proceed? [y/N]` → if no, fallback local-only + warn `External review skipped for data-safety`.

---

## 11. Do Not Create Giant System

Inspected: OpenCode already has agents, categories, skills, hooks, MCP, plugins. Project already has `AGENTS.md`, `.opencode/plugins/opencode-context-cache`, 5 subprojects.

Simplest native mechanism is:
- **One skill** `adaptive-orchestration/SKILL.md` (≈120 lines) + optional `sanitize.mjs` (40 lines)
- **oh-my-openagent.json** add 5 agents + hook
- **opencode.json** add 2 model aliases (cheap/strong)

No new app, no new deps, no Docker, no duplicate.

---

## 12. Human Control

System may auto: analyze, ask reviewers, compare, test, validate.

Must NOT auto (requires explicit approval prompt):
- deploy production, delete important data, rotate credentials, modify production secrets, perform irreversible migrations, make destructive changes

Gate checks keywords `production, migration, delete, rotate` → `Ask for approval` before `rm -rf`, `migrate.py`, prod deploy.

---

## 13. Final User Experience

**Trivial:** `"rename offset to delay in sensor.py"`
→ `DONE — Renamed 1 file, 1 reference. No external review needed.`

**Medium:** `"Fix overdue alerts in DSR service — add cron that emails after 72h"` (3 files, 1 service, risk 42 → L2)
→ `DECISION — Used cron vs queue (critic: queue more reliable but cron sufficient for 72h, chosen cron for simplicity)… IMPLEMENTATION — 3 files, VALIDATION — tests 12 pass, external review: no issues`

**Complex:** `"New carbon-emissions aggregation service (3 services, new API, DB schema)"` (15 files, risk 71 → L3)
→ 2× Analyst isolated (event-driven vs batch ETL) → 2× Critic → Judge (gemini-3.6-flash) `Selects batch ETL — lower ops risk, simpler, idempotency` → implement → tests → verifier `PASS WITH FINDINGS — missing idempotency key` → fix
→ User sees condensed `DECISION | IMPLEMENTATION (15 files) | VALIDATION (34 pass, 1 fix)` — not 5 raw transcripts

**Compliance/Security (L4):** `"Change consent storage for DPDP PII and DSR audit"` (small diff but level 4)
→ 3× Analyst isolated → Critics → Security Reviewer (OWASP ASVS) `flags missing encryption` → Compliance Reviewer (DPDP) `flags retention 30d vs 90d` → Judge `picks Analyst-2 + sec fixes` → implement → tests → Verifier `BLOCK — audit trail missing actor_id` → fix → re-verify → PASS
→ Data safety: PII sanitized to `schema + consent enum`, not raw rows; if leak risk, `External review skipped`.

No dump of AI conversations — skill summarizes to DECISION/IMPLEMENTATION/VALIDATION/FINAL.

---

## 14. Design First — 12 Subsections Included

This doc itself is the design artifact.

### 14.1 Exact Files/Config That Would Change
- `opencode.json` — add `provider.omniroute.models` for `auto`/`opencode/big-pickle`/`gemini-3.6-flash`, `model: omniroute/auto` (already present)
- `oh-my-openagent.json` — add 5 agents (`analyst`, `critic`, `judge`, `sec-reviewer`, `verifier`) + hook `adaptive-gate`
- `.opencode/skills/adaptive-orchestration/SKILL.md` — new (≈120 lines)
- Optional `.opencode/skills/adaptive-orchestration/sanitize.mjs` (40 lines)
- `.omo/plans/adaptive-orchestration-2026-09-01.md` — this file

Would NOT change: `opencode-go` provider, `mcp`, `plugins`, `AGENTS.md`, DB, prod secrets.

### 14.2 New Components
- SKILL.md + sanitize.mjs (see above) — no brain app, `task()` fan-out is orchestrator.

### 14.3 Reversibility
- Backups exist: `opencode.json.backup-omniroute-2026-09-01` (project + global) — revert `Copy-Item backup → opencode.json`
- Feature flag `ADAPTIVE_ORCHESTRATION_ENABLED=false` → Sisyphus bypasses gate
- Hook `disabled_hooks` → remove entry → inert
- OmniRoute revert: `omniroute stop` + `npm uninstall -g omniroute`
- Delete test artifact `omniroute_test_harmless.txt`

### 14.4 Estimated AI Calls/Tokens
See table in §6 and §13.

### 14.5 Potential Failure Modes
- Over-classification → tuned thresholds 60/80, log every gate, weekly review
- Under-classification (L4→L0) → hard PII/compliance regex floor L4
- OmniRoute down → 2s probe, fallback local-only + warn
- Tool schema incompatibility (`prefixItems` → gemini 400) → sanitizer + fallback to big-pickle
- Cost runaway (61-model auto → 30s) → explicit allow-list, max 2 retries/level
- Data leakage → sanitizer + allow-list + human approval L4
- Stuck verification loop → max 1 retry L2, 2 for L4
- Long context blow-up → diff truncate 400 lines + neighbors
- Irreversible action → approval gate

---

**Awaiting approval to implement.** On approval, will:
1. Create SKILL.md + sanitizer,
2. Patch oh-my-openagent.json with 5 agents,
3. Ensure opencode.json has cheap/strong models,
4. Add hook adaptive-gate,
5. Re-test 4 levels and show diff — no prod code touched without go-ahead.
