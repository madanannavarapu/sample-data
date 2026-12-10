# PHASE 1 - UNIFIED AI EXECUTION GATEWAY REPORT

## 1. Summary

The `ai_execution_gateway/` package is implemented and verified. It is a
domain-agnostic orchestration layer sitting above the existing Laya MCP server
and Jev MCP bridge. It exposes exactly three MCP operations (`health`,
`execute`, `governed_execute`), propagates correlation IDs, aggregates
execution traces, and reports downstream failures honestly. It adds no
intelligence, no rules, and no domain logic.

The gateway was smoke-tested over real MCP stdio transport against both
downstream servers: all three operations returned expected results, and the
gateway independently detected unavailable Laya and Jev servers.

## 2. Files Created

```
ai_execution_gateway/
  __init__.py      Package exports and version (1.0.0, phase 1)
  client.py        GatewayClient: mcp SDK Client wrappers for Laya and Jev
  models.py        Domain-neutral request/response dataclasses + CorrelationID
  errors.py        Gateway error boundary (5 error codes)
  trace.py         Lightweight in-memory execution trace
  router.py        GatewayRouter: validation, routing, aggregation
  server.py        MCP server entry point (MCPServer, stdio transport)
  smoke.py         Integration smoke script (real MCP transport)
test_ai_execution_gateway.py  27 focused tests (pytest)
```

No files were modified outside the gateway. Laya, Jev-Lite, the Jev MCP
bridge, the astrology engine, and all existing reports are untouched.

## 3. MCP Operations Exposed

| Operation | Purpose |
|---|---|
| `health` | Real dependency check: Laya reachable? Jev reachable? Reports each independently plus overall. |
| `execute` | Route an execution request to Laya MCP only. |
| `governed_execute` | Composed Laya + Jev path: Jev classify, Jev run, Laya status; both outputs aggregated. |

Tool schema (auto-derived by the SDK from signatures):
- `health()`
- `execute(task_description: str, correlation_id: str = None)`
- `governed_execute(task_description: str, correlation_id: str = None, coder_policy: str = "FREE-FIRST")`

## 4. Downstream Operations Used

| Gateway op | Downstream call | Server | Notes |
|---|---|---|---|
| `health` | `list_tools` (both servers) | Laya + Jev | Lightest valid MCP interaction proving responsiveness. `send_ping` was NOT used: it is deprecated/removed in mcp 2.2.0. |
| `execute` | `laya_status` | Laya | Lightest valid Laya tool with no domain payload required. |
| `governed_execute` | `classify`, then `run` | Jev | Existing Jev contract, ordering preserved. |
| `governed_execute` | `laya_status` | Laya | See deviations (Section 14). |

The gateway calls these through the existing MCP interfaces using the same
`mcp>=2,<3` SDK the project already uses (mcp 2.2.0). No downstream code was
modified.

## 5. Request/Response Contract

All responses use the domain-neutral unified envelope (dataclasses in
`models.py`):

```
correlation_id: str
operation: str              # health | execute | governed_execute
status: str                 # success | degraded | healthy | unavailable...
laya_result: dict | None
jev_result: dict | None
trace: dict                 # correlation_id, operation, entries[]
error: str | None
```

`health` additionally returns `dependencies: {laya: {status, response_time_ms},
jev: {status, response_time_ms}}`.

Example `health` response (verified in smoke run):

```json
{
  "status": "healthy",
  "dependencies": {
    "laya": {"status": "healthy", "response_time_ms": 20.4},
    "jev":  {"status": "healthy", "response_time_ms": 20.4}
  },
  "correlation_id": null
}
```

Example `execute` response (verified):

```json
{
  "correlation_id": "<32 hex chars>",
  "operation": "execute",
  "status": "success",
  "laya_result": {"device": ..., "loaded": ..., "router_ready": ..., "package_versions": ...},
  "trace": {"correlation_id": "...", "operation": "execute", "entries": [...]},
  "error": null
}
```

## 6. Correlation-ID Behavior

- Caller-supplied `correlation_id` is preserved verbatim.
- Otherwise a 32-hex UUID is generated.
- The same ID is propagated to every downstream call (verified: both Jev
  calls in `governed_execute` receive the same ID).
- The ID is returned in the gateway response and included in the trace.
- No global/static correlation ID is used.

## 7. Health Behavior

- `health` performs a real per-dependency check via `list_tools` on each
  downstream server.
- Overall status: `healthy` (both up), `degraded` (one down), `unhealthy`
  (both down).
- A running gateway process with a dead downstream is never reported fully
  healthy (verified in tests and in a real broken-server run).
- No expensive inference/classification is performed to determine health.

## 8. Error Behavior

Explicit gateway error codes (`errors.py`):

| Code | Raised when |
|---|---|
| `INVALID_REQUEST` | `task_description` empty/missing |
| `DOWNSTREAM_UNAVAILABLE` | Laya/Jev call raises a non-timeout exception |
| `DOWNSTREAM_TIMEOUT` | Laya/Jev call times out |
| `UNKNOWN_OPERATION` | Defined; raised at the MCP layer for unknown tool names |
| `PROTOCOL_MISMATCH` | Defined; reserved for downstream protocol incompatibility |

Downstream errors are not swallowed and not converted into success. In
`governed_execute`, a failed Jev/Laya leg degrades the response status and
populates `error`, while other legs still execute (partial results preserved).

## 9. Trace Behavior

Lightweight in-memory, request-scoped trace (`trace.py`), observational only:

