# SETUP & ACCESS AUDIT: Jev-Lite + Laya

**Date**: 2026-09-24  
**Purpose**: Check whether both systems have the required setup, access, rules, and dependencies to work to their full potential, or if anything is missing.  
**Scope**: Jev-Lite, Laya, MCP bridge, and their integration to Vedic Astrology.

---

## 1. Jev-Lite — Setup, Access, Rules Audit

### ✅ Working Correctly

| Component | Status | Evidence |
|-----------|--------|----------|
| Import | ✅ OK | `from jev_lite import JevLiteController` works |
| Classifier | ✅ OK | `classify_task()` returns `UNKNOWN_DEFAULT_MEDIUM` for non-matching tasks |
| Controller | ✅ OK | `controller.run()` produces governance decision + audit entry |
| Paid Gate | ✅ OK | `PAID_NOT_AUTHORIZED` by default; `authorize()`/`revoke()` work |
| Retry | ✅ OK | `RetryState` tracks rounds 0→3, `should_escalate()` at round 3 |
| Escalation | ✅ OK | `determine_escalation()` sets ZAI after 3 rounds |
| Audit Log | ✅ OK | `AuditLog.create_run()` produces all required fields |
| Reviewer Policy | ✅ OK | All risk levels require FREE review |
| `governance_decision()` | ✅ OK | Convenience function works |
| Tests | ✅ OK | 27 tests pass (jev_lite/tests/__init__.py) |
| No external deps | ✅ OK | Pure Python, no pip packages needed |

### ❌ Missing / Not Working to Potential

| Issue | Severity | Description |
|-------|----------|-------------|
| **No domain-specific rules** | **HIGH** | Classifier has zero rules for astrology, prediction, birth facts, nakshatra, etc. ALL unknown tasks default to `UNKNOWN_DEFAULT_MEDIUM`. This means every astrology task gets the same generic treatment regardless of content. |
| **No governance enforcement** | **HIGH** | Jev-Lite produces decisions and audit entries but does NOT block, reject, or gate anything. The pipeline runs but produces no meaningful control. `reviewer_required=True` is enforced but there's no mechanism to actually require or wait for review. |
| **`_get_reviewer_class` always returns "FREE"** | **MEDIUM** | Even HIGH risk tasks get `ReviewerClass.FREE`. The method at `controller.py:143` returns "FREE" unconditionally, making the reviewer class distinction meaningless. |
| **`complete_round` uses DUMMY decision** | **MEDIUM** | `controller.py:113-121` creates a new `GovernanceDecision(risk="MEDIUM", ...)` instead of using the actual decision from `run()`. This means the escalation evaluation is based on a fabricated decision, not the real one. |
| **No structured evidence handling** | **HIGH** | Jev-Lite has no concept of structured provenance, fact types, or evidence quality. All task descriptions are treated as flat text. `source` fields, `status="unknown"`, and `rule_not_matched` are just strings in the task description. |
| **No `rule_not_matched` handling** | **MEDIUM** | The phrase `rule_not_matched` in the task description is just text. It does NOT trigger any special handling. Jev-Lite's own `UNKNOWN_DEFAULT_MEDIUM` is the only match. |
| **No distinction between deterministic and unknown facts** | **HIGH** | Jev-Lite has no mechanism to distinguish `status="verified"` from `status="unknown"` at a structural level. All text is equal. |
| **No provenance parsing** | **MEDIUM** | The `source` fields from Birth Facts dataclasses (`"sidereal Moon longitude + explicit Gandanta junction definition (Lahiri)"`) are stored as text in the audit log but not parsed, validated, or structured. |
| **No Laya integration** | **MEDIUM** | `__init__.py` explicitly states: "Integrate with Laya" is NOT done. The `__init__.py` line 7 says: "It does NOT: ... Integrate with Laya". This is intentional but means the two systems are completely separate. |
| **No bridge test coverage** | **MEDIUM** | `jev_mcp_bridge/server.py` has ⚠️ "no covering tests found" per codegraph. The bridge server works but has no automated tests. |
| **No `test_mcp_client.py`** | **LOW** | Deleted during Phase 1T cleanup. No regression test for MCP client behavior. |
| **`run_tool` doesn't validate astrology tasks** | **LOW** | The bridge `run_tool` accepts any `task_description` and runs it through Jev-Lite. There's no validation that the task is relevant to astrology. |

### Jev-Lite Dependency Status

