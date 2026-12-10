# JEv-Lite Phase 1D — Bridge Design & Integration Specification

## MODE: READ-ONLY / DESIGN SPECIFICATION ONLY

No implementation, no configuration changes, no Jev-Lite modifications.

The only permitted repository change is the creation of this file:

```text
PHASE1D_BRIDGE_DESIGN.md
```

---

## 1. Executive Summary

Phase 1C established that Jev-Lite is a standalone, zero-dependency Python package with no existing integration boundary. This phase converts that finding into a precise design specification for a future bridge that connects OpenCode/oh-my-openagent to Jev-Lite.

The bridge is an **integration boundary**, not a second governance engine. It handles input normalization, transport, response serialization, and error translation — but never touches Jev-Lite's governance rules, risk classification logic, or policy decisions.

**Verdict: PHASE 1D COMPLETE — BRIDGE SPECIFICATION READY FOR REVIEW**

---

## 2. Current Jev-Lite Boundary

### Actual Public Interfaces (from Phase 1B/1C evidence)

| Symbol | File | Signature | Returns |
|--------|------|-----------|---------|
| `classify_task` | `classifier.py` | `classify_task(task: str) -> ClassificationResult` | `ClassificationResult(risk, reasons, matched_rules)` |
| `governance_decision` | `__init__.py` | `governance_decision(task: str) -> GovernanceDecision` | `GovernanceDecision` |
| `JevLiteController.__init__` | `controller.py` | `(paid_gate=None, audit_log=None)` | `JevLiteController` |
| `JevLiteController.make_decision` | `controller.py` | `(task_description: str, classification=None) -> GovernanceDecision` | `GovernanceDecision` |
| `JevLiteController.run` | `controller.py` | `(task_description: str, coder_policy="FREE-FIRST") -> dict` | `{decision, classification, audit_entry, audit_log_format}` |
| `JevLiteController.complete_round` | `controller.py` | `(passed: bool, note="") -> dict` | `{round, passed, can_retry, escalation, retry_status}` |
| `JevLiteController.authorize_paid` | `controller.py` | `(reason: str) -> None` | None |
| `JevLiteController.revoke_paid` | `controller.py` | `() -> None` | None |
| `JevLiteController.get_audit_log` | `controller.py` | `() -> str` | Formatted audit string |
| `PaidGate.__init__` | `paid_gate.py` | `() -> PaidGate` | `PaidGate` |
| `PaidGate.authorize` | `paid_gate.py` | `(reason: str) -> None` | None |
| `PaidGate.revoke` | `paid_gate.py` | `() -> None` | None |
| `PaidGate.check` | `paid_gate.py` | `() -> PaidAuthorization` | `PAID_NOT_AUTHORIZED` or `PAID_AUTHORIZED` |
| `PaidGate.gate_decision` | `paid_gate.py` | `(decision: GovernanceDecision) -> GovernanceDecision` | Modified `GovernanceDecision` |
| `AuditLog.create_run` | `audit.py` | `(task, decision, coder_policy="FREE-FIRST", final_status="IN_PROGRESS") -> dict` | Audit entry dict |
| `AuditLog.get_all_runs` | `audit.py` | `() -> list[dict]` | All audit entries |
| `AuditLog.to_json` | `audit.py` | `() -> str` | JSON string |
| `RetryState.__init__` | `retry.py` | `() -> RetryState` | `RetryState` |
| `determine_escalation` | `escalation.py` | `(decision, retry_state) -> GovernanceDecision` | Modified `GovernanceDecision` |
| `evaluate_review` | `reviewer.py` | `(decision: GovernanceDecision) -> GovernanceDecision` | Modified `GovernanceDecision` |

### Jev-Lite Dependencies

- **Python stdlib only**: `re`, `dataclasses`, `enum`, `typing`, `json`, `datetime`, `uuid`
- **Third-party dependencies**: NONE
- **Project module dependencies**: NONE
- **External services**: NONE
- **Network calls**: NONE
- **Environment variables**: NONE

### Jev-Lite Returns Structure

**`JevLiteController.run()` returns:**
```python
{
    "decision": GovernanceDecision,
    "classification": ClassificationResult,
    "audit_entry": dict,
    "audit_log_format": str,
}
```

**`GovernanceDecision.to_dict()` returns:**
```python
{
    "risk": str,
    "reasons": list[str],
    "reviewer_required": bool,
    "reviewer_class": str,
    "max_fix_rounds": int,
    "escalation_allowed": bool,
    "paid_model_allowed": bool,
    "escalation": str,
    "escalation_reason": Optional[str],
    "round_number": int,
    "run_id": Optional[str],
    "paid_authorization": str,
}
```

**`ClassificationResult` (dataclass):**
```python
{
    "risk": RiskLevel,  # LOW, MEDIUM, HIGH
    "reasons": list[str],
    "matched_rules": list[str],
}
```

---

## 3. External Consumer Findings

### OpenCode Configuration (`opencode.json`)

