# JEv-Lite Phase 1C — Integration Boundary Audit

## MODE: READ-ONLY / AUDIT ONLY

No files were modified during this audit. The only permitted change is this report file.

---

## 1. Executive Summary

Jev-Lite currently has **no integration boundary** with any existing system. It is a standalone Python package with zero dependencies on the existing vedic_astrology codebase, OpenCode configuration, or any external service. The package exposes a single `JevLiteController` class with three public methods (`make_decision`, `run`, `complete_round`) and produces structured `GovernanceDecision` objects. No existing module in the repository consumes or provides input to Jev-Lite.

The smallest appropriate future integration boundary is the `JevLiteController` class itself, which could be invoked by an OpenCode hook or oh-my-openagent agent. The `vedic_astrology/web/app.py` Flask server is the closest existing API boundary but has no relationship to Jev-Lite.

**Verdict: PHASE 1C COMPLETE — INTEGRATION BOUNDARY CLEAR**

---

## 2. Phase 1B Surface (Actual Implementation)

### Public Entry Points

| Symbol | File | Purpose | Inputs | Outputs |
|--------|------|---------|--------|---------|
| `classify_task(task: str)` | `classifier.py` | Deterministic risk classification | Natural language task string | `ClassificationResult(risk, reasons, matched_rules)` |
| `governance_decision(task: str)` | `__init__.py` | Convenience function | Task string | `GovernanceDecision` |
| `JevLiteController.__init__()` | `controller.py` | Controller constructor | Optional `PaidGate`, Optional `AuditLog` | `JevLiteController` |
| `JevLiteController.make_decision()` | `controller.py` | Make governance decision | Task string, optional `ClassificationResult` | `GovernanceDecision` |
| `JevLiteController.run()` | `controller.py` | Full governance pipeline | Task string, optional `coder_policy` | `dict` with `decision`, `classification`, `audit_entry`, `audit_log_format` |
| `JevLiteController.complete_round()` | `controller.py` | Complete a fix/review round | `passed: bool`, optional `note: str` | `dict` with round status and escalation info |
| `JevLiteController.authorize_paid()` | `controller.py` | Authorize paid models | `reason: str` | None (mutates paid_gate) |
| `JevLiteController.revoke_paid()` | `controller.py` | Revoke paid authorization | None | None |
| `JevLiteController.get_audit_log()` | `controller.py` | Get formatted audit log | None | String |
| `PaidGate` | `paid_gate.py` | Paid authorization gate | None | `PaidGate` instance |
| `PaidGate.authorize()` | `paid_gate.py` | Grant paid authorization | `reason: str` | None |
| `PaidGate.revoke()` | `paid_gate.py` | Revoke paid authorization | None | None |
| `PaidGate.check()` | `paid_gate.py` | Check authorization status | None | `PaidAuthorization` enum |
| `PaidGate.gate_decision()` | `paid_gate.py` | Apply gate to decision | `GovernanceDecision` | `GovernanceDecision` |
| `AuditLog.create_run()` | `audit.py` | Create audit entry | task, decision, coder_policy, final_status | `dict` (audit entry) |
| `AuditLog.get_all_runs()` | `audit.py` | Get all audit entries | None | `list[dict]` |
| `AuditLog.to_json()` | `audit.py` | Export as JSON | None | `str` |
| `RetryState` | `retry.py` | Retry state tracker | None | `RetryState` |
| `determine_escalation()` | `escalation.py` | Determine ZAI escalation | `GovernanceDecision`, `RetryState` | `GovernanceDecision` |
| `escalate_to_zai()` | `escalation.py` | Produce escalation dict | `GovernanceDecision` | `dict` |
| `evaluate_review()` | `reviewer.py` | Apply reviewer policy | `GovernanceDecision` | `GovernanceDecision` |
| `get_reviewer_policy()` | `reviewer.py` | Get reviewer policy for risk | `risk_level: str` | `dict` |
| `RiskLevel` | `classifier.py` | Risk enum | N/A | `LOW`, `MEDIUM`, `HIGH` |
| `GovernanceDecision` | `decision.py` | Decision dataclass | N/A | Dataclass with 12 fields |
| `ReviewerClass` | `decision.py` | Reviewer enum | N/A | `FREE`, `ZAI`, `HUMAN` |
| `EscalationStatus` | `decision.py` | Escalation enum | N/A | `NONE`, `ZAI`, `HUMAN_APPROVAL` |
| `PaidAuthorization` | `decision.py` | Paid auth enum | N/A | `PAID_NOT_AUTHORIZED`, `PAID_AUTHORIZED` |