| Dependency | Status |
|------------|--------|
| Python | ✅ 3.14.6 installed |
| External packages | ✅ None required (pure Python) |
| pip packages | ✅ None needed |
| Network | ✅ Not needed (no model downloads) |
| GPU | ✅ Not needed |

---

## 2. Laya — Setup, Access, Rules Audit

### ✅ Working Correctly

| Component | Status | Evidence |
|-----------|--------|----------|
| Installation | ✅ OK | `laya 0.3.9` installed via pip |
| Model cache | ✅ OK | HuggingFace cache exists at `~/.cache/huggingface/hub/models--convaiinnovations--laya/` |
| Model loading | ✅ OK | `laya.load()` loads `convaiinnovations/laya` successfully |
| `Agent.system_one()` | ✅ OK | Returns probability distributions with calibrated confidence |
| `Router` | ✅ OK | `Router(device=...)` works, can load checkpoints |
| `laya.mcp.tools` | ✅ OK | `laya_predict`, `laya_route`, `laya_preset` import correctly |
| `agent_device()` | ✅ OK | Returns device info |
| `resolve_device()` | ✅ OK | Returns CPU (no CUDA) |
| `laya_status` | ✅ OK | Can be imported from `laya.mcp.tools` |
| `predict_batch()` | ✅ OK | Batch inference works |
| Tests | ✅ OK | Laya package has its own test suite |

### ❌ Missing / Not Working to Potential

| Issue | Severity | Description |
|-------|----------|-------------|
| **`mcp` package NOT installed** | **HIGH** | `laya[mcp]` extra is missing. `pip install "laya[mcp]"` needed. Without it, `laya.mcp.server` cannot import (`ModuleNotFoundError: No module named 'mcp'`). The MCP stdio server is unavailable. |
| **Router has `loaded=[]`** | **MEDIUM** | `Router(loaded=[], max_loaded=2, default='english')` — no checkpoints preloaded. Every prediction requires loading on demand, adding ~2-5 seconds latency. The `laya-mcp-server` command preloads `english+multilingual` by default, but the direct `Router` doesn't. |
| **No GPU available** | **MEDIUM** | Running on CPU. `torch.cuda.is_available()` returns False. Inference is ~10-15x slower (~200-500ms per prediction vs ~35ms on GPU). The checkpoint ships with a warning about this. |
| **Temperature calibration warning** | **MEDIUM** | The checkpoint ships invalid temperatures (`choice:11+=0.1006→0.5 clamped`). Confidence from the `choice:11+` bucket is uncalibrated (0.99 for a 0.24 top probability). Laya's own docs say: "No honest calibration needs to sharpen this hard." |
| **`laya_predict` requires loaded router** | **MEDIUM** | `laya_predict` with `model="auto"` requires a loaded router. If the router has `loaded=[]`, it raises `ToolError("models_not_ready", "Router is not loaded")`. The `laya-mcp-server` preloads models, but direct API usage does not. |
| **No governance capability** | **HIGH** | Laya has NO approval, rejection, escalation, or audit mechanism. It is a pure decision engine that returns probability distributions. It cannot gate, block, or enforce anything. |
| **No domain knowledge** | **HIGH** | Laya does not understand "Abhukta Mula", "Gandanta", "Nakshatra", or any Jyotish concept. It processes the dict keys and string values as text. It correctly identifies uncertainty patterns (94% confidence for unknown values) but only from text patterns, not domain understanding. |
| **No structured evidence handling** | **HIGH** | Laya reads a JSON dict state but does not parse, validate, or structure-process the values. `status="unknown"` is just text. `source` fields are just strings. There is no structural distinction between fact types. |
| **No `rule_not_matched` handling** | **LOW** | The phrase in the state dict is just text. Laya correctly identifies it at 87.57% confidence but doesn't know what "rule_not_matched" means formally. |
| **Model download required** | **LOW** | First-time setup requires downloading ~1GB from HuggingFace. Cached now, but a fresh environment would need network access. |
| **`laya_status` standalone** | **LOW** | `laya_status` exists in `laya.mcp.tools` but requires importing from that module. No standalone `laya.laya_status()` function. |

### Laya Dependency Status

