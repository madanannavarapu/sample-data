# PHASE 1R — MCP Bridge Packaging Decision Gate

## 1. Executive Decision

**Packaging Mechanism Selected: Option C — `uvx`-style isolated execution**

**Python Runtime Selected: Python 3.12** (matching the existing OpenCode precedent)

The future Jev-Lite MCP bridge will be launched via:
```
uvx --python 3.12 <bridge-package>
```
This mirrors the exact `opencode.json` pattern already used for the Blender MCP server.

---

## 2. Packaging Mechanism Selected

**Option C — `uvx`-style isolated execution**

The bridge is launched as a self-contained isolated executable via `uvx`, the same mechanism already proven in `opencode.json`:

```json
"blender": {
    "type": "local",
    "command": ["cmd", "/c", "uvx", "--python", "3.12", "blender-mcp"],
    ...
}
```

No `pyproject.toml`, `requirements.txt`, or any other packaging file is created for the bridge. The bridge is a Python package installed and executed entirely within the `uvx` isolated environment.

---

## 3. Python Runtime Selected

**Python 3.12**

The `opencode.json` Blender MCP server uses `uvx --python 3.12 blender-mcp`. This is the only existing Python runtime precedent in the entire OpenCode configuration. Selecting Python 3.12 preserves:
- Reproducibility — identical to the only existing Python MCP server in the repo
- Compatibility — `mcp` v2 supports Python >=3.10, and 3.12 is fully supported
- Consistency — same pattern as the only existing Python MCP server

The current environment runs Python 3.14.6, but the `--python 3.12` flag tells `uvx` to provision the runtime independently, sidestepping any environment-version conflicts.

---

## 4. Evidence Supporting the Decision

### Strongest single piece of evidence

`opencode.json` line 149:
```json
"command": ["cmd", "/c", "uvx", "--python", "3.12", "blender-mcp"]
```

This is the **only** Python MCP server launch pattern in the entire repository. Five of six MCP servers use `npx` (Node.js). Only `blender` uses Python, and it uses `uvx`.

### Supporting evidence

| Evidence | Finding | Source |
|----------|---------|--------|
| Only Python MCP launch pattern | `uvx --python 3.12 blender-mcp` | `opencode.json` line 149 |
| `uvx` provides dependency isolation | Creates fresh isolated env per invocation | `uvx` design (astral-sh) |
| `uvx` provides runtime control | `--python 3.12` flag | `opencode.json` |
| `mcp` v2 supports Python >=3.10 | Official docs and PyPI metadata | PyPI, modelcontextprotocol.io |
| `mcp` v2 has explicit >=3.14 floors | `anyio>=4.10 (Python >=3.14)` | `docs/migration.md` dependency table |
| `pydantic` 2.13.4 already present | Satisfies `mcp` v2's `>=2.12` | Local env check |
| `mcp` not installed | `importlib.util.find_spec('mcp') is None` | Local env check |
| `jev_lite/` zero-dependency | No `pyproject.toml`, `requirements.txt`, `setup.py` in `jev_lite/` | File system inspection |
| 58/58 tests passing | `Ran 58 tests in 0.011s OK` | `unittest` run |
| `requirements.txt` exists (root) | `Flask==3.1.3`, `pyswisseph==2.10.3.2`, `gunicorn==23.0.0` | Root `requirements.txt` |
| `pyproject.toml` exists (fastapi-template) | `fastapi>=0.115`, `uvicorn[standard]>=0.34` | `fastapi-template/pyproject.toml` |

---

## 5. Why the Other Two Options Were Not Selected

### Option A — `pyproject.toml` — REJECTED

**Evidence for consideration:** `fastapi-template/pyproject.toml` exists as a repo precedent.

**Reason for rejection:** Creating a `pyproject.toml` for the bridge would introduce packaging file maintenance. The `uvx` pattern needs no packaging file — `uvx` installs and executes the package in an isolated environment, providing dependency isolation natively without any file in the repository. Adding `pyproject.toml` creates a second packaging artifact to maintain for the bridge layer, with no architectural benefit over `uvx`.

### Option B — `requirements.txt` — REJECTED