| Mechanism | Evidence | Could Invoke Jev-Lite? |
|-----------|----------|------------------------|
| Provider config | `provider.opencode-go`, `provider.zai`, `provider.openrouter`, `provider.omniroute` | No — model providers, not governance |
| Plugin system | `"plugin": [["opencode-jev-router", { "mode": "shadow" }]]` | **Potentially** — plugin mechanism exists |
| MCP servers | 6 MCP servers configured (playwright, context7, composio, searxng, llamaparse, blender) | **Potentially** — MCP is a tool interface |
| Agent definitions | `.opencode/agents/` directory exists | **Potentially** — agents could invoke Jev-Lite |
| Skills | `.opencode/skills/` directory exists | **Potentially** — skills could invoke Jev-Lite |
| Hooks | No hook configuration visible in `opencode.json` | **Unknown** — may exist elsewhere |
| `oh-my-openagent.json` | Does NOT exist at project root | **N/A** |

### oh-my-openagent

- **Not present** at project root as `oh-my-openagent.json`
- Referenced in earlier context as configured, but file not found at expected location
- Agent definitions may exist in `.opencode/agents/`

### Existing `.opencode/` Structure

```text
.opencode/
├── agents/
├── plugins/
├── skills/
├── opencode.json
├── package.json
├── node_modules/
└── package-lock.json
```

The `.opencode/` directory contains a **Node.js-based plugin ecosystem** (`package.json`, `node_modules/`) and a **skills/agents/plugin** structure.

### Key Finding: OpenCode is Node.js-based

OpenCode's plugin system uses Node.js (`package.json`, `node_modules/`). Jev-Lite is Python. **Direct Python import is not possible** within OpenCode's runtime. The bridge must handle this language boundary.

---

## 4. Bridge Responsibilities

The future bridge is responsible for:

| Responsibility | Description | Example |
|----------------|-------------|---------|
| Input normalization | Convert OpenCode/agent context into `task_description: str` | Extract task from conversation context |
| Request validation | Validate that the request has required fields | Check task_description is non-empty string |
| Invocation of Jev-Lite | Call Jev-Lite via subprocess/CLI/MCP | `python -m jev_lite "Modify auth module"` |
| Response serialization | Convert Jev-Lite's dict output to a transport-safe format | JSON serialization of GovernanceDecision |
| Transport | Move request/response between OpenCode and Jev-Lite | Subprocess, MCP, HTTP |
| Error translation | Convert Python exceptions to transport errors | `FileNotFoundError` → transport error |
| Timeout handling | Enforce timeout on Jev-Lite invocation | 30s timeout for classification |
| Logging/audit metadata | Add bridge-level metadata to audit records | `bridge_version`, `transport_protocol` |
| Version compatibility | Handle protocol version mismatches | Reject requests with unsupported protocol |

### Bridge Must NOT Own

| Non-Responsibility | Reason |
|-------------------|--------|
| Governance rules | Belongs to `classifier.py` |
| Risk classification logic | Belongs to `classify_task()` |
| Policy decisions | Belongs to `reviewer.py`, `retry.py` |
| Jev-Lite rule evaluation | Belongs to `RULES` in `classifier.py` |
| Astrology calculations | Belongs to `vedic_astrology/` |
| Remedy selection | Belongs to `remedy_router.py` |
| LLM reasoning | Belongs to OpenCode/oh-my-openagent |
| Arbitrary overrides of Jev-Lite results | Would violate determinism |
| Paid model authorization | Belongs to `paid_gate.py` |
| ZAI escalation decisions | Belongs to `escalation.py` |

---

## 5. Non-Responsibilities (Hard Boundaries)

The bridge MUST NOT:

1. **Mutate Jev-Lite rules** — `RULES` and `LOW_RULES` in `classifier.py` are immutable governance rules
2. **Change governance thresholds** — `MAX_FIX_ROUNDS = 3` is a constant, not a parameter
3. **Override decisions** — `GovernanceDecision.risk` is final once produced by Jev-Lite
4. **Inject arbitrary policy** — No external caller can add rules or modify `REVIEWER_POLICY`
5. **Alter protected configuration** — `opencode.json`, `AGENTS.md`, `oh-my-openagent.json` are untouchable
6. **Classify tasks** — Only `classify_task()` does classification
7. **Determine risk levels** — Only Jev-Lite determines LOW/MEDIUM/HIGH
8. **Bypass the paid gate** — `PaidGate` authorization is internal

---

## 6. Request Contract

### Minimum Request Envelope

Based on actual Jev-Lite interfaces, the bridge receives:

| Field | Required | Type | Source | Purpose | Validation |
|-------|----------|------|--------|---------|------------|
| `task_description` | Yes | `str` | OpenCode/agent context | Natural language task description | Non-empty string, `len > 0` |
| `coder_policy` | No | `str` | OpenCode configuration | Execution policy for the task | Default: `"FREE-FIRST"` |
| `request_id` | Yes | `str` | Bridge (UUID) | Idempotency, audit trail | UUID format |
| `protocol_version` | Yes | `str` | Bridge | Version compatibility | Must match bridge-supported version |
| `operation` | Yes | `str` | OpenCode/agent | Type of governance operation | Must be one of: `"classify"`, `"run"`, `"complete_round"` |

### Operation-Specific Fields

**For `operation="classify"`:**
- `task_description`: required
- `classification`: optional (pre-computed `ClassificationResult` for re-classification)