```
correlation_id, operation, entries: [{service, operation, status, duration_ms, error}]
```

Not persisted, not a decision engine. Recorded per call in the response.

## 10. Timeouts

- Laya calls: 60s timeout; Jev calls: 30s timeout (module constants in
  `client.py`), applied via the mcp SDK's `read_timeout_seconds`.
- Timeouts are caught and mapped to `DOWNSTREAM_TIMEOUT` (execute) or a
  `degraded` leg (governed_execute).
- No retries introduced (the SDK provides none by default and none were added).

## 11. Test Results

### Session-startup fix (post-report revision)

Problem found after registering the gateway in `opencode.json`: opencode
sessions showed no gateway tools. Root cause: Laya's own MCP `initialize`
takes ~115s (HuggingFace revision check + model setup), and the gateway's
lifespan eagerly connected to Laya *before* answering its own `initialize`,
so opencode timed out and dropped the server.

Fix (all in `ai_execution_gateway/`):
- `server.py`: lifespan now spawns a background owner task for downstream
  connect/close (enter+exit paired in one task, preserving anyio
  cancel-scope correctness) and returns immediately.
- `client.py`: getters are non-creating (a request never enters a client);
  `connected` event set when connect finishes; Jev connects first (~3s) so
  it is usable while Laya starts.
- `router.py`: all three ops wait (bounded, 180s) on `connected` before
  checking downstream, so health reports real state instead of
  mislabeling warmup as "unavailable".
- Bounded shutdown: lifespan waits 10s, then cancels; worst-case process
  exit ~30s when closed during Laya warmup (terminates, does not hang).
- Bug fixed along the way: a stale duplicate `jev_healthy` definition
  shadowed the new one (called a removed helper → silent `AttributeError`
  → false "unavailable"). Verified no duplicate methods remain (AST check).

Verified: gateway answers `initialize` + `tools/list` in ~2s (was: never);
smoke PASS; 111 tests green.

### New gateway tests: 27/27 PASS

```
py -m pytest test_ai_execution_gateway.py -q
27 passed in 1.63s
```

Coverage per spec:
- Construction: 2 tests
- Correlation: 4 tests
- Health (both healthy, laya down, jev down, both down, no fabricated health): 5 tests
- Execute (reaches Laya, unaltered response, failure propagated, timeout): 4 tests
- Governed execute (both invoked, outputs aggregated, no false enforcement
  claim, partial degradation): 4 tests
- Errors (invalid request, distinct codes, shared base, unknown operation,
  protocol mismatch): 5 tests
- Domain neutrality (source scan, envelope fields): 2 tests

### Existing test suites: all green

```
py -m pytest jev_lite/tests/__init__.py test_birth_facts.py test_ai_execution_gateway.py -q
111 passed (58 Jev-Lite + 26 Birth Facts + 27 Gateway)
```

### Integration smoke (real MCP transport): PASS

```
py -m ai_execution_gateway.smoke
gateway tools: ['health', 'execute', 'governed_execute']
health: healthy (laya healthy, jev healthy)
execute: success (laya_result populated)
governed_execute: success (jev_result status=REJECTED, laya_result populated)
SMOKE PASS: health / execute / governed_execute all green over real MCP transport.
```

Note: `jev_result status=REJECTED` is Jev's own governance classification of
the sample task - the gateway forwards it verbatim and claims no enforcement.

### Real unavailability detection: PASS

```
laya-broken: {'laya': 'unavailable', 'jev': 'healthy', 'overall': 'degraded'}
jev-broken:  {'laya': 'healthy', 'jev': 'unavailable', 'overall': 'degraded'}
```

## 12. Protected-File Verification

Verified via `git status`: the only additions are `ai_execution_gateway/` and
`test_ai_execution_gateway.py`. No Laya, Jev-Lite, Jev bridge, astrology
engine, NiaDat, or report files were modified. The gateway sits above all of
them.

## 13. Syntax Validation

```
py -m py_compile ai_execution_gateway/*.py   -> OK
```

## 14. Deviations / Contract Limitations

1. **`execute` and `governed_execute` call `laya_status`, not `laya_predict`.**
   Laya's remaining tools (`laya_predict`, `laya_route`, `laya_preset`)
   require domain-shaped payloads (`state`, `questions`, `preset`). The
   gateway is domain-neutral by contract and must not construct astrological
   state, so Phase 1 routes to the one valid no-domain-input Laya tool. A
   future domain adapter can forward real payloads to `laya_predict` without
   changing the gateway.

2. **`health` uses `list_tools`, not `send_ping`.** `send_ping` is removed in
   mcp 2.2.0 (deprecation warning: "ping is removed as of 2026-07-28; the
   method only works under mode='legacy'"). `list_tools` is the lightest valid
   interaction that proves the server is responsive.

3. **`PROTOCOL_MISMATCH` is defined but not auto-detected.** The gateway
   trusts the verified downstream contracts. Automatic mismatch detection is
   deferred; the code exists so the error boundary is complete.

4. **`UNKNOWN_OPERATION` is raised at the MCP layer** (the SDK rejects unknown
   tool names before our handler runs). The error class exists and is tested.

## 15. Stop Condition

Phase 1 is complete. The gateway is registered in `opencode.json`
(`ai-execution-gateway`, command `py -m ai_execution_gateway.server`), so
any new opencode session exposes `health` / `execute` / `governed_execute`
without special instructions — callers pass plain `task_description` text.
No additional gateway features were implemented.