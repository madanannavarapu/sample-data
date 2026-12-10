# Adaptive Multi-AI Orchestration

Minimal skill for risk-based AI routing via OmniRoute. Sisyphus is the implementer; external AIs are advisors only.

Triggers: any natural request (`Add X`, `Fix Y`, `Create Z`, `Implement ...`) — classify before coding. Also explicit `/adaptive` or `adaptive:` prefix.

Non-triggers: pure Q&A (`explain X`, `how does Y work` — answer directly, no gate).

## Gate (deterministic, ~5ms, no LLM for L0/L1)

Score 0–100:

```
score = files*8 + services*15 + db*20 + api*12
if /PII|consent|DSR|DPDP|GDPR|payment|auth|audit|scoring|security/i.test(task+diff) score=Math.max(score,80)
if /production|migration|irreversible|delete.*data|rotate.*credential/i.test(task) score=Math.max(score,75)
if /customer data|PII/i.test(task) score+=40
```

- 0–14  L0 TRIVIAL (rename, typo, formatting, 1-line)
- 15–34 L1 EASY (one-file bug, simple function)
- 35–59 L2 MEDIUM (several files, API/DB moderate)
- 60–79 L3 COMPLEX (new service, multi-service, schema architecture)
- 80+   L4 CRITICAL (security, auth, compliance, payments, prod arch, major migration)

Hard floor: security/compliance/PII → min L4 even if 1 line.

Ambiguous 30–45 band → one cheap `auto` call to disambiguate (prompt: `Classify: is this L1 or L2? Files affected? Risk? Answer L1/L2 with one line reason.`).

## Model Selection (OmniRoute http://localhost:20128/v1)

Cheap = `omniroute/auto` → `opencode/big-pickle` (free, verified tool_call true, 128K, 4–5s, $0)
Strong = `omniroute/gemini-3.6-flash` (or `cerebras` if gemini tool bug) — 1M context, reasoning, for judge/security. Re-add via `omniroute providers add gemini --credential-env GOOGLE_API_KEY` when needed; otherwise fallback cheap.

Mapping:
- L0/L1 direct, L2 critic (1st pass), L3 analyst cheap clones → `auto`
- Judge / Security / Compliance → strong (if unavailable, fallback `auto` + warn)

Tool schema sanitizer before gemini: strip `prefixItems`, `unevaluatedProperties`, `unevaluatedItems` (10 lines, in sanitize.mjs). If not stripped, gemini returns 400 `Unknown name "prefixItems"` — verified 2026-09-01.

## Sanitization (before any OmniRoute call)

`sanitize(text)`:
- Secrets: `sk-[A-Za-z0-9]{20,}`, `AKIA[0-9A-Z]{16}`, `ghp_[A-Za-z0-9]{36}`, `AIza[0-9A-Za-z-_]{35}`, `-----BEGIN .* PRIVATE KEY-----`, `Bearer [A-Za-z0-9\-_\.]{20,}` → `***REDACTED***`
- PII: emails, `\b\d{10,16}\b`, Aadhaar/PAN-like → `***PII***`
- Paths: `.env*`, `storage.sqlite`, `creds/` → omitted
- Scope: only send diff + 2 neighboring functions (≤400 lines), not whole repo.
- L4 compliance topics never to free/web-cookie providers (pollinations, g4f); only gemini/cerebras or local `opencode-go`. If sanitization removes >30% or compliance tags present → ask `External review would send <X lines> to <provider>. Proceed? [y/N]` → if no, local-only + `External review skipped for data-safety`.

## Roles & Prompts

Use only roles needed per level.