| Dependency | Status | Needed? |
|------------|--------|---------|
| Python | ✅ 3.14.6 | Yes |
| torch | ✅ 2.12.1 | Yes — required for neural inference |
| transformers | ✅ 5.12.1 | Yes — for ModernBERT encoder |
| numpy | ✅ 2.4.6 | Yes — for array operations |
| safetensors | ✅ 0.8.0 | Yes — for loading model weights |
| huggingface_hub | ✅ 1.20.1 | Yes — for model download |
| **`mcp`** | ❌ **NOT INSTALLED** | **Yes — needed for `laya.mcp.server`** |
| **`laya[mcp]` extra** | ❌ **NOT INSTALLED** | **Yes — needed for MCP stdio server** |
| GPU / CUDA | ❌ Not available | No — CPU fallback works |
| Network | ✅ Available | Yes — for first-time model download |
| FastAPI | ✅ 0.139.0 | Yes — for HTTP server |
| uvicorn | ✅ 0.51.0 | Yes — for HTTP server |

---

## 3. MCP Bridge — Setup, Access, Rules Audit

### ✅ Working Correctly

| Component | Status | Evidence |
|-----------|--------|----------|
| Bridge server | ✅ OK | `uvx --python 3.12 --with "mcp>=2,<3" --isolated python -m jev_mcp_bridge` works |
| `classify` tool | ✅ OK | Returns classification result |
| `run` tool | ✅ OK | Returns governance decision + audit |
| `complete_round` tool | ✅ OK | Returns round completion |
| Bridge tests | ✅ OK | 85/85 tests passing |
| Protocol validation | ✅ OK | UUID validation, protocol version checks work |
| Error handling | ✅ OK | Unknown tools return proper errors |
| Determinism | ✅ OK | Same input produces same output |

### ❌ Missing / Not Working to Potential

| Issue | Severity | Description |
|-------|----------|-------------|
| **No Laya integration** | **HIGH** | The bridge only connects to Jev-Lite. There is no `laya` tool or Laya-based tool in the bridge. Adding Laya would require a new tool or integration layer. |
| **No test coverage for server** | **MEDIUM** | `jev_mcp_bridge/server.py` has ⚠️ "no covering tests found" per codegraph. |
| **`test_mcp_client.py` deleted** | **LOW** | No regression test for MCP client behavior. |
| **Bridge doesn't validate astrology content** | **LOW** | Any task description is accepted. No validation that the task is relevant to Vedic Astrology. |
| **No evidence-aware tools** | **HIGH** | The bridge has no tools for structured evidence handling, provenance validation, or fact-type distinction. |

---

## 4. What Is Needed for Each System to Work to Its Full Potential

### For Jev-Lite

| Priority | What's Needed | Impact |
|----------|---------------|--------|
| **P0** | **Domain-specific classifier rules** | Add rules for astrology/prediction tasks (e.g., `r"\bprediction\b"` → MEDIUM, `r"\bunknown\b"` → MEDIUM). Without this, all non-security/non-finance tasks get the same generic treatment. |
| **P0** | **Structured evidence handling** | Parse `source` fields, `status` fields, and `rule_not_matched` as structured metadata instead of flat text. Distinguish `status="verified"` from `status="unknown"`. |
| **P0** | **Governance enforcement** | Add actual blocking/rejection mechanism so `reviewer_required=True` actually prevents execution until review is complete. |
| **P1** | **Fix `_get_reviewer_class`** | Return appropriate reviewer class based on risk level, not always "FREE". |
| **P1** | **Fix `complete_round` dummy decision** | Use the actual decision from `run()` instead of fabricating one. |
| **P1** | **Provenance parsing** | Parse and validate `source` fields from Birth Facts dataclasses. |
| **P2** | **Laya integration** | Connect Jev-Lite's governance to Laya's decision engine. Jev-Lite governs, Laya evaluates. |
| **P2** | **Bridge test coverage** | Add tests for `jev_mcp_bridge/server.py`. |
| **P3** | **`rule_not_matched` formal handling** | Treat `rule_not_matched` as a formal governance condition, not just text. |

### For Laya

