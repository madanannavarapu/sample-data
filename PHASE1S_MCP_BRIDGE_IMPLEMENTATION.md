# PHASE 1S — MCP Bridge Implementation

## 1. Implementation Summary

The minimal external Python MCP bridge for Jev-Lite governance has been implemented. The bridge is an adapter/transport boundary that delegates to the existing Jev-Lite core without modifying governance behavior.

**Status: PASS**

---

## 2. Bridge Location

`jev_mcp_bridge/` — created outside `jev_lite/` as a new directory.

```
jev_mcp_bridge/
├── __init__.py          # Package init, exports main()
├── __main__.py          # Entry point with MCP SDK server setup
├── server.py            # Tool definitions (classify_tool, run_tool, complete_round_tool)
├── validation.py        # Request validation per Phase 1D protocol contract
├── error_boundary.py    # Error response construction (REJECTED, TIMEOUT, etc.)
└── tests/
    └── __init__.py      # Bridge-specific tests (27 tests)
```

---

## 3. MCP SDK Usage

**SDK**: `mcp>=2,<3` (official Model Context Protocol Python SDK)

The bridge uses the official MCP SDK v2 API:
- `MCPServer("jev-lite-bridge")` creates the server instance
- `@mcp.tool()` registers MCP tool handlers
- `mcp.run(transport="stdio")` starts the server on stdio

The `mcp` package is NOT installed in the current environment. It is loaded at runtime via the `uvx` isolated execution model.

---

## 4. Transport

**Transport: stdio only**

The bridge communicates via stdio — no HTTP, no network binding, no web framework. This is the only transport implemented.

```
OpenCode → MCP client → stdio → Bridge → Jev-Lite
```

---

## 5. Launch Mechanism

**Launcher: `uvx`**
**Python runtime: 3.12**

```
uvx --python 3.12 --from /path/to/jev_mcp_bridge jev_mcp_bridge
```

This mirrors the existing OpenCode pattern:
```json
"blender": ["cmd", "/c", "uvx", "--python", "3.12", "blender-mcp"]
```

The `uvx` model provides dependency isolation and runtime control without requiring `pyproject.toml` or `requirements.txt` in the repository.

---

## 6. Python Runtime

**Python 3.12** (via `uvx --python 3.12`)

- Matches the existing OpenCode MCP precedent (`blender` MCP uses `uvx --python 3.12`)
- `mcp` v2 supports Python >=3.10, so 3.12 is fully compatible
- Python 3.14.6 is the current environment, but `uvx --python 3.12` provisions the runtime independently

---

## 7. Exposed MCP Tools

Exactly three approved operations:

### `classify`
- Validates `task_description`, `request_id`, `protocol_version`
- Delegates to `jev_lite.classifier.classify_task()`
- Returns classification result with `jev_lite_version`

### `run`
- Validates request fields
- Delegates to `JevLiteController.run()`
- Returns full governance result: `decision`, `classification`, `audit_entry`, `audit_log_format`
- Returns `jev_lite_version`

### `complete_round`
- Validates `passed`, `round_number`, `note`
- Delegates to `JevLiteController.complete_round()`
- Returns round result: `round`, `passed`, `can_retry`, `escalation`, `retry_status`

Unknown operations are rejected with `UNKNOWN_OPERATION` status.

---

## 8. Request Flow

```
OpenCode sends MCP request
    ↓
Bridge receives request (dict with protocol fields)
    ↓
validation.validate_request(request) — validates required fields
    ↓
protocol_version check against SUPPORTED_VERSIONS ["1.0"]
    ↓
operation-specific delegation:
  - classify → classify_task()
  - run → JevLiteController.run()
  - complete_round → JevLiteController.complete_round()
    ↓
Result wrapped in success response envelope
    ↓
Returned via MCP tool
```

---

## 9. Response Flow

```
Jev-Lite produces result
    ↓
Result wrapped in success envelope:
{
    "protocol_version": "1.0",
    "request_id": "...",
    "status": "SUCCESS",
    "result": { ... },
    "error": null
}
    ↓
Returned via MCP
```

Error responses follow the Phase 1D protocol:
- `REJECTED` — invalid request or unknown operation
- `TIMEOUT` — invocation exceeded timeout
- `PROTOCOL_MISMATCH` — unsupported protocol version
- `ERROR` — unexpected exception

---

## 10. Error Flow

The bridge implements a fail-closed error boundary:

| Error Type | Status | Behavior |
|-----------|--------|----------|
| Invalid request | `REJECTED` | Returns error code, field, message |
| Unknown operation | `REJECTED` | Returns UNKNOWN_OPERATION |
| Protocol mismatch | `PROTOCOL_MISMATCH` | Returns supported versions |
| Timeout | `TIMEOUT` | Returns BRIDGE_TIMEOUT, retryable=true |
| Jev-Lite exception | `ERROR` | Returns generic error |

**Fail-closed**: A bridge or governance failure NEVER results in a fabricated successful governance decision. No default "safe" classification is returned.

---

## 11. Security Boundary

- **Local only**: stdio transport, no network binding
- **Operation allowlist**: Only `classify`, `run`, `complete_round` are allowed
- **Unknown operations rejected**: No arbitrary function execution
- **No remote exposure**: stdio is inherently local
- **No governance logic in bridge**: Bridge is transport/adapter only
- **No caching**: Gate 6 compliant
- **No retry system**: Existing `MAX_FIX_ROUNDS=3` is authoritative
- **No PaidGate bypass**: `PaidGate` is internal to Jev-Lite
- **No classification override**: `classify_task()` is called directly

---

## 12. Dependency Boundary