**ANALYST** (isolated, no other analyst's answer):
`You are ANALYST. Task: <sanitized task> + <repo context>. Propose independent solution: approach, files, risks, alternatives. Be concise, no confirmation bias.`

**CRITIC**:
`You are CRITIC. Review this proposal: <proposal> . Find 3 weaknesses, failure cases, simpler alternative. Cite file:line if possible.`

**SECURITY REVIEWER** (OWASP ASVS):
`You are SECURITY REVIEWER. Task touches <sanitized task>. Check auth, isolation, injection, secret handling, filesystem. For each finding: file, attacker capability, attack path, CWE, impact. Only plausible paths.`

**COMPLIANCE REVIEWER** (DPDP/GDPR):
`You are COMPLIANCE REVIEWER. Check consent, PII, DSR, retention, audit evidence, DPDP/GDPR. For each: regulation, risk, required fix.`

**JUDGE** (strong):
`You are JUDGE. Compare proposals A/B/C (and critics). Identify: which assumptions differ, which evidence supports each, lower risk / simpler / maintainable / safer. Select ONE approach, give 3-bullet rationale + alternatives considered + key risks. Do not majority-vote blindly. If uncertainty high, request targeted analysis.`

**VERIFIER** (post-implementation, with diff):
`You are VERIFIER. Original requirement: <req>. Diff: <diff>. Tests: <output>. Does implementation satisfy requirement? Check bugs/missing req/regressions/security/complexity. Reply PASS / PASS WITH FINDINGS / BLOCK + 3 bullet fixes.`

## Workflows

**L0 TRIVIAL** (1 AI):
Sisyphus → implement → (no tests required) → DONE. No external call.

**L1 EASY** (1 AI + verify):
Sisyphus → implement → run tests (`pytest`/`npm test` if exists) → DONE. No external.

**L2 MEDIUM** (1 + reviewer):
1. Sisyphus drafts plan (local)
2. 1× Critic (`auto`, parallel, sanitized plan) → Sisyphus considers
3. Implement → tests → Verifier (`auto` with diff) → if FINDINGS/BLOCK → fix once → re-verify (max 1)

**L3 COMPLEX** (2–3 + judge):
1. Fan-out 2× Analyst parallel, isolated (no shared answer, cheap)
2. 2× Critic parallel (cheap)
3. Judge (strong, sanitized proposals + critics) → selects
4. Sisyphus implements → tests → Verifier (cheap, diff) → if FINDINGS → fix → re-verify (max 1)

**L4 CRITICAL** (3 + specialists):
1. 3× Analyst isolated (cheap) + Security + Compliance parallel (strong)
2. Judge (strong, all inputs)
3. Implement → tests → Verifier (cheap, diff + tests + req) → Security/Compliance re-check if findings → fix → re-test → re-verify (max 2)

All external calls via `task(category="deep" | "quick", load_skills=[], prompt="ROLE: ...")` with `run_in_background=true` for parallel.

## Failure Handling (degrade gracefully)

- OmniRoute down (probe `POST /v1/chat/completions` 2s timeout) → local-only + `OmniRoute unreachable — external review skipped` → Sisyphus alone.
- Provider 400/429/timeout → next fallback (auto's 41-model chain handles, but we isolate strong to avoid 27-model gemini loop → timeout). Max 2 retries/level.
- Reviewer timeout → log, proceed with available reviews, note `Reviewer X timed out — proceeding with Y`.
- Models disagree → Judge decides on evidence, not vote. If uncertainty high → one more targeted Analyst (narrow question).
- Tool `prefixItems` 400 → sanitizer strips, retry once with `big-pickle`.

## Cost Control

| Level | Calls | Strong | Tokens |
|-------|-------|--------|--------|
| L0 | 1 | 0 | ~60K |
| L1 | 1 | 0 | ~60K×1.2 |
| L2 | 3 | 0 | ~180K |
| L3 | 6–7 | 1 | ~440K |
| L4 | ~11 | 3 | ~940K |

L0–L2 100% free via big-pickle ($0). Strong only for judge (L3/L4).

## Human Approval

Never auto: deploy prod, delete important data, rotate credentials, modify prod secrets, irreversible migrations, destructive changes. Gate checks keywords `production|migration|delete|rotate` → ask `Proceed with <action>? [y/N]` before bash.

## Output (user sees, not raw transcripts)

Trivial: `DONE — Changed X, tests pass, no external review.`
Complex: `DECISION — approach + why + alternatives + risks` / `IMPLEMENTATION — files` / `VALIDATION — tests + review` / `FINAL — result + concerns`

No dump of AI conversations — skill summarizes to one final recommendation.

## Reversibility

Flag `ADAPTIVE_ORCHESTRATION_ENABLED=false` → bypass gate. Hook `disabled_hooks` → remove entry → inert. Backups exist. See `.omo/plans/adaptive-orchestration-2026-09-01.md`.