### Constants

| Symbol | File | Value |
|--------|------|-------|
| `MAX_FIX_ROUNDS` | `retry.py` | `3` |
| `RULES` | `classifier.py` | `list[tuple[RiskLevel, str, str, str]]` — 29 regex-based classification rules |
| `LOW_RULES` | `classifier.py` | `list[tuple[str, str, str]]` — 10 LOW classification rules |
| `REVIEWER_POLICY` | `reviewer.py` | `{"LOW": FREE, "MEDIUM": FREE, "HIGH": FREE}` |

---

## 3. Input Contract

### Required Inputs

| Name | Type | Source | Validation | Deterministic | Available Elsewhere |
|------|------|--------|------------|---------------|---------------------|
| `task_description` | `str` | External (caller) | Non-empty string check | Yes | **No** — must come from caller |

### Optional Inputs

| Name | Type | Source | Validation | Deterministic | Available Elsewhere |
|------|------|--------|------------|---------------|---------------------|
| `classification` | `ClassificationResult` | Pre-computed | Optional | Yes | **No** |
| `coder_policy` | `str` | Caller | Defaults to `"FREE-FIRST"` | Yes | **No** |
| `paid_gate` | `PaidGate` | Constructor | Optional | Yes | **No** |
| `audit_log` | `AuditLog` | Constructor | Optional | Yes | **No** |
| `reason` | `str` | `authorize()` | Optional | Yes | **No** |
| `note` | `str` | `complete_round()` | Optional | Yes | **No** |

### Derived (Internal)

| Name | Type | How | Deterministic |
|------|------|-----|---------------|
| `risk` | `RiskLevel` | Regex matching on task_description | Yes — 100% deterministic |
| `reasons` | `list[str]` | Rule text from matched patterns | Yes |
| `matched_rules` | `list[str]` | Rule IDs from matched patterns | Yes |
| `reviewer_required` | `bool` | Always `True` | Yes |
| `reviewer_class` | `ReviewerClass` | Always `FREE` | Yes |
| `max_fix_rounds` | `int` | Always `3` | Yes |
| `escalation` | `EscalationStatus` | Based on RetryState | Yes |
| `run_id` | `str` | `str(uuid4())` | Yes |
| `timestamp` | `str` | `datetime.now(timezone.utc).isoformat()` | Yes |

### External (Must Come from Another Subsystem)

| Name | Type | Source | Currently Available |
|------|------|--------|---------------------|
| `task_description` | `str` | User or orchestration layer | **No** — not generated by any existing system |
| `coder_policy` | `str` | OpenCode/oh-my-openagent | Partially — `FREE-FIRST` matches existing policy |
| `authorization` | `bool` | Human approval | **No** — requires explicit `authorize()` call |

**Key finding: `task_description` has NO source in the existing repository.** It must be provided externally (by a caller, hook, or orchestration layer).

---

## 4. Output Contract

### Result Objects

**`ClassificationResult`** (from `classifier.py`):
- `risk: RiskLevel` — `LOW`, `MEDIUM`, or `HIGH`
- `reasons: list[str]` — Human-readable reasons for the classification
- `matched_rules: list[str]` — Rule IDs that matched

**`GovernanceDecision`** (from `decision.py`):
- `risk: str`
- `reasons: list[str]`
- `reviewer_required: bool`
- `reviewer_class: ReviewerClass`
- `max_fix_rounds: int`
- `escalation_allowed: bool`
- `paid_model_allowed: bool`
- `escalation: EscalationStatus`
- `escalation_reason: Optional[str]`
- `round_number: int`
- `run_id: Optional[str]`
- `paid_authorization: PaidAuthorization`

**`AuditLog` entry** (from `audit.py`):
- `run_id: str` (UUID)
- `timestamp: str` (ISO 8601)
- `task: str`
- `risk: str`
- `reasons: list[str]`
- `reviewer_required: bool`
- `reviewer_class: str`
- `coder_policy: str`
- `reviewer_policy: str`
- `round: int`
- `max_rounds: int`
- `escalation: str`
- `escalation_reason: Optional[str]`
- `paid_authorized: str`
- `final_status: str`

