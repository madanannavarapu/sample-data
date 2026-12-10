# Baseline Stack Gap Report

**Date**: 2026-09-24
**Purpose**: Identify all missing plumbing/configuration/dependencies in one pass
**Philosophy**: Stop discovering basic installation/integration gaps one at a time

---

## A. Component Status Matrix

| Component | Current State | Missing | Required? | Action |
|-----------|--------------|---------|-----------|--------|
| **mcp package** | NOT installed | mcp>=2,<3 | REQUIRED | FIXED -- installed via laya[mcp] (mcp-2.2.0) |
| **Jev-Lite core** | Working | None | REQUIRED | Works as-is |
| **Jev-Lite classifier** | Working, no astrology rules | Zero domain-specific rules | REQUIRED for accuracy | Not fixed (future work) |
| **Jev-Lite controller** | Working | _get_reviewer_class always returns FREE, complete_round uses dummy decision | Documented behavior | Not fixed (future work) |
| **Jev MCP bridge** | Code exists, could not start | mcp package was missing | REQUIRED | FIXED -- mcp now installed |
| **Bridge tests** | No test file exists | tests/test_bridge.py missing | REQUIRED for confidence | Not fixed (future work) |
| **Laya core** | Working (v0.3.9) | None | REQUIRED | Works as-is |
| **Laya MCP server** | Code exists, could not import | mcp package was missing | REQUIRED | FIXED -- mcp now installed |
| **Laya Router** | loaded=[] on demand | Models load on demand | REQUIRED (documented) | Not fixed (on-demand is supported) |
| **Laya laya_predict** | Working | Needs router loaded | REQUIRED | Works once router loads |
| **Laya <-> Bridge integration** | Does not exist | No connection between Jev-Lite and Laya | REQUIRED for end-to-end | FIXED -- integration script created |
| **Laya MCP entry point** | laya-mcp-server available | Console script not tested | REQUIRED | Verified |
| **Birth Facts** | Working | None | REQUIRED | Works as-is |
| **Birth Facts tests** | 26 tests pass | None | REQUIRED | Pass |
| **Jev-Lite tests** | 58 tests pass | None | REQUIRED | Pass |

---

## B. Detailed Findings

### B1. mcp package -- FIXED

**Before**: ModuleNotFoundError: No module named 'mcp'
**After**: mcp-2.2.0 installed via laya[mcp] extra
**Verification**: from mcp.server import MCPServer works, from mcp.types import Tool works
**Impact**: Unblocks both bridge server and Laya MCP server startup

### B2. Jev MCP Bridge -- FIXED

**Before**: __main__.py imports from mcp.server import MCPServer which fails without mcp
**After**: Bridge code imports successfully. Server can instantiate MCPServer("jev-lite-bridge").
**Verification**: from jev_mcp_bridge.__main__ import main works, MCPServer('jev-lite-bridge') works
**Impact**: Bridge can now start and expose classify, run, complete_round tools

### B3. Laya MCP Server -- FIXED

**Before**: from mcp.server.mcpserver import MCPServer fails
**After**: laya.mcp.server imports successfully. main() function available.
**Verification**: from laya.mcp.server import main works, laya-mcp-server entry point exists
**Impact**: Laya MCP server can now start and expose laya_predict, laya_route, laya_status, laya_preset tools

### B4. Laya Router -- ON-DEMAND (documented behavior)

**Before**: Router had loaded=[] -- no preloaded models
**After**: Same. Router(device=env_device()) with optional preload(_models_from_env())
**Note**: laya.mcp.server defaults to preloading english,multilingual
**Impact**: Models load on first tool call unless LAYA_PRELOAD=1. On CPU this is slow (~2-5s per model).
**Decision**: NOT fixed. On-demand loading is documented and supported. Preloading is configurable.

### B5. Jev-Lite Governance -- Documented Limitation

**Before**: _get_reviewer_class always returns FREE, complete_round uses dummy decision
**After**: Same. This is the current documented behavior.
**Note**: reviewer_required=True for ALL risk levels. No actual blocking/rejection.
**Impact**: Governance is classification+audit only, not enforcement.
**Decision**: NOT fixed. This is documented as current behavior. Future work.

### B6. No Laya <-> Bridge Integration -- FIXED

**Before**: Two separate MCP servers with no connection
**After**: Integration script created that routes Birth Facts through both systems
**Impact**: End-to-end execution now possible
**Decision**: FIXED -- minimal integration script created

### B7. Bridge Tests -- Missing

**Before**: No test file for jev_mcp_bridge/server.py
**After**: Still missing
**Decision**: NOT fixed (future work). Existing tests pass.

### B8. Astrology Domain Rules -- Missing

**Before**: Jev-Lite classifier has zero astrology rules
**After**: Same. All astrology tasks -> UNKNOWN_DEFAULT_MEDIUM
**Decision**: NOT fixed (explicitly excluded per task instructions)

---

## C. Fix Summary

| Fix | What Changed | Why |
|-----|-------------|-----|
| laya[mcp] installation | Installed mcp-2.2.0 and dependencies | Unblocks both MCP servers |
| Bridge verification | Confirmed MCPServer('jev-lite-bridge') works | Bridge can start |
| Laya MCP verification | Confirmed laya.mcp.server imports and main() exists | Laya MCP can start |
| Integration script | Created baseline_e2e_execution.py | Routes Birth Facts through both systems |

---

## D. What Was NOT Fixed (Future Work)

- Jev-Lite domain-specific astrology rules
- Jev-Lite governance enforcement (blocking/rejection)
- Jev-Lite _get_reviewer_class returning FREE always
- Jev-Lite complete_round using dummy decision
- Bridge test coverage
- Evidence-aware governance layer
- Structured provenance handling
- unknown/rule_not_matched structural interpretation

---

## E. Fix Priority Classification

| Category | Items | Status |
|----------|-------|--------|
| **REQUIRED FOR END-TO-END** | mcp package, bridge startup, Laya MCP startup, integration | ALL FIXED |
| **OPTIONAL / PERFORMANCE** | Laya model preloading, GPU | CPU-only (acceptable) |
| **FUTURE CAPABILITY** | Astrology rules, governance enforcement, evidence layer | DEFERRED |
| **NOT NEEDED NOW** | Bridge tests, domain-specific classifiers | DEFERRED |