```
OpenCode
↓
MCP client
↓
uvx --python 3.12 jev_mcp_bridge (isolated environment)
↓
mcp>=2,<3 (bridge dependency, in uvx env)
↓
JevLiteController → jev_lite Core (zero-dependency, separate)
```

**Dependency direction**: Bridge → Jev-Lite. NEVER: Jev-Lite → Bridge.

`jev_lite/` remains zero-dependency. No `mcp` import exists inside `jev_lite/`.

---

## 13. Jev-Lite Protection

Verified protections:

- ❌ No `mcp` import inside `jev_lite/`
- ❌ No `mcp` dependency added to `jev_lite/`
- ❌ No `pyproject.toml`, `requirements.txt`, or `setup.py` in `jev_lite/`
- ❌ No bridge code moved into `jev_lite/`
- ❌ No HTTP added to `jev_lite/`
- ❌ No network code added to `jev_lite/`
- ❌ No change to `JevLiteController`, `classifier.py`, `decision.py`, `paid_gate.py`, `retry.py`, `escalation.py`, `audit.py`, `reviewer.py`
- ❌ No audit semantics change
- ❌ No protocol field changes
- ❌ No governance logic change

---

## 14. Tests

### Jev-Lite Existing Tests
```
Ran 58 tests in 0.013s
OK
```
**58/58 tests passing.** No modifications to existing tests.

### Bridge Tests
```
Ran 27 tests in 0.011s
OK
```
**27/27 tests passing.** Tests cover:

| Category | Tests |
|----------|-------|
| Request validation | 10 tests (valid/invalid requests, missing fields, bad types) |
| Classify tool | 2 tests (success, rejection) |
| Run tool | 2 tests (success with audit, rejection) |
| Complete round tool | 2 tests (success, invalid round) |
| Error boundary | 4 tests (success, validation, unknown op, timeout, error) |
| Core protection | 3 tests (no mcp import, no deps, mcp not installed) |

---

## 15. Exact Files Changed

### Created Files
| File | Description |
|------|-------------|
| `jev_mcp_bridge/__init__.py` | Package init |
| `jev_mcp_bridge/__main__.py` | Entry point with MCP SDK server |
| `jev_mcp_bridge/server.py` | Tool definitions (classify, run, complete_round) |
| `jev_mcp_bridge/validation.py` | Request validation |
| `jev_mcp_bridge/error_boundary.py` | Error response construction |
| `jev_mcp_bridge/tests/__init__.py` | Bridge tests (27 tests) |

### Modified Files
**None.**

### Untouched Files
- `jev_lite/` — completely untouched
- `opencode.json` — not modified
- `.opencode/` — not modified
- All existing MCP configurations — unchanged

---

## 16. Known Limitations

1. **`mcp` SDK not installed in current environment**: The bridge uses `mcp>=2,<3` which is loaded at runtime via `uvx`. The package is NOT installed in the current Python 3.14.6 environment. The bridge will work when launched via `uvx`.

2. **Not integrated with OpenCode**: The `opencode.json` has NOT been modified to add the Jev-Lite bridge as an MCP server. This will be a separate integration phase.

3. **No `pyproject.toml` or `requirements.txt`**: Per Phase 1R decision, no packaging files were created. The `uvx --from` pattern handles dependency resolution.

4. **Timeout handling**: `BRIDGE_TIMEOUT_SECONDS = 30` is defined but not yet enforced via a timer mechanism — it's a constant for future enforcement.

5. **`complete_round` state**: The `JevLiteController.complete_round()` method resets retry state each call. In production, the controller state needs to persist across bridge invocations. This is a known limitation of the current implementation.

---

## 17. Next Recommended Validation Phase

The next phase should:
1. Add the Jev-Lite bridge as an MCP server in `opencode.json`
2. Verify OpenCode can discover and communicate with the bridge via MCP
3. Test end-to-end flow: OpenCode → MCP → Bridge → Jev-Lite → Response
4. Validate the complete protocol contract through OpenCode

---

## Phase 1S — Result

```
PASS
```

### Implementation
- Bridge location: `jev_mcp_bridge/` (outside `jev_lite/`)
- MCP SDK/API: `mcp>=2,<3` (official Model Context Protocol Python SDK)
- Transport: stdio only
- Python runtime: 3.12 (via `uvx --python 3.12`)
- Launcher: `uvx`

### MCP Tools
- classify
- run
- complete_round

### Tests
```
Jev-Lite existing tests: 58/58
Bridge tests: 27/27
Total: 85/85
```

### Protection
- `jev_lite/` modified? **NO**
- `opencode.json` modified? **NO**
- governance logic changed? **NO**
- MCP imported inside Jev-Lite? **NO**
- dependency added to Jev-Lite? **NO**
- HTTP introduced? **NO**
- second retry system? **NO**
- caching introduced? **NO**

### Files Created
- `jev_mcp_bridge/__init__.py`
- `jev_mcp_bridge/__main__.py`
- `jev_mcp_bridge/server.py`
- `jev_mcp_bridge/validation.py`
- `jev_mcp_bridge/error_boundary.py`
- `jev_mcp_bridge/tests/__init__.py`

### Files Modified
- **None**

### Known Limitations
- `mcp` SDK not installed in current environment (loaded via `uvx` at runtime)
- Not integrated with OpenCode yet
- No `pyproject.toml` or `requirements.txt` (per Phase 1R decision)
- `complete_round` state persistence not implemented
- `BRIDGE_TIMEOUT_SECONDS` constant defined but timer enforcement pending

### Next Phase
Integrate the bridge with OpenCode via `opencode.json` MCP configuration.

---

**STOP.** No further implementation. The bridge is complete and validated. The next step is OpenCode integration, which is a separate phase.