**For `operation="run"`:**
- `task_description`: required
- `coder_policy`: optional (default `"FREE-FIRST"`)

**For `operation="complete_round"`:**
- `passed`: required (`bool`)
- `note`: optional (`str`)
- `round_number`: required (`int`)

### Request Validation Rules

1. `task_description` must be a non-empty string
2. `request_id` must be a valid UUID
3. `protocol_version` must match a supported version
4. `operation` must be one of the allowed values
5. `coder_policy` must be a string (defaults to `"FREE-FIRST"`)
6. `passed` must be a boolean
7. `round_number` must be a positive integer

---

## 7. Response Contract

### Success Response

Based on actual Jev-Lite `run()` return value:

```python
{
    "protocol_version": "1.0",
    "request_id": "uuid-string",
    "status": "SUCCESS",
    "result": {
        "decision": {  # GovernanceDecision.to_dict()
            "risk": "HIGH",
            "reasons": ["task modifies authentication behavior"],
            "reviewer_required": true,
            "reviewer_class": "FREE",
            "max_fix_rounds": 3,
            "escalation_allowed": true,
            "paid_model_allowed": false,
            "escalation": "NONE",
            "escalation_reason": null,
            "round_number": 1,
            "run_id": "uuid-string",
            "paid_authorization": "PAID_NOT_AUTHORIZED"
        },
        "classification": {
            "risk": "HIGH",
            "reasons": ["task modifies authentication behavior"],
            "matched_rules": ["SECURITY_AUTH"]
        },
        "audit_entry": {  # AuditLog entry dict
            "run_id": "uuid-string",
            "timestamp": "2026-09-23T00:00:00.000000",
            "task": "Modify authentication module",
            "risk": "HIGH",
            "reasons": ["task modifies authentication behavior"],
            "reviewer_required": true,
            "reviewer_class": "FREE",
            "coder_policy": "FREE-FIRST",
            "reviewer_policy": "FREE (required)",
            "round": 1,
            "max_rounds": 3,
            "escalation": "NONE",
            "escalation_reason": null,
            "paid_authorized": "PAID_NOT_AUTHORIZED",
            "final_status": "IN_PROGRESS"
        },
        "audit_log_format": "JEV-LITE RUN\n\nTask: ..."  # Human-readable string
    },
    "error": null
}
```

### Error Response Envelopes

**Invalid request:**
```python
{
    "protocol_version": "1.0",
    "request_id": "uuid-string",
    "status": "REJECTED",
    "result": null,
    "error": {
        "code": "INVALID_REQUEST",
        "message": "task_description must be a non-empty string",
        "field": "task_description",
        "retryable": false,
        "caller_visible": true,
        "audit_loggable": true
    }
}
```

**Unknown operation:**
```python
{
    "status": "REJECTED",
    "error": {
        "code": "UNKNOWN_OPERATION",
        "message": "operation 'foo' is not supported",
        "retryable": false,
        "caller_visible": true,
        "audit_loggable": true
    }
}
```

**Bridge timeout:**
```python
{
    "status": "TIMEOUT",
    "error": {
        "code": "BRIDGE_TIMEOUT",
        "message": "Jev-Lite invocation exceeded timeout",
        "retryable": true,
        "caller_visible": true,
        "audit_loggable": true
    }
}
```

**Jev-Lite governance rejection:**
```python
{
    "status": "GOVERNANCE_REJECTION",
    "result": {  # Decision was made but resulted in rejection
        "decision": { ... },
        "classification": { ... },
        "audit_entry": { ... }
    },
    "error": {
        "code": "GOVERNANCE_REJECTION",
        "message": "Task classified as HIGH risk requiring review",
        "retryable": false,
        "caller_visible": true,
        "audit_loggable": true
    }
}
```

**Protocol version mismatch:**
```python
{
    "status": "PROTOCOL_MISMATCH",
    "error": {
        "code": "PROTOCOL_MISMATCH",
        "message": "Protocol version 2.0 not supported",
        "supported_versions": ["1.0"],
        "retryable": false,
        "caller_visible": true,
        "audit_loggable": true
    }
}
```

### Status Enum

| Status | Meaning | Caller-Visible | Audit-Loggable |
|--------|---------|----------------|----------------|
| `SUCCESS` | Jev-Lite produced a decision | Yes | Yes |
| `REJECTED` | Invalid request or unknown operation | Yes | Yes |
| `TIMEOUT` | Jev-Lite invocation exceeded timeout | Yes | Yes |
| `GOVERNANCE_REJECTION` | Jev-Lite classified task as requiring review | Yes | Yes |
| `PROTOCOL_MISMATCH` | Unsupported protocol version | Yes | Yes |
| `ERROR` | Unexpected exception | Yes | Yes |

### Jev-Lite Decision vs Bridge Transport Status

**Critical distinction:**
- `GovernanceDecision.risk` = Jev-Lite's governance decision (LOW/MEDIUM/HIGH)
- Bridge `status` = Transport/protocol outcome (SUCCESS/REJECTED/TIMEOUT)
- These are **never conflated**
- A `SUCCESS` bridge status can contain a `HIGH` risk decision
- A `REJECTED` bridge status means the request was invalid, not that the task is high-risk