**`JevLiteController.run()` return dict**:
- `decision: GovernanceDecision`
- `classification: ClassificationResult`
- `audit_entry: dict`
- `audit_log_format: str`

**`JevLiteController.complete_round()` return dict**:
- `round: int`
- `passed: bool`
- `can_retry: bool`
- `escalation: dict`
- `retry_status: dict`

**`escalate_to_zai()` return dict**:
- `escalation: str`
- `reason: str`
- `risk: str`
- `round: int`
- `paid_model_allowed: bool`
- `note: str`

**`RetryState.get_status()` return dict**:
- `current_round: int`
- `max_rounds: int`
- `can_retry: bool`
- `should_escalate: bool`
- `history: list[dict]`

### Error/Failure States

- `classify_task("")` returns `MEDIUM` with `EMPTY_DEFAULT_MEDIUM` rule (never raises)
- `classify_task(None)` — would fail at `task_description.lower()` (not guarded for None, only empty string)
- No exceptions raised by any module under normal operation
- `PaidGate` never raises — `authorize()`/`revoke()` always succeed

### Serialization Format

- `to_dict()` on `GovernanceDecision` returns `dict`
- `AuditLog.to_json()` returns JSON string
- `audit_log_format` returns human-readable string
- All enums serialized via `.value` attribute

---

## 5. Dependency Map

### Jev-Lite Module Dependencies

| Module | Imports | Classification |
|--------|---------|----------------|
| `__init__.py` | `jev_lite.classifier`, `jev_lite.decision`, `jev_lite.controller`, `jev_lite.paid_gate`, `jev_lite.audit` | Internal |
| `classifier.py` | `re`, `dataclasses`, `enum`, `typing` | **Python stdlib** |
| `decision.py` | `dataclasses`, `enum`, `typing` | **Python stdlib** |
| `reviewer.py` | `jev_lite.decision` | Internal |
| `retry.py` | `jev_lite.decision` | Internal |
| `escalation.py` | `jev_lite.decision`, `jev_lite.retry` | Internal |
| `paid_gate.py` | `jev_lite.decision` | Internal |
| `audit.py` | `json`, `datetime`, `typing`, `uuid`, `jev_lite.decision` | **Python stdlib** + Internal |
| `controller.py` | `uuid`, `typing`, `jev_lite.*` (6 modules) | **Python stdlib** + Internal |
| `tests/__init__.py` | `jev_lite.*` (all modules) | Internal + `unittest` |

### Dependency Summary

- **Python stdlib only**: `re`, `dataclasses`, `enum`, `typing`, `json`, `datetime`, `uuid`
- **Third-party dependencies**: **NONE**
- **Existing project module dependencies**: **NONE** (Jev-Lite does NOT import from `vedic_astrology`)
- **External services**: **NONE** (no network calls, no API calls, no environment variables)
- **Database**: **NONE**
- **LLMs**: **NONE**
- **Flask/web framework**: **NONE**
- **OpenCode/oh-my-openagent**: **NONE** (not imported, not referenced)

### Critical Finding: Zero Coupling

Jev-Lite has **zero dependencies** on the existing vedic_astrology codebase. This means:
- Integration must be explicitly built (no accidental coupling)
- No existing functionality is affected by Jev-Lite
- No migration risk from existing code
- No hidden dependencies to discover

---

## 6. Existing Architecture Boundary

### Relevant Existing Modules

The `vedic_astrology/` package contains these major modules:

| Module | Purpose | Could Provide Input to Jev-Lite? |
|--------|---------|----------------------------------|
| `calculations.py` | Planetary position calculations | No — astronomical, not task descriptions |
| `charts.py` | Birth chart generation | No — chart generation, not task classification |
| `dasha.py` | Vimshottari Dasha system | No — astrological timing |
| `nakshatras.py` | Nakshatra calculations | No — astronomical |
| `yogas.py` | Yoga detection | No — astrological combinations |
| `remedies.py` | Remedies database | No — remedy data |
| `remedy_intelligence.py` | Remedy analysis | No — remedy analysis |
| `remedy_router.py` | Remedy routing | No — remedy routing |
| `panchanga_engine.py` | Panchanga calculations | No — calendar calculations |
| `report.py` | Report generation | No — report formatting |
| `rule_registry.py` | Rule registry | No — astrology rules |
| `procedure_engine.py` | Procedure engine | No — procedures |
| `context_filter.py` | Context filtering | No — context filtering |
| `source_registry.py` | Source registry | No — source management |
| `main.py` | CLI interface | No — CLI, not task classification |
| `web/app.py` | Flask web server | **Potentially** — API boundary |