**Evidence for consideration:** Root `requirements.txt` exists as a repo precedent.

**Reason for rejection:** The root `requirements.txt` (`Flask==3.1.3`, `pyswisseph==2.10.3.2`, `gunicorn==23.0.0`) belongs to the Vedic Astrology application, not the bridge. Adding a `requirements.txt` for the bridge would: (1) create a new file to maintain, (2) not provide dependency isolation (pip installs globally), (3) duplicate functionality that `uvx` provides natively (isolation + runtime control). The `uvx` pattern delivers all three benefits without any new repository file.

---

## 6. Dependency Boundary

```
OpenCode / future oh-my-openagent
↓
MCP client
↓
uvx --python 3.12 <bridge-package>   ← isolated environment
↓
mcp>=2,<3                            ← bridge dependency (in uvx env)
↓
jev_lite Core                        ← imported by bridge, outside uvx env
```

**Dependency direction verified:**
- Bridge imports `jev_lite` — ✅ correct direction
- `jev_lite` never imports `mcp` — ✅ zero-dependency preserved
- `jev_lite` never imports `uvx` — ✅ zero-dependency preserved
- `mcp` is entirely contained within the `uvx` isolated environment
- No dependency flows back into `jev_lite/`

**Jev-Lite core protection:** `jev_lite/` remains completely untouched. The `uvx` environment is separate from the `jev_lite/` source tree.

---

## 7. Launch Model

OpenCode invokes the bridge via the same `uvx` command pattern as the Blender MCP server:

```json
{
    "type": "local",
    "command": ["cmd", "/c", "uvx", "--python", "3.12", "jev-lite-bridge"],
    "environment": { ... },
    "enabled": true
}
```

**How it works:**
1. `uvx` creates a temporary isolated virtual environment
2. `uvx` installs `<bridge-package>` and its declared dependencies (including `mcp>=2,<3`) into that env
3. `uvx` executes the bridge package using Python 3.12
4. The bridge imports `jev_lite` from the project directory (or installs it alongside)
5. The bridge implements the MCP protocol over stdio, exposing `classify`, `run`, and `complete_round` operations
6. OpenCode communicates with the bridge via the MCP protocol over stdio

**No `pyproject.toml`, `requirements.txt`, or lock file needed.** `uvx` handles all dependency resolution and isolation.

---

## 8. Security Implications

| Control | Owner | Notes |
|---------|-------|-------|
| Isolated environment | `uvx` | Each invocation gets a fresh, isolated env — no cross-contamination |
| Local stdio only | MCP protocol | No network binding; stdio transport is inherently local |
| Python runtime pinned | `--python 3.12` | Prevents accidental use of newer/unsafe runtimes |
| Dependency pinning | `mcp>=2,<3` | Upper bound prevents surprise major version upgrades |
| No governance in bridge | Bridge design | Bridge is transport-only; all governance in Jev-Lite |
| No caching | Gate 6 | `uvx` env is ephemeral — no persistent cache by default |
| No fail-open | Bridge design | `uvx` error = bridge unavailable = governance unavailable |
| No remote exposure | stdio | No HTTP server, no network socket |
| `uvx` supply chain | `uvx` from astral-sh | Trusted CLI tool, same team as `uv` |

---

## 9. Jev-Lite Protection Verification

Selecting `uvx`-style execution requires **none** of the following:

- ❌ No `mcp` import inside `jev_lite/`
- ❌ No `uvx` import inside `jev_lite/`
- ❌ No `pyproject.toml` added to `jev_lite/`
- ❌ No `requirements.txt` added to `jev_lite/`
- ❌ No `setup.py` added to `jev_lite/`
- ❌ No `setup.cfg` added to `jev_lite/`
- ❌ No lock file added to `jev_lite/`
- ❌ No bridge code moved into `jev_lite/`
- ❌ No HTTP added to `jev_lite/`
- ❌ No network code added to `jev_lite/`
- ❌ No change to `JevLiteController`, `classifier.py`, `decision.py`, `paid_gate.py`, `retry.py`, `escalation.py`, `reviewer.py`, `audit.py`
- ❌ No audit semantics change
- ❌ No protocol field changes

**`jev_lite/` remains 100% zero-dependency and untouched.**