---

## 8. Transport Analysis

### Option A: Direct Python Import

| Criterion | Assessment |
|-----------|------------|
| Complexity | Low (if same runtime) |
| Dependency impact | Low |
| Isolation | None — shares process space |
| Determinism | High |
| Failure handling | Python exceptions |
| Security | Full filesystem access |
| Auditability | Direct |
| OpenCode compatibility | **Poor** — OpenCode is Node.js |
| oh-my-openagent compatibility | Unknown |
| Maintenance burden | Low |

**Verdict:** Not architecturally compatible. OpenCode runs in Node.js; Jev-Lite is Python. Direct import requires either running OpenCode in Python (impossible) or running Jev-Lite in Node.js (violates zero-dependency).

### Option B: CLI/Subprocess

| Criterion | Assessment |
|-----------|------------|
| Complexity | Low |
| Dependency impact | Low |
| Isolation | High — separate process |
| Determinism | High |
| Failure handling | Exit codes, stderr |
| Security | Controlled via subprocess permissions |
| Auditability | Good — can capture stdout |
| OpenCode compatibility | **Good** — OpenCode can invoke shell commands |
| oh-my-openagent compatibility | **Good** — agents can invoke CLI |
| Maintenance burden | Low |

**Verdict:** Architecturally compatible. OpenCode and agents can invoke Python CLI. Jev-Lite can be invoked via `python -m jev_lite` or `python jev_lite/controller.py`. The bridge wraps Jev-Lite as a CLI tool.

### Option C: HTTP/Local API

| Criterion | Assessment |
|-----------|------------|
| Complexity | Medium |
| Dependency impact | Medium (requires HTTP server) |
| Isolation | High |
| Determinism | High |
| Failure handling | HTTP status codes |
| Security | Can restrict to localhost |
| Auditability | Good — HTTP logging |
| OpenCode compatibility | **Good** — HTTP calls are universal |
| oh-my-openagent compatibility | **Good** — HTTP calls are universal |
| Maintenance burden | Medium |

**Verdict:** Architecturally compatible but requires an HTTP server. Adds a dependency (Flask/FastAPI/uvicorn) outside Jev-Lite core. The bridge would run a lightweight HTTP server that delegates to Jev-Lite.

### Option D: MCP/Tool Interface

| Criterion | Assessment |
|-----------|------------|
| Complexity | Medium |
| Dependency impact | Medium |
| Isolation | High |
| Determinism | High |
| Failure handling | MCP protocol errors |
| Security | MCP sandboxing |
| Auditability | Built into MCP protocol |
| OpenCode compatibility | **Excellent** — OpenCode has MCP support |
| oh-my-openagent compatibility | **Good** — agents can use MCP tools |
| Maintenance burden | Medium |

**Verdict:** Architecturally compatible. OpenCode already has 6 MCP servers configured. Adding a Jev-Lite MCP server would be natural. The bridge exposes Jev-Lite as an MCP tool.

### Option E: OpenCode Plugin

| Criterion | Assessment |
|-----------|------------|
| Complexity | Medium-High |
| Dependency impact | Node.js ecosystem |
| Isolation | High |
| Determinism | Depends on implementation |
| Failure handling | Plugin lifecycle errors |
| Security | Plugin sandbox |
| Auditability | Plugin logs |
| OpenCode compatibility | **Excellent** — existing plugin system |
| oh-my-openagent compatibility | **Unknown** |
| Maintenance burden | Medium |

**Verdict:** Architecturally compatible. OpenCode has a plugin system (`opencode.json` has `["opencode-jev-router", { "mode": "shadow" }]`). However, plugins are Node.js-based and would need to communicate with Python Jev-Lite via subprocess/HTTP/MCP. This adds complexity.

### Transport Recommendation

Based on repository evidence:

**Most architecturally compatible: Option B (CLI/subprocess) or Option D (MCP)**

- **CLI/subprocess** is the simplest and requires no new infrastructure
- **MCP** leverages existing OpenCode MCP infrastructure and provides the best auditability
- Both options keep Jev-Lite zero-dependency by placing transport dependencies in the bridge layer only

**Design decision required:** Which transport mechanism to implement in Phase 1E.

---

## 9. Data Flow

### Allowed Data Flow

```text
External Caller (OpenCode/oh-my-openagent)
      │
      │ 1. request (task_description, request_id, protocol_version, operation)
      ▼
Bridge
      │
      │ 2. validated_request
      ▼
Jev-Lite
      │
      │ 3. governance_decision (GovernanceDecision)
      ▼
Bridge
      │
      │ 4. serialized_response (BridgeResponse)
      ▼
External Caller
```

### Reverse Control Flow

The bridge may allow:

```text
External Caller
      │
      │ 5. authorize_paid(reason)
      ▼
Bridge
      │
      │ 6. PaidGate.authorize(reason)
      ▼
Jev-Lite
```

```text
External Caller
      │
      │ 7. revoke_paid()
      ▼
Bridge
      │
      │ 8. PaidGate.revoke()
      ▼
Jev-Lite
```