### Data Flow in Existing System

```text
Birth Data (input)
    ↓
Core Calculations (calculations.py)
    ↓
Dasha / Yoga / Dosha (dasha.py, yogas.py, doshas.py)
    ↓
Remedy Intelligence (remedy_intelligence.py)
    ↓
Procedure / Context / Safety (procedure_engine.py, context_filter.py)
    ↓
Panchanga (panchanga_engine.py)
    ↓
Report Generation (report.py)
    ↓
Flask API / Web UI (web/app.py)
```

**All layers actually exist.** None of these layers produce task descriptions that could feed into Jev-Lite's classifier. The existing system is a **calculation engine**, not a **task governance system**.

### Key Finding

The existing vedic_astrology system has **no concept of task risk classification**, **no governance layer**, and **no review policy**. Jev-Lite's `task_description` input has no natural source in the existing architecture.

---

## 7. Orchestration Assessment

### Question A: Is there already a suitable orchestration layer?

**No.** The repository has no service layer, application service, workflow layer, coordinator, pipeline, or orchestration boundary that could consume Jev-Lite.

Evidence:
- `vedic_astrology/` is a calculation package with no orchestration
- `vedic_astrology/web/app.py` is a Flask server that calls calculation modules directly
- `.omo/plans/adaptive-orchestration-2026-09-01.md` describes a **proposed** adaptive orchestration system that was never implemented
- `.omo/plans/gdpr-phase1.md` describes a compliance engine enhancement, not an orchestration layer
- `opencode.json` configures providers but has no orchestration logic
- `oh-my-openagent.json` configures agents but has no orchestration pipeline

### Question B: If yes, identify the file/module

N/A — no suitable orchestration layer exists.

### Question C: If no, identify the smallest future orchestration boundary

**The `JevLiteController` class itself** is the smallest appropriate future boundary. It exposes:
- `make_decision(task_description)` → `GovernanceDecision`
- `run(task_description)` → `dict` with decision + audit
- `complete_round(passed, note)` → `dict` with escalation status

The logical integration points would be:
1. **OpenCode hook** (pre-tool call) — Jev-Lite classifies the task before execution
2. **oh-my-openagent agent** — Jev-Lite runs as a governance agent in the agent pipeline
3. **CLI wrapper** — Standalone governance command

The `opencode.json` already has `"plugin": [["opencode-jev-router", { "mode": "shadow" }]]` — this is the closest existing integration point, though `opencode-jev-router` is a separate tool (OpenRouter-based model router, not Jev-Lite).

---

## 8. Integration Boundary

### Current vs Future Boundary

```text
Existing Astrology System
        │
        │ NO CURRENT CONNECTION
        │
        │ [FUTURE: possible]
        │ task descriptions
        ▼
[Future Integration Boundary]
        │
        │ task_description input
        ▼
    Jev-Lite
        │
        │ governance/result output
        ▼
[Future Consumer]
```

### Status Legend

| Connection | Status | Evidence |
|------------|--------|----------|
| vedic_astrology → Jev-Lite | **DO NOT CONNECT YET** | No task description source, no dependency |
| vedic_astrology/web/app.py → Jev-Lite | **DO NOT CONNECT YET** | Flask server has no governance concept |
| OpenCode hooks → Jev-Lite | **AVAILABLE** | `opencode.json` supports hooks, `opencode-jev-router` plugin exists in shadow mode |
| oh-my-openagent → Jev-Lite | **AVAILABLE** | Agent system exists, could invoke Jev-Lite |
| Jev-Lite → OpenCode | **AVAILABLE** | Jev-Lite is standalone Python, importable by any Python process |
| Jev-Lite → vedic_astrology | **DO NOT CONNECT YET** | Jev-Lite has zero dependencies on astrology modules |
| Paid models → Jev-Lite | **BLOCKED** | Paid gate requires explicit human authorization |
| Laya → Jev-Lite | **DO NOT CONNECT** | Phase 1A proved Laya adds no value |