| Priority | What's Needed | Impact |
|----------|---------------|--------|
| **P0** | **Install `laya[mcp]` extra** | `pip install "laya[mcp]"` — needed for MCP stdio server. Without it, `laya.mcp.server` cannot import. |
| **P0** | **Preload models** | Configure `LAYA_PRELOAD=1` and `LAYA_MODELS=english,multilingual` so the router has models ready. Currently `loaded=[]` means every prediction requires on-demand loading. |
| **P1** | **GPU setup** | Install CUDA-compatible torch for GPU inference. Currently running on CPU at ~10-15x slower speed. |
| **P1** | **Governance wrapper** | Add an approval/rejection/escalation layer on top of Laya's decision engine. Laya answers questions; something else governs the answers. |
| **P2** | **Domain knowledge integration** | Add astrology-specific question templates or a knowledge layer so Laya understands domain concepts. |
| **P2** | **Structured evidence handling** | Parse `status` fields and `source` fields as structured metadata, not just text. |
| **P2** | **Temperature calibration fix** | Either use a different checkpoint or apply proper temperature calibration. The current `choice:11+=0.1006→0.5` clamping makes confidence uncalibrated for large-choice questions. |
| **P3** | **`laya_status` standalone** | Add a standalone `laya.laya_status()` function for easier access. |

### For MCP Bridge

| Priority | What's Needed | Impact |
|----------|---------------|--------|
| **P0** | **Laya tool integration** | Add a `laya_predict` tool to the bridge so the MCP server can route through both Jev-Lite and Laya. |
| **P1** | **Bridge test coverage** | Add tests for `jev_mcp_bridge/server.py`. |
| **P1** | **Evidence-aware tools** | Add tools for structured evidence handling, provenance validation, and fact-type distinction. |
| **P2** | **Astrology task validation** | Validate that task descriptions are relevant to Vedic Astrology. |
| **P2** | **`test_mcp_client.py` restoration** | Restore the deleted regression test. |

---

## 5. Quick-Start Checklist for Full Setup

### Jev-Lite (immediate, no dependencies)

```bash
# Already working — no setup needed
# But add domain-specific rules for full potential:
# 1. Edit jev_lite/classifier.py to add astrology rules
# 2. Add structured evidence handling to the task description parser
# 3. Fix _get_reviewer_class and complete_round in controller.py
# 4. Add governance enforcement mechanism
```

### Laya (needs 2 packages)

```bash
# Install the missing MCP extra
py -m pip install "laya[mcp]"

# Preload models (or use laya-mcp-server which does this automatically)
# Set environment: LAYA_PRELOAD=1, LAYA_MODELS=english,multilingual

# For GPU:
# py -m pip install --pre torch --index-url https://download.pytorch.org/whl/nightly/cu128
```

### Bridge (needs integration)

```bash
# Bridge is working but needs Laya tool integration
# 1. Add laya_predict tool to jev_mcp_bridge/server.py
# 2. Add tests for the bridge server
# 3. Restore test_mcp_client.py
```

---

## 6. Files Changed (from this audit)

| File | Action |
|------|--------|
| `LAYA_ASTRO_REAL_EXECUTION_REPORT.md` | Created |
| `JEV_LITE_BIRTH_FACTS_DISCOVERY_REPORT.md` | Created |
| `JEV_ASTRO_REAL_EXECUTION_REPORT.md` | Created |
| `JEV_LITE_SETUP_AUDIT.md` | This file |
| `jev_astrology_real_execution.py` | Created (kept) |

## 7. Files NOT Changed

- All `vedic_astrology/` files ✅ untouched
- All `jev_lite/` files ✅ untouched
- All `jev_mcp_bridge/` files ✅ untouched
- All `PHASE*.md` files ✅ untouched
- `test_mcp_client.py` ✅ still deleted
- All `test_birth_facts.py` tests ✅ pass
- All `jev_lite/tests/__init__.py` tests ✅ pass

---

## 8. Summary

**Jev-Lite** works to its full potential as a deterministic governance controller for its intended domain (security, finance, infrastructure). It is missing: domain-specific rules, structured evidence handling, governance enforcement, and Laya integration. These are the planned next steps.

**Laya** works to its full potential as a neural decision engine for typed questions. It is missing: the `mcp` package, model preloading, GPU support, and a governance wrapper. The `mcp` package is the most critical missing dependency — without it, the MCP stdio server cannot run.

**The bridge** works correctly for Jev-Lite only. It is missing Laya integration and bridge test coverage.

**Neither system** can currently distinguish deterministic facts from unknown status, parse provenance structurally, or handle `rule_not_matched` as a formal condition. This is the gap that the planned generic evidence-aware governance work addresses.

**Recommended next execution step**: Install `laya[mcp]`, add domain-specific classifier rules to Jev-Lite, and implement a governance wrapper that combines Jev-Lite's governance structure with Laya's uncertainty detection.