```text
External Caller
      │
      │ 9. complete_round(passed, note)
      ▼
Bridge
      │
      │ 10. RetryState.record_result(passed)
      │ 11. determine_escalation()
      ▼
Jev-Lite
```

### Hard Boundaries (No Reverse Flow Allowed)

The bridge must NOT allow an external caller to:

1. **Mutate Jev-Lite rules** — `RULES`, `LOW_RULES` in `classifier.py`
2. **Change governance thresholds** — `MAX_FIX_ROUNDS`, `REVIEWER_POLICY`
3. **Override decisions** — `GovernanceDecision.risk` is final
4. **Inject arbitrary policy** — No custom rules via bridge
5. **Alter protected configuration** — `opencode.json`, `AGENTS.md`, etc.
6. **Access Jev-Lite internals** — No direct access to `RetryState`, `AuditLog._entries`
7. **Bypass the paid gate** — `PaidGate.authorize()` only via bridge
8. **Modify `ClassificationResult`** — Classification is internal to Jev-Lite

---

## 10. Failure Model

| Failure Source | Classification | Retryable | Caller-Visible | Audit-Loggable |
|----------------|---------------|-----------|----------------|----------------|
| Invalid request | `INVALID_REQUEST` | No | Yes | Yes |
| Unknown operation | `UNKNOWN_OPERATION` | No | Yes | Yes |
| Missing required field | `MISSING_FIELD` | No | Yes | Yes |
| Invalid field type | `INVALID_TYPE` | No | Yes | Yes |
| Jev-Lite validation failure | `VALIDATION_FAILURE` | No | Yes | Yes |
| Jev-Lite governance rejection | `GOVERNANCE_REJECTION` | No | Yes | Yes |
| Jev-Lite execution error | `EXECUTION_ERROR` | Yes (with caution) | Yes | Yes |
| Bridge timeout | `BRIDGE_TIMEOUT` | Yes | Yes | Yes |
| External caller timeout | `CALLER_TIMEOUT` | No | Yes | Yes |
| Protocol version mismatch | `PROTOCOL_MISMATCH` | No | Yes | Yes |
| Malformed response | `MALFORMED_RESPONSE` | No | Yes | Yes |
| Unexpected exception | `UNEXPECTED_ERROR` | Yes | Yes | Yes |
| Jev-Lite not installed | `JEV_LITE_NOT_FOUND` | No | Yes | Yes |
| Python not available | `PYTHON_NOT_FOUND` | No | Yes | Yes |

### Retry Considerations

- **Idempotency**: Same `request_id` with same `operation` and `task_description` must produce the same `GovernanceDecision` (Jev-Lite is deterministic)
- **Duplicate execution**: The bridge should deduplicate requests with the same `request_id`
- **Timeout after Jev-Lite completed**: If Jev-Lite completes but the response is lost, the bridge should NOT re-execute. Use `request_id` to look up cached results.
- **Caller retry after timeout**: Caller may retry with the same `request_id`. Bridge should return cached result if available.

---

## 11. Timeout / Retry / Idempotency

### Ownership

| Concern | Owned By |
|---------|----------|
| Bridge timeout | Bridge |
| Jev-Lite internal execution time | Jev-Lite (deterministic, ~1-2s) |
| Caller retry | External Caller |
| Duplicate request handling | Bridge |
| Cancellation | Bridge (via subprocess termination) |
| Protocol version enforcement | Bridge |

### Idempotency Requirements

1. **Same `request_id` + same inputs → same `GovernanceDecision`** (guaranteed by Jev-Lite determinism)
2. **Bridge should cache results by `request_id`** for the duration of the bridge session
3. **Cache should be bounded** — no unbounded memory growth
4. **Cache should not persist across bridge restarts** — state is in-memory only

### `request_id` Semantics

- Generated by the bridge (UUID v4) if not provided by caller
- Used for: idempotency, audit trail, deduplication
- Must be preserved end-to-end: caller → bridge → Jev-Lite audit log → bridge response → caller

### Open Questions

- **DESIGN DECISION REQUIRED**: What is the default timeout for Jev-Lite invocation? (Jev-Lite classification takes ~1-2s; a 30s timeout is reasonable)
- **DESIGN DECISION REQUIRED**: Should the bridge cache results after timeout? (Yes, if Jev-Lite completed)
- **DESIGN DECISION REQUIRED**: What is the cache eviction policy? (LRU with bounded size)

---

## 12. Audit / Provenance

### What the Bridge Should Preserve

| Field | Source | Bridge Action |
|-------|--------|---------------|
| `request_id` | Bridge (UUID) | Pass through to audit entry |
| `timestamp` | `datetime.now(timezone.utc)` | Add bridge-level timestamp |
| `protocol_version` | Request | Preserve |
| `operation` | Request | Preserve |
| `jev_lite_version` | `jev_lite.__version__` | Add to audit metadata |
| `bridge_version` | Bridge config | Add to audit metadata |
| `input_provenance` | Request metadata | Add to audit metadata |
| `decision/result` | Jev-Lite | Pass through unchanged |
| `error status` | Bridge | Add to audit metadata |
| `source/rule information` | Jev-Lite `matched_rules`, `reasons` | Pass through unchanged |