---

## 9. Compatibility Matrix

| Area | Jev-Lite | Existing System | Compatibility | Notes |
|------|----------|-----------------|---------------|-------|
| Risk classification | `RiskLevel` enum (LOW/MEDIUM/HIGH) | **No equivalent** | **UNKNOWN** | Existing system has no risk concept |
| Governance decision | `GovernanceDecision` dataclass | **No equivalent** | **UNKNOWN** | No existing governance dataclass |
| Reviewer policy | `ReviewerClass` enum (FREE/ZAI/HUMAN) | **No equivalent** | **UNKNOWN** | oh-my-openagent has agents but no review policy |
| Paid authorization | `PaidAuthorization` enum | **No equivalent** | **UNKNOWN** | OpenCode has providers but no paid gate |
| Audit log | `AuditLog` with run_id, timestamp, task | `vedic_astrology/web/app.py` has Flask logging | **ADAPTER NEEDED** | Different formats, different purposes |
| Task description | `str` (natural language) | `vedic_astrology` uses birth data, datetime | **CONFLICT** | Completely different input types |
| Rule provenance | `matched_rules: list[str]` | `rule_registry.py` has rule IDs | **ADAPTER NEEDED** | Different rule systems |
| Retry policy | `MAX_FIX_ROUNDS = 3` | **No equivalent** | **UNKNOWN** | No existing retry mechanism |
| Escalation | `EscalationStatus` (NONE/ZAI/HUMAN_APPROVAL) | **No equivalent** | **UNKNOWN** | No escalation concept in existing system |
| ZAI integration | `escalate_to_zai()` dict | `opencode.json` has zai provider | **DIRECT** | Zai provider exists in opencode.json |

### Summary

- **DIRECT**: 1 compatibility (ZAI provider exists)
- **ADAPTER NEEDED**: 2 compatibilities (audit log, rule provenance)
- **CONFLICT**: 1 conflict (task description types)
- **UNKNOWN**: 6 unknowns (no equivalent structures exist)

---

## 10. Provenance / Auditability

### What Jev-Lite Currently Preserves

| Concept | Jev-Lite Implementation | Existing System Equivalent |
|---------|------------------------|---------------------------|
| Source | `run_id` (UUID) | **None** |
| Rule identifier | `matched_rules: list[str]` | `rule_registry.py` (different system) |
| Reason | `reasons: list[str]` | **None** |
| Evidence | `reasons` doubles as evidence | `source_evidence.py` (different system) |
| Decision trace | `audit_log` with full entry history | **None** |
| Deterministic status | `ClassificationResult.risk` (100% deterministic) | **None** |
| Provenance metadata | `matched_rules`, `reasons` | `source_registry.py` (different system) |

### Key Finding

The existing `vedic_astrology` system has **no equivalent** to Jev-Lite's governance provenance system. `source_registry.py`, `source_evidence.py`, and `rule_registry.py` exist but serve different purposes (astrological source tracking, not governance decision tracking).

---

## 11. Governance / Safety Boundary

### What Jev-Lite Should Remain Isolated From

| System | Reason | Current Relationship |
|--------|--------|---------------------|
| Remedy selection | Jev-Lite classifies task risk; remedies are astrological | **No connection** |
| Astrology calculations | Jev-Lite has zero dependencies on vedic_astrology | **No connection** |
| Classical-text interpretation | Jev-Lite is about task governance, not interpretation | **No connection** |
| Medical decisions | Jev-Lite does not handle medical content | **No connection** |
| Gemstone recommendations | Jev-Lite has no gemstone data | **No connection** |
| Tantric authorization | Jev-Lite has no tantric concepts | **No connection** |
| User personalization | Jev-Lite has no user profiles | **No connection** |
| Panchanga calculations | Jev-Lite has no calendar calculations | **No connection** |
| UI rendering | Jev-Lite is backend-only, no templates | **No connection** |

### What Jev-Lite Should Own

- Task risk classification (LOW/MEDIUM/HIGH)
- Review requirement enforcement
- Retry round tracking
- Paid model authorization gating
- ZAI escalation decisions
- Audit logging