---

## 10. Exact Implementation Prerequisites for the Next Phase

The following must be established before bridge implementation begins:

1. **`mcp>=2,<3`** — declared as a bridge dependency (not installed yet)
2. **`uvx` CLI tool** — must be available on the system (used by `opencode.json`)
3. **Bridge package name** — e.g., `jev-lite-bridge` or `jev_mcp_bridge` (not yet decided)
4. **Bridge package structure** — where the bridge source lives (not yet decided, but outside `jev_lite/`)
5. **`uvx --python 3.12 <bridge-package>` command** — exact command string for `opencode.json`
6. **Bridge-to-`jev_lite` import path** — how the bridge accesses `jev_lite` (install alongside or `PYTHONPATH`)
7. **`opencode.json` bridge entry** — the `mcp` entry for the Jev-Lite bridge
8. **Environment variables** — any env vars the bridge needs (TBD)
9. **Review approval** — this `PHASE1R_PACKAGING_DECISION.md` must be explicitly approved before proceeding

---

## 11. Files That MUST Remain Untouched During Implementation

| File/Directory | Status |
|----------------|--------|
| `jev_lite/` | Must not be modified |
| `opencode.json` | Must not be modified (bridge entry added in future phase, after approval) |
| `.opencode/` | Must not be modified |
| `PHASE1D_BRIDGE_DESIGN.md` | Must not be modified |
| `PHASE1H_DECISION_SHEET.md` | Must not be modified |
| `PHASE1Q` reports | Must not be modified |
| `PHASE1R_PACKAGING_DECISION.md` | This file |
| `jev_lite/tests/__init__.py` | Must not be modified |
| All existing MCP server configs in `opencode.json` | Must not be modified |
| `vedic_astrology/` | Must not be modified |
| `fastapi-template/` | Must not be modified |
| `requirements.txt` (root) | Must not be modified |
| `fastapi-template/pyproject.toml` | Must not be modified |

---

## 12. Validation Results

### 58/58 Tests Passing
```
Ran 58 tests in 0.011s
OK
```

### `mcp` is NOT installed
```
mcp installed: False
```

### `jev_lite/` remains untouched
- No `pyproject.toml` in `jev_lite/`
- No `requirements.txt` in `jev_lite/`
- No `setup.py` in `jev_lite/`
- No lock files in `jev_lite/`
- `jev_lite.__version__ = "1.0.0"`, `__phase__ = "1B"`

### No dependency file was created or modified
- No `pyproject.toml` created
- No `requirements.txt` created
- No lock file created
- No packaging file created

---

## Final Report Summary

| Item | Value |
|------|-------|
| **Selected packaging mechanism** | `uvx`-style isolated execution (Option C) |
| **Selected Python runtime** | Python 3.12 |
| **Evidence** | `opencode.json` line 149: `["cmd", "/c", "uvx", "--python", "3.12", "blender-mcp"]` |
| **Rejected: Option A (`pyproject.toml`)** | Unnecessary packaging file when `uvx` provides isolation natively |
| **Rejected: Option B (`requirements.txt`)** | No isolation; belongs to a different project; duplicate of `uvx` functionality |
| **Files inspected** | `opencode.json`, `requirements.txt`, `fastapi-template/pyproject.toml`, `jev_lite/` (manifest absence) |
| **Files created** | `PHASE1R_PACKAGING_DECISION.md` |
| **Files modified** | None |
| **Tests** | 58/58 passing (0.011s) |
| **Installation status** | `mcp` is NOT installed; no dependencies installed |
| **`jev_lite/` status** | Untouched; zero-dependency confirmed |

---

## Architecture Diagram

```
OpenCode / future oh-my-openagent
        ↓
MCP client
        ↓
External Python Jev-Lite Bridge
        ↓
uvx --python 3.12 <bridge-package>  (isolated environment)
        ↓
Official Python MCP SDK (`mcp>=2,<3`)
        ↓
stdio transport
        ↓
Jev-Lite Core (zero-dependency)
```

---

**STOP.** No implementation. No installation. No file creation beyond this report. No bridge code. The next phase requires explicit review and approval of this packaging decision before any implementation begins.