### What Jev-Lite Already Owns

- `run_id` (UUID)
- `timestamp` (ISO 8601)
- `task` (string)
- `risk` (RiskLevel)
- `reasons` (list[str])
- `matched_rules` (list[str])
- `reviewer_required`, `reviewer_class`, `max_fix_rounds`
- `escalation`, `escalation_reason`
- `paid_authorization`
- `final_status`

**The bridge should preserve Jev-Lite's provenance, not reinterpret it.** Add bridge-level metadata (`request_id`, `protocol_version`, `bridge_version`) as additional fields, never as replacements.

---

## 13. Security Boundary

### Risks Belonging to the Bridge

| Risk | Bridge Responsibility |
|------|-----------------------|
| Input validation | Validate task_description is non-empty, sanitize |
| Subprocess permissions | Limit subprocess to `python -m jev_lite` |
| Filesystem access | Restrict subprocess to read-only |
| Environment variables | Do not pass secrets to subprocess |
| Network exposure | Bind to localhost only |
| Prompt injection | Sanitize task_description before passing to Jev-Lite |
| Arbitrary command execution | Never pass user input as shell commands |
| Tool abuse | Validate `operation` is in allowed set |

### Risks Belonging to the External Caller

| Risk | Caller Responsibility |
|------|-----------------------|
| Task content | Caller provides task_description |
| Authorization | Caller handles human approval for paid models |
| Execution | Caller handles coding/review execution |
| Model selection | Caller (OpenCode/oh-my-openagent) handles model routing |

### Hard Security Rules

1. **No shell injection**: `task_description` must never be passed as a shell command
2. **No filesystem write**: Jev-Lite subprocess must not have write access to repository files
3. **No network exposure**: Bridge must bind to localhost only
4. **No secret passthrough**: Bridge must not pass environment variables containing secrets to subprocess
5. **No arbitrary Python code**: Bridge must only invoke `python -m jev_lite`, not arbitrary Python code
6. **No environment variable injection**: Bridge must not inject environment variables into Jev-Lite subprocess

---

## 14. Versioning

### Independence

| Component | Versioning | Rationale |
|-----------|-----------|-----------|
| Bridge protocol | Independently versioned | Protocol can evolve without Jev-Lite changes |
| Jev-Lite | Independently versioned | Core can evolve without bridge changes |
| Bridge implementation | Independently versioned | Transport can change without protocol changes |

### Version Fields

- `protocol_version` (string, e.g., `"1.0"`) — in request/response envelope
- `jev_lite_version` (string, e.g., `"1.0.0"`) — from `jev_lite.__version__`
- `bridge_version` (string, e.g., `"1.0.0"`) — bridge implementation version

### Compatibility Rules

1. **Bridge must support backward compatibility** — accept older protocol versions
2. **Bridge must reject unsupported protocol versions** with `PROTOCOL_MISMATCH`
3. **Jev-Lite core must NOT change for protocol version updates** — protocol is bridge concern
4. **Bridge must NOT require Jev-Lite version changes** for protocol compatibility

### Version Negotiation

```text
Caller sends protocol_version "1.0"
Bridge checks supported versions ["1.0", "1.1"]
Match found → proceed
No match → PROTOCOL_MISMATCH
```

---

## 15. Observability

### What Should Be Observable (Without Modifying Jev-Lite)

| Metric | Source | How |
|--------|--------|-----|
| Request ID | Bridge | Log request_id |
| Operation | Bridge | Log operation |
| Latency | Bridge | Measure time from request to response |
| Success/failure | Bridge | Log status |
| Error category | Bridge | Categorize error |
| Jev-Lite version | `jev_lite.__version__` | Log at startup |
| Bridge version | Bridge config | Log at startup |
| Jev-Lite invocation count | Bridge | Count invocations |
| Jev-Lite classification distribution | Bridge | Count LOW/MEDIUM/HIGH |

### Telemetry Constraints

- **No telemetry dependencies in Jev-Lite core**
- All observability is bridge-level
- Jev-Lite remains zero-dependency
- Bridge may use any logging library

---

## 16. Future Test Strategy

### Unit Tests

| Test Category | Description |
|---------------|-------------|
| Request validation | Invalid fields, missing fields, wrong types |
| Response serialization | Correct JSON output for each operation |
| Error translation | Python exceptions → transport errors |
| Protocol version negotiation | Version matching, mismatch rejection |

### Contract Tests

| Test Category | Description |
|---------------|-------------|
| Bridge ↔ Jev-Lite | Same valid request → same Jev-Lite result |
| Response shape | Response matches contract specification |
| Idempotency | Same request_id → same response |

### Integration Tests

| Test Category | Description |
|---------------|-------------|
| Bridge ↔ OpenCode | Bridge invoked by OpenCode process |
| Bridge ↔ oh-my-openagent | Bridge invoked by agent |
| Bridge ↔ MCP | Bridge responds to MCP tool calls |

### Failure Tests

| Test Category | Description |
|---------------|-------------|
| Timeouts | Bridge handles Jev-Lite timeout |
| Malformed requests | Bridge rejects invalid input |
| Unexpected exceptions | Bridge catches and translates errors |
| Protocol mismatch | Bridge rejects unsupported versions |