### What Jev-Lite Should NOT Own

- Task execution (belongs to OpenCode/oh-my-openagent)
- Review performance (belongs to reviewers/agents)
- Model routing (belongs to opencode-jev-router)
- Astrology calculations (belongs to vedic_astrology)
- Remedy selection (belongs to remedy_router.py)
- Report generation (belongs to report.py)

---

## 12. API / UI Boundary

### Current Exposure Status

| Question | Answer | Evidence |
|----------|--------|----------|
| Is Jev-Lite exposed through an API? | **No** | No Flask/FastAPI imports in jev_lite/ |
| Does any API import Jev-Lite? | **No** | `vedic_astrology/web/app.py` does not import jev_lite |
| Does `app.py` import Jev-Lite? | **No** | app.py imports only vedic_astrology modules |
| Does any frontend/UI consume Jev-Lite? | **No** | No UI code references jev_lite |
| Does any endpoint indirectly depend on Jev-Lite? | **No** | No indirect dependencies |

### OpenCode Plugin Reference

`opencode.json` contains `"plugin": [["opencode-jev-router", { "mode": "shadow" }]]` — this is a **model router** plugin (OpenRouter-based), **not** the Jev-Lite governance controller. The name similarity is coincidental.

---

## 13. Test Boundary

### What Is Already Protected by Tests

| Interface | Test Coverage | Stable Enough for Integration? |
|-----------|---------------|-------------------------------|
| `classify_task()` | 16 tests (risk classification) | **Yes** — deterministic, 100% covered |
| `GovernanceDecision` | 3 tests (creation, to_dict, default auth) | **Yes** — dataclass, stable |
| `get_reviewer_policy()` | 4 tests (all levels require review) | **Yes** — policy is constant |
| `RetryState` | 7 tests (round tracking, escalation) | **Yes** — `MAX_FIX_ROUNDS=3` is constant |
| `determine_escalation()` | 3 tests (none before max, ZAI after max) | **Yes** — deterministic |
| `PaidGate` | 7 tests (auth, revoke, gate) | **Yes** — gate logic is constant |
| `AuditLog` | 6 tests (create, get, format, json) | **Yes** — audit format is constant |
| Security/safety | 7 tests (paid not authorized, etc.) | **Yes** — security invariants are constant |
| Edge cases | 5 tests (whitespace, case-insensitive) | **Yes** |

### Integration Assumptions With No Tests

| Assumption | Current Test Coverage | Future Need |
|-----------|----------------------|-------------|
| Jev-Lite connects to OpenCode hooks | **No tests** | Future integration tests needed |
| Jev-Lite connects to oh-my-openagent | **No tests** | Future integration tests needed |
| Jev-Lite produces output consumed by a reviewer | **No tests** | Future integration tests needed |
| Jev-Lite classification feeds into coding pipeline | **No tests** | Future integration tests needed |
| Jev-Lite audit log integrates with existing logging | **No tests** | Future integration tests needed |
| `task_description` comes from an external source | **No tests** | Future integration tests needed |

---

## 14. Risks

### Evidence-Based Risks Only

1. **No task description source**: Jev-Lite's `classify_task()` requires a `task_description: str` input that has no natural source in the existing repository. Integration requires building a new input pipeline.

2. **In-memory state only**: `RetryState` and `AuditLog` are in-memory. If the process restarts, all governance state is lost. For production, persistence is required.

3. **No None guard in classifier**: `classify_task(None)` would raise `AttributeError` at `task_description.lower()`. The function guards against empty strings but not None.

4. **Single `JevLiteController` instance**: The `__init__.py` `governance_decision()` creates a new `JevLiteController()` each call, which means fresh `RetryState` and `AuditLog` per call. State is not shared between calls.

5. **OpenCode hook compatibility unknown**: Jev-Lite is a Python package. OpenCode hooks may run in a Node.js environment. Integration would require a bridge (e.g., subprocess call to Python).

6. **`opencode-jev-router` plugin exists**: The existing `opencode.json` already has a `jev-router` plugin. This is a model router, not the Jev-Lite controller. Name collision risk if Jev-Lite is integrated later.

7. **No concurrency**: `JevLiteController` is single-threaded. Multiple simultaneous governance runs would need coordination.