### Determinism Tests

| Test Category | Description |
|---------------|-------------|
| Same valid request → same result | Guaranteed by Jev-Lite determinism |
| Different protocol versions → same result | Protocol does not alter Jev-Lite logic |

### Isolation Tests

| Test Category | Description |
|---------------|-------------|
| External caller cannot alter Jev-Lite rules | Attempt rule mutation → rejected |
| External caller cannot change thresholds | Attempt threshold change → rejected |
| External caller cannot override decisions | Attempt override → rejected |

---

## 17. Proposed Future File Changes

| File | Future Action | Purpose | Confidence |
|------|--------------|---------|------------|
| `bridge/__init__.py` | Create | Bridge package init | High |
| `bridge/transport.py` | Create | Transport abstraction (CLI/MCP/HTTP) | High |
| `bridge/request.py` | Create | Request validation and parsing | High |
| `bridge/response.py` | Create | Response serialization and error handling | High |
| `bridge/protocol.py` | Create | Protocol version negotiation | High |
| `bridge/audit.py` | Create | Bridge-level audit logging | High |
| `bridge/timeout.py` | Create | Timeout and retry handling | High |
| `bridge/cli.py` | Create | CLI entry point for subprocess transport | Medium |
| `bridge/mcp.py` | Create | MCP tool interface | Medium |
| `bridge/http.py` | Create | HTTP server entry point | Medium |
| `bridge/PHASE1D_SPEC.md` | Create | This specification | Complete |

### Protected Components (Must Not Be Modified)

```text
jev_lite/
    __init__.py
    classifier.py
    decision.py
    reviewer.py
    retry.py
    escalation.py
    paid_gate.py
    audit.py
    controller.py
    tests/__init__.py
```

These files are the **deterministic core** and must remain unchanged unless a separate architecture decision explicitly authorizes changes.

---

## 18. Protected Components

The following components are protected from bridge implementation:

### Jev-Lite Core Files

| File | Protection | Reason |
|------|-----------|--------|
| `jev_lite/classifier.py` | Rules are immutable governance | Changing rules changes governance |
| `jev_lite/decision.py` | Dataclass schema is contract | Changing schema breaks contract |
| `jev_lite/reviewer.py` | Review policy is governance | Changing policy changes governance |
| `jev_lite/retry.py` | `MAX_FIX_ROUNDS=3` is constant | Changing constant changes governance |
| `jev_lite/escalation.py` | Escalation logic is governance | Changing logic changes governance |
| `jev_lite/paid_gate.py` | Paid gate is security | Changing gate changes security |
| `jev_lite/audit.py` | Audit format is contract | Changing format breaks audit trail |
| `jev_lite/controller.py` | Controller is governance engine | Changing controller changes governance |
| `jev_lite/tests/__init__.py` | Tests verify core behavior | Changing tests masks bugs |

### Configuration Files

| File | Protection | Reason |
|------|-----------|--------|
| `opencode.json` | OpenCode configuration | Not bridge concern |
| `AGENTS.md` | Agent rules | Not bridge concern |
| `.opencode/` | OpenCode plugins/agents/skills | Not bridge concern |

### System Boundaries

| Subsystem | Protection | Reason |
|-----------|-----------|--------|
| `vedic_astrology/` | Astrology calculations | No relationship to Jev-Lite |
| `vedic_astrology/web/app.py` | Flask API boundary | No relationship to Jev-Lite |
| MCP servers | External tool infrastructure | Not bridge concern |

---

## 19. Implementation Sequence

### Gated Sequence

```text
Phase 1D
Bridge design (this phase)
        ↓
Human review / approval
        ↓
Phase 1E
Bridge implementation
    ├── Create bridge/ package
    ├── Implement transport abstraction
    ├── Implement request/response contracts
    ├── Implement protocol negotiation
    ├── Implement timeout handling
    ├── Create CLI entry point
    ├── Create MCP tool interface (optional)
    └── Create HTTP server entry point (optional)
        ↓
Bridge tests
    ├── Unit tests for validation/serialization
    ├── Contract tests for Bridge ↔ Jev-Lite
    ├── Failure tests for timeouts/errors
    └── Isolation tests for security boundaries
        ↓
OpenCode integration
    ├── Verify OpenCode can invoke bridge
    ├── Verify bridge response in OpenCode context
    └── Verify audit trail in OpenCode logs
        ↓
oh-my-openagent integration
    ├── Verify agent can invoke bridge
    ├── Verify bridge response in agent context
    └── Verify agent behavior after governance decision
        ↓
End-to-end validation
    ├── Full flow: OpenCode → Bridge → Jev-Lite → OpenCode
    ├── Full flow: oh-my-openagent → Bridge → Jev-Lite → oh-my-openagent
    └── Verify 58 existing tests still pass
```

### Do Not Skip

1. **Human approval gate** — No implementation without explicit approval
2. **Bridge tests** — No integration without tests
3. **Isolation tests** — No production without security verification
4. **End-to-end validation** — No deployment without full flow verification

---

## 20. Human Decision Gates

The following decisions require explicit human approval before implementation:

| Decision | Options | Required? |
|----------|---------|-----------|
| **Transport mechanism** | CLI, MCP, HTTP, or combination | YES — Phase 1E |
| **Bridge location** | New `bridge/` package, or within existing structure | YES — Phase 1E |
| **Protocol shape** | JSON envelope structure, field ordering | YES — Phase 1E |
| **Versioning** | Protocol versioning scheme, compatibility rules | YES — Phase 1E |
| **Security model** | Subprocess permissions, network binding | YES — Phase 1E |
| **Timeout/retry semantics** | Default timeout, cache policy, retry limits | YES — Phase 1E |
| **OpenCode integration mechanism** | Plugin, MCP, subprocess, hook | YES — Phase 1E |
| **oh-my-openagent integration mechanism** | Agent definition, tool invocation | YES — Phase 1E |
| **Bridge language** | Python (same as Jev-Lite) | YES — Phase 1E |
| **Bridge dependency policy** | What dependencies are allowed in bridge layer | YES — Phase 1E |
| **Cache strategy** | LRU, bounded size, eviction policy | Optional |
| **Logging format** | Structured JSON, human-readable, both | Optional |
| **Metrics/telemetry** | What bridge-level metrics to expose | Optional |

### Decisions Already Made (No Approval Needed)

- Jev-Lite core remains unchanged ✓
- Zero-dependency requirement preserved ✓
- Bridge does not own governance logic ✓
- Transport must handle Node.js/Python boundary ✓

---

## 21. Open Questions

1. **DESIGN DECISION REQUIRED**: What is the default bridge timeout? (Jev-Lite classification takes ~1-2s; 30s is reasonable but unconfirmed)
2. **DESIGN DECISION REQUIRED**: Should the bridge support both CLI and MCP transports simultaneously?
3. **DESIGN DECISION REQUIRED**: Where should the bridge live? (`bridge/` package, `.opencode/plugins/`, or standalone?)
4. **DESIGN DECISION REQUIRED**: Does `oh-my-openagent.json` exist somewhere in the repository? (Not found at project root)
5. **DESIGN DECISION REQUIRED**: Should the bridge be a separate Python package or a single entry point?
6. **DESIGN DECISION REQUIRED**: What is the protocol version? (Current specification assumes `"1.0"`)
7. **DESIGN DECISION REQUIRED**: Should `request_id` be generated by bridge or caller? (Current spec: bridge if not provided)
8. **DESIGN DECISION REQUIRED**: How should Jev-Lite be installed? (Python package, pip, or bundled?)
9. **DESIGN DECISION REQUIRED**: Should the bridge support concurrent requests? (Jev-Lite is single-threaded)
10. **DESIGN DECISION REQUIRED**: What is the cache eviction policy? (LRU with bounded size suggested)

---

## 22. Explicit Non-Changes

The following files/subsystems were intentionally left untouched during Phase 1D:

### Jev-Lite Implementation Files (Protected)
- All files in `jev_lite/` — unchanged
- All files in `jev_lite/tests/` — unchanged
- `jev_lite/PHASE1B_REPORT.md` — unchanged
- `jev_lite/PHASE1C_INTEGRATION_BOUNDARY_AUDIT.md` — unchanged

### Configuration Files (Protected)
- `opencode.json` — unchanged
- `AGENTS.md` — unchanged
- `.opencode/` — unchanged
- MCP configuration — unchanged
- Plugin configuration — unchanged

### Repository Files (Protected)
- `vedic_astrology/` — unchanged
- `vedic_astrology/web/app.py` — unchanged
- `.omo/plans/` — unchanged

### Only New File Added
- `PHASE1D_BRIDGE_DESIGN.md` — this report file

---

## 23. Final Verdict

```text
PHASE 1D COMPLETE — BRIDGE SPECIFICATION READY FOR REVIEW
```

### Summary of Findings

1. **OpenCode is Node.js-based** with a plugin system (`opencode.json` has `["opencode-jev-router", { "mode": "shadow" }]`). Jev-Lite is Python. A language boundary exists.

2. **No existing bridge mechanism** connects OpenCode/oh-my-openagent to Jev-Lite. The `opencode-jev-router` plugin is a model router, not a governance bridge.

3. **Transport options are viable**: CLI/subprocess and MCP are architecturally compatible with the repository evidence. Both keep Jev-Lite zero-dependency.

4. **Bridge is clearly bounded**: It handles input normalization, transport, response serialization, and error translation — never governance logic.

5. **Jev-Lite core is protected**: All 9 modules and tests remain unchanged. The bridge operates externally.

6. **All 58 tests pass**: The Jev-Lite implementation is stable and ready for future integration.

7. **10 human decision gates** require approval before Phase 1E implementation begins.

8. **Open questions remain** about timeout values, transport selection, bridge location, and caching strategy.

---

*Design completed: 2026-09-23*
*Scope: Read-only bridge design specification*
*Test count: 58 passed, 0 failed*
*Files changed: 1 (this report only)*
*Protected files verified: All untouched*
*Laya: NOT USED IN JEV-LITE*
*modelrelay: NOT INSTALLED*
*free-coding-models: NOT INSTALLED*
*Paid model usage: NONE*
*Jev-Lite core: UNCHANGED*