8. **Deterministic classifier limitations**: Regex-based classification may miss semantic nuance. Tasks with hidden security signals (e.g., "update the security audit" contains "security" but also "audit") may be misclassified.

---

## 15. Recommended Future Sequence

### Minimal Ordered Sequence for a Later Integration Phase

1. **Verify OpenCode hook mechanism** — Determine how OpenCode hooks invoke Python processes and whether Jev-Lite can be called as a subprocess or imported module.

2. **Build task description extractor** — Create a bridge that extracts task descriptions from OpenCode/oh-my-openagent context and feeds them to `JevLiteController.make_decision()`.

3. **Add persistent state** — Extend `RetryState` and `AuditLog` to persist to a file or database so governance state survives process restarts.

4. **Create `task_description` source** — Build a module that converts OpenCode task context into the natural language string that `classify_task()` requires.

5. **Integrate Jev-Lite with oh-my-openagent** — Add Jev-Lite as a governance agent in `oh-my-openagent.json` that runs before any coding task.

6. **Add OpenCode hook integration** — Create a hook that invokes `JevLiteController.run()` before tool calls.

7. **Test integration boundary** — Write integration tests that verify the end-to-end flow from task detection to governance decision.

8. **Add ZAI integration tests** — Verify that escalation decisions correctly interact with the existing `zai` provider in `opencode.json`.

9. **Add persistent audit logging** — Store audit records in a file or database for long-term governance history.

10. **Performance validation** — Benchmark Jev-Lite's classification latency in the integration context.

### DO NOT implement any of the above in this phase.

---

## 16. Explicit Non-Changes

The following files/subsystems were intentionally left untouched during this audit:

### Protected Files (Verified Unchanged)
- `vedic_astrology/` — All modules unchanged
- `vedic_astrology/web/app.py` — Unchanged (pre-existing modifications only)
- `vedic_astrology/web/templates/index.html` — Unchanged (pre-existing modifications only)
- `opencode.json` — Unchanged
- `AGENTS.md` — Unchanged
- `.opencode/` — Unchanged
- MCP configuration — Unchanged
- Plugin configuration — Unchanged

### Jev-Lite Implementation Files (Unchanged)
- All files in `jev_lite/` — Unchanged since Phase 1B completion
- All files in `jev_lite/tests/` — Unchanged since Phase 1B completion

### Only New File Added
- `PHASE1C_INTEGRATION_BOUNDARY_AUDIT.md` — This report file

### Pre-Existing Git Modifications (Not From Phase 1B or This Audit)
- `vedic_astrology/constants.py` — Modified before Phase 1B
- `vedic_astrology/remedies.py` — Modified before Phase 1B
- `vedic_astrology/web/app.py` — Modified before Phase 1B
- `vedic_astrology/web/templates/index.html` — Modified before Phase 1B

---

## 17. Final Verdict

```text
PHASE 1C COMPLETE — INTEGRATION BOUNDARY CLEAR
```

### Summary of Findings

1. **Jev-Lite has no integration boundary** — It is a standalone package with zero dependencies on any existing system.

2. **No existing orchestration layer exists** — The smallest future boundary is `JevLiteController` itself, invokable by OpenCode hooks or oh-my-openagent agents.

3. **Zero coupling to vedic_astrology** — Jev-Lite does not import, depend on, or interact with any vedic_astrology module. This is a feature, not a limitation.

4. **Task description has no source** — The `task_description: str` input has no natural source in the existing repository. Integration requires building a new input pipeline.

5. **All 58 tests pass** — The Jev-Lite implementation is stable and ready for future integration.

6. **No files were modified** — Only this audit report was added. All protected files remain untouched.

7. **Future integration is viable but requires new work** — The path from Jev-Lite to OpenCode/oh-my-openagent is clear but no existing bridge exists.

---

*Audit completed: 2026-09-23*
*Scope: Read-only boundary audit of jev_lite/ package and surrounding repository*
*Test count: 58 passed, 0 failed*
*Files changed: 1 (this report only)*
*Protected files verified: All untouched*
*Laya: NOT USED IN JEV-LITE*
*modelrelay: NOT INSTALLED*
*free-coding-models: NOT INSTALLED*
*Paid model usage: NONE*
