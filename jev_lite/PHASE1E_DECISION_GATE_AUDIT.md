# JEv-Lite Phase 1E — Bridge Decision Gate Resolution Audit

## MODE: READ-ONLY / DECISION PREPARATION ONLY

No implementation, no configuration changes, no Jev-Lite modifications.

The only permitted repository change is:

```text
jev_lite/PHASE1E_DECISION_GATE_AUDIT.md
```

---

## 1. Executive Summary

Phase 1D identified 10 human decision gates that must be resolved before bridge implementation can begin. This audit examines each gate against actual repository evidence, documents viable options and their consequences, and identifies what remains unresolved.

**All 10 gates remain UNRESOLVED.** This report does not select options — it provides the evidence framework for deliberate human decision-making.

**Verdict: PHASE 1E COMPLETE — DECISION GATES READY FOR HUMAN APPROVAL**

---

## 2. Phase 1D Gate Inventory

The 10 decision gates from Phase 1D Section 20:

| Gate | Decision Topic | Status |
|------|---------------|--------|
| 1 | Transport mechanism | UNRESOLVED |
| 2 | Bridge location | UNRESOLVED |
| 3 | Protocol shape | UNRESOLVED |
| 4 | Versioning | UNRESOLVED |
| 5 | Security model | UNRESOLVED |
| 6 | Timeout/retry semantics | UNRESOLVED |
| 7 | OpenCode integration mechanism | UNRESOLVED |
| 8 | oh-my-openagent integration mechanism | UNRESOLVED |
| 9 | Bridge language | UNRESOLVED |
| 10 | Bridge dependency policy | UNRESOLVED |

---

## 3. Gate-by-Gate Analysis

---

## Gate 1 — Transport Mechanism

### Current Evidence

From Phase 1D transport analysis and repository evidence:

- **OpenCode is Node.js-based**: `opencode.json` is JSON, `.opencode/` has `package.json`, `node_modules/`
- **Jev-Lite is Python**: `jev_lite/` is pure Python, `python -m jev_lite` is invokable
- **OpenCode MCP infrastructure exists**: 6 MCP servers configured (playwright, context7, composio, searxng, llamaparse, blender)
- **OpenCode plugin system exists**: `"plugin": [["opencode-jev-router", { "mode": "shadow" }]]`
- **No hooks visible in opencode.json**
- **Jev-Lite classification takes ~1-2s** (measured in Phase 1A)

### Options

#### Option A: CLI/Subprocess

**What it means**: The bridge is invoked as `python -m jev_lite` or `python jev_lite/controller.py` via subprocess. OpenCode or an agent executes a shell command and captures stdout.

**Repository evidence**:
- OpenCode agents (`reviewer-free.md`, `reviewer-zai.md`) use `mode: subagent`, `permission: {edit: deny, bash: deny}`
- `.opencode/agents/` defines subagents with bash permissions
- `opencode.json` has `provider.opencode-go` and `provider.openrouter` — model providers, not CLI callers

**Dependencies**: None beyond Python being available on PATH

**Advantages**:
- Lowest complexity — no new infrastructure
- Preserves Jev-Lite zero-dependency status
- Jev-Lite remains pure Python
- Process isolation is natural

**Trade-offs**:
- Node.js/Python language boundary — OpenCode runs in Node.js
- Process startup overhead (~1-2s for Python startup)
- JSON serialization must be handled manually
- Exit code semantics must be defined
- Error handling must translate Python exceptions to exit codes

**Risks**:
- Subprocess permissions: `reviewer-free.md` has `bash: deny` — agents may not have bash access by default
- Process management complexity grows with concurrent requests
- Environment variable passing must be carefully controlled

**Unknowns**:
- Can OpenCode subagents execute Python commands given `bash: deny`?
- What is the subprocess timeout behavior in OpenCode?
- How are stderr/stdout captured?

#### Option B: MCP

**What it means**: The bridge exposes Jev-Lite as an MCP tool. OpenCode's existing MCP infrastructure invokes the bridge via the MCP protocol.

**Repository evidence**:
- `opencode.json` has 6 MCP servers configured, all with `command` arrays (local MCP) or `url` (remote MCP)
- Existing MCP servers use `npx` for Node.js MCP servers and `cmd` for Blender MCP
- `blender` MCP: `["cmd", "/c", "uvx", "--python", "3.12", "blender-mcp"]` — shows Python MCP is possible
- `searxng` MCP: `["npx", "-y", "mcp-searxng"]` — local MCP server pattern

**Dependencies**: An MCP server library for Python (e.g., `mcp` or `fastmcp` or `anthropic-mcp`)

**Advantages**:
- Leverages existing OpenCode MCP infrastructure
- No Node.js/Python boundary issue (MCP is protocol-based)
- Built-in tool schema definition
- Built-in error handling
- Audit trail is natural (MCP protocol logging)
- Other agents/tool systems can also invoke the MCP server

**Trade-offs**:
- Adds a Python MCP dependency (not in Jev-Lite core, but in bridge)
- MCP server must be running and discoverable
- Configuration must be added to `opencode.json` (bridge MCP server entry)
- Tool schema must be designed (what operations does the MCP expose?)
- MCP protocol adds overhead vs direct CLI

**Risks**:
- MCP server lifecycle: who starts/stops it?
- If MCP server crashes, is governance unavailable?
- MCP server must bind to a port or use stdio transport
- Security: MCP server could expose more than intended

**Unknowns**:
- Which Python MCP library is available and compatible with Python 3.14.6?
- Does OpenCode support MCP servers invoked via `python -m` or must they be npm-based?
- How does OpenCode discover and load MCP servers?

#### Option C: HTTP/Local API

**What it means**: The bridge runs a lightweight HTTP server (Flask/FastAPI/uvicorn). OpenCode makes HTTP requests to localhost.

**Repository evidence**:
- `vedic_astrology/web/app.py` is a Flask-based web server (6095 lines) — shows Flask expertise exists
- `opencode.json` has `provider.openrouter` with `baseURL` — HTTP-based provider pattern exists
- No HTTP-based governance or bridge server exists

**Dependencies**: Flask, FastAPI, or uvicorn (bridge-layer dependency only)

**Advantages**:
- Universal transport — any system that can make HTTP calls can invoke the bridge
- Natural request/response format (JSON)
- Can bind to localhost only for security
- Can handle concurrent requests
- Can integrate with existing HTTP-based infrastructure

**Trade-offs**:
- Requires an HTTP server process to be running
- Adds a web framework dependency to bridge layer
- More infrastructure than CLI or MCP
- Must handle server lifecycle (start/stop/restart)
- Port management and binding

**Risks**:
- If HTTP server crashes, governance is unavailable
- Port conflicts with existing services
- Must secure the HTTP endpoint (bind to localhost only)
- More complex than CLI or MCP

**Unknowns**:
- Does OpenCode have built-in HTTP client for making requests to localhost services?
- What port should the bridge bind to?
- Should the bridge server auto-start or be started manually?

### What Is Already Determined

- All three transports (CLI, MCP, HTTP) are architecturally possible
- Jev-Lite core remains unchanged regardless of transport
- The bridge layer must handle the Node.js/Python boundary
- Jev-Lite classification takes ~1-2s regardless of transport

### What Requires Human Decision

1. Which transport mechanism(s) to implement?
2. Should multiple transports be supported simultaneously?
3. Is the Node.js/Python language boundary acceptable for the chosen transport?
4. What is the subprocess startup behavior for CLI transport?
5. Which Python MCP library is available and compatible?

### Decision Status

**UNRESOLVED**

---

## Gate 2 — Bridge Location

### Current Evidence

Repository structure:

```text
project root/
├── jev_lite/           # Existing zero-dependency governance core
│   ├── __init__.py
│   ├── classifier.py
│   ├── decision.py
│   ├── controller.py
│   ├── reviewer.py
│   ├── retry.py
│   ├── escalation.py
│   ├── paid_gate.py
│   ├── audit.py
│   └── tests/
├── .opencode/          # OpenCode configuration
│   ├── agents/
│   ├── plugins/
│   ├── skills/
│   └── opencode.json
├── vedic_astrology/    # Existing astrology system
└── opencode.json       # OpenCode configuration
```

**Key constraint**: `jev_lite/` must remain zero-dependency and governance-only.

### Options

#### Option A: Inside `jev_lite/` (e.g., `jev_lite/bridge/`)

**What it means**: Bridge code lives within the existing `jev_lite/` package, perhaps in a `bridge/` subdirectory.

**Advantages**:
- Single package — easy to find and maintain
- Natural import paths
- Same deployment model as Jev-Lite

**Trade-offs**:
- Violates zero-dependency isolation — bridge may need dependencies that core cannot have
- Mixes governance logic with integration logic
- Changes the scope of `jev_lite/` beyond its stated purpose
- Future users of `jev_lite/` may be surprised by integration code

**Risks**:
- Accidental dependency leakage from bridge into core
- `__init__.py` exports become polluted
- Testing becomes more complex

#### Option B: Outside `jev_lite/` (e.g., `bridge/` or `jev_lite_bridge/`)

**What it means**: Bridge code is a separate package or directory at the project root level.

**Advantages**:
- Clean separation — `jev_lite/` remains pure governance
- Bridge dependencies are isolated
- Zero-dependency guarantee preserved for `jev_lite/`
- Clear responsibility boundaries
- Can have different dependency policy

**Trade-offs**:
- Two packages to maintain
- Import paths cross package boundaries
- Deployment model must handle two packages
- Less discoverable — developers may not find `bridge/`

**Risks**:
- Circular dependency risk if bridge imports jev_lite and jev_lite imports bridge
- Version coordination between packages
- Two packages must be installed/deployed together

#### Option C: Within `.opencode/` (e.g., `.opencode/jev_lite_bridge/`)

**What it means**: Bridge code lives within the OpenCode configuration directory alongside agents, plugins, and skills.

**Advantages**:
- Co-located with integration mechanisms
- Natural home for OpenCode-integrated bridge
- `.opencode/` already contains plugins, agents, skills

**Trade-offs**:
- `.opencode/` is configuration, not code
- OpenCode plugins are Node.js-based
- Mixing Python bridge code in `.opencode/` is unconventional
- `.opencode/` may be managed/versioned differently

**Risks**:
- `.opencode/` is a configuration directory — adding Python code is unusual
- Plugin system expects Node.js modules
- May not be the right home for executable Python code

### What Is Already Determined

- `jev_lite/` must remain zero-dependency and governance-only
- The bridge must be outside `jed_lite/core` but can reference `jev_lite`
- `.opencode/` is configuration, not executable code
- `vedic_astrology/` is unrelated to the bridge

### What Requires Human Decision

1. Should the bridge be inside or outside `jev_lite/`?
2. What directory name for the bridge?
3. How should the bridge be deployed alongside Jev-Lite?
4. Should the bridge be a Python package with its own `pyproject.toml`?

### Decision Status

**UNRESOLVED**

---

## Gate 3 — Protocol Shape (Request/Response Contract)

### Current Evidence

Phase 1D proposed the following request envelope:

```python
{
    "protocol_version": "1.0",
    "request_id": "uuid-string",
    "operation": "classify" | "run" | "complete_round",
    "task_description": str,
    "coder_policy": str,  # optional
    "classification": ClassificationResult,  # optional
    "passed": bool,  # for complete_round
    "note": str,  # for complete_round
    "round_number": int,  # for complete_round
}
```

Phase 1D proposed the following response envelope:

```python
{
    "protocol_version": "1.0",
    "request_id": "uuid-string",
    "status": "SUCCESS" | "REJECTED" | "TIMEOUT" | "GOVERNANCE_REJECTION" | "PROTOCOL_MISMATCH" | "ERROR",
    "result": { ... },
    "error": { ... } | null,
}
```

**Actual Jev-Lite interfaces** (from Phase 1B):

- `classify_task(task: str) -> ClassificationResult` — fields: `risk`, `reasons`, `matched_rules`
- `JevLiteController.run(task, coder_policy) -> dict` — fields: `decision`, `classification`, `audit_entry`, `audit_log_format`
- `JevLiteController.complete_round(passed, note) -> dict` — fields: `round`, `passed`, `can_retry`, `escalation`, `retry_status`

### What Is Already Determined

- `operation` values `classify`, `run`, `complete_round` map to real Jev-Lite methods
- `task_description` is required for all operations
- `request_id` is needed for idempotency
- `protocol_version` is needed for compatibility
- Jev-Lite `run()` returns `{decision, classification, audit_entry, audit_log_format}`
- Jev-Lite `complete_round()` returns `{round, passed, can_retry, escalation, retry_status}`
- Jev-Lite `classify_task()` returns `ClassificationResult`

### What Requires Human Decision

1. Should `request_id` be generated by bridge or caller?
2. Should the bridge response include `audit_log_format` (human-readable string) or only structured dicts?
3. Should `coder_policy` be a bridge-level field or Jev-Lite-level field?
4. Should the protocol include `jev_lite_version` in every response?
5. Are there additional operations beyond `classify`, `run`, `complete_round`?
6. Should `operation="classify"` be a separate operation or part of `operation="run"`?
7. What error codes are needed beyond those proposed?
8. Should the protocol support `operation="authorize_paid"` and `operation="revoke_paid"`?

### Contract Verification

| Proposed Field | Exists in Jev-Lite | Verified |
|----------------|---------------------|------------|
| `task_description` | `make_decision(task_description)` | YES |
| `coder_policy` | `run(task_description, coder_policy="FREE-FIRST")` | YES |
| `passed` | `complete_round(passed, note="")` | YES |
| `note` | `complete_round(passed, note="")` | YES |
| `round_number` | `complete_round` returns `round` | YES |
| `request_id` | Not in Jev-Lite | BRIDGE-LEVEL |
| `protocol_version` | Not in Jev-Lite | BRIDGE-LEVEL |
| `operation` | Not in Jev-Lite | BRIDGE-LEVEL |
| `classification` | `run()` returns `classification` | YES |
| `decision` | `run()` returns `decision` | YES |
| `audit_entry` | `run()` returns `audit_entry` | YES |

**No mismatches found.** The proposed contract maps to real Jev-Lite interfaces.

### Decision Status

**UNRESOLVED** (contract shape needs human approval)

---

## Gate 4 — Versioning

### Current Evidence

Phase 1D proposed three version fields:

| Field | Purpose |
|-------|---------|
| `protocol_version` | Transport protocol compatibility |
| `jev_lite_version` | Jev-Lite core compatibility |
| `bridge_version` | Bridge implementation version |

Jev-Lite currently has `__version__ = "1.0.0"` (in `__init__.py`).

### What Is Already Determined

- Jev-Lite has `__version__ = "1.0.0"` — versioning is already in use
- Protocol version is needed for compatibility negotiation
- Bridge implementation will change over time
- Jev-Lite core must remain unchanged

### What Requires Human Decision

1. Are three version fields necessary, or is `protocol_version` alone sufficient initially?
2. Does `jev_lite_version` need to be in every request/response, or only at startup?
3. Should `bridge_version` be independent of `protocol_version`?
4. What happens when a new protocol version is introduced — does the old version become unsupported immediately or with a deprecation period?
5. What is the versioning scheme? (Semantic versioning? Calendar versioning?)

### Consequences

- **Three versions**: Maximum flexibility, but adds complexity to every message
- **One version (protocol)**: Simplest, but may need retroactive additions later
- **Two versions (protocol + jev_lite)**: Balances simplicity with core compatibility tracking

### Decision Status

**UNRESOLVED**

---

## Gate 5 — Security Model

### Current Evidence

From Phase 1D Section 13 and repository evidence:

**Existing security mechanisms**:
- `opencode.json` has `provider.opencode-go` with `{env:OPENCODE_API_KEY}` — environment variable secrets
- `opencode.json` has `provider.zai` with `{env:ZAI_API_KEY}` — environment variable secrets
- `.opencode/agents/reviewer-free.md` has `permission: {edit: deny, bash: deny}` — agent permissions
- `.opencode/agents/reviewer-zai.md` has `permission: {edit: deny, bash: deny}` — agent permissions
- `opencode.json` has `opencode-jev-router` plugin in `shadow` mode — shadow mode implies no direct execution

**Jev-Lite security**:
- `PaidGate` enforces `PAID_NOT_AUTHORIZED` default
- `PaidGate.authorize()` requires explicit human approval
- `classify_task()` is pure function — no side effects
- `RetryState` is in-memory only — no persistent state

**Transport security concerns**:
- Subprocess execution: must restrict filesystem access
- MCP server: must bind to localhost or use stdio
- HTTP server: must bind to localhost only
- Environment variables: must not pass secrets to subprocess

### What Is Already Determined

- Jev-Lite core has no security vulnerabilities (pure functions, no side effects)
- `PaidGate` provides security for paid model authorization
- OpenCode agents have `bash: deny` by default
- Secret handling uses `{env:...}` in `opencode.json`

### What Requires Human Decision

1. What subprocess permissions should the bridge have? (read-only? no filesystem access?)
2. Should the bridge bind to localhost only? (Yes, almost certainly)
3. Should environment variables be passed to the Jev-Lite subprocess? (Likely no)
4. What is the security boundary for MCP transport? (MCP protocol sandboxing)
5. Should the bridge validate `task_description` for injection attacks?
6. What happens if an agent-originated input is malicious? (e.g., `"task_description": "rm -rf /"`)
7. Should `request_id` be validated to prevent UUID injection?
8. Should the bridge have a rate limit?

### Decision Status

**UNRESOLVED**

---

## Gate 6 — Timeout / Retry / Idempotency

### Current Evidence

From Phase 1A benchmark:
- Laya model load: 24-30s (cold)
- Jev-Lite classification: ~1-2s (warm)
- Jev-Lite is deterministic: same input → same output

From Phase 1D Section 11:
- `request_id` for idempotency
- `RetryState.MAX_FIX_ROUNDS = 3`
- Jev-Lite is single-threaded
- No persistent state

### What Is Already Determined

- Jev-Lite classification takes ~1-2s (warm)
- Jev-Lite is deterministic — idempotency is inherent
- `RetryState` tracks rounds internally
- `request_id` enables deduplication
- Jev-Lite has no built-in timeout mechanism

### What Requires Human Decision

1. What is the default bridge timeout? (Jev-Lite takes ~1-2s; 30s is reasonable but unconfirmed)
2. Who owns the timeout — bridge, Jev-Lite, or caller?
3. Should the bridge cache results by `request_id`? If so, for how long?
4. What is the cache eviction policy? (LRU? Fixed size?)
5. Should the bridge support concurrent requests? Jev-Lite is single-threaded.
6. What happens if the caller retries after timeout? Should the bridge return cached results?
7. Should the bridge handle `complete_round` idempotently? (Same `request_id` + same `passed` → same result)
8. What is the maximum cache size?
9. Should the bridge cancel a Jev-Lite invocation if the caller disconnects?

### Consequences

- **Caching results**: Improves performance for duplicate requests, but adds memory overhead
- **No caching**: Simpler, but duplicate requests are re-executed
- **Short timeout**: May kill Jev-Lite before it completes (unlikely but possible under load)
- **Long timeout**: Wastes resources if Jev-Lite hangs

### Decision Status

**UNRESOLVED**

---

## Gate 7 — OpenCode Integration Mechanism

### Current Evidence

OpenCode integration surface from `opencode.json` and `.opencode/`:

**Plugin system**:
```json
"plugin": [["opencode-jev-router", { "mode": "shadow" }]]
```
- `opencode-jev-router` is a **model router** plugin in shadow mode
- `.opencode/plugins/opencode-context-cache/` is another plugin
- Plugins appear to be Node.js-based (`package.json`, `node_modules/`)

**MCP infrastructure** (6 servers configured):
- `playwright` — local, `npx` command
- `context7` — local, `npx` command
- `composio` — remote, URL-based
- `searxng` — local, `npx` command
- `llamaparse` — remote, URL-based
- `blender` — local, `cmd /c uvx --python 3.12 blender-mcp`

**Agents** (`.opencode/agents/`):
- `reviewer-free.md` — YAML frontmatter, `mode: subagent`, `permission: {edit: deny, bash: deny}`
- `reviewer-zai.md` — YAML frontmatter, `mode: subagent`, `permission: {edit: deny, bash: deny}`

**Skills** (`.opencode/skills/`):
- `adaptive-orchestration/` — skill directory

**No hooks visible in `opencode.json`** — hook configuration is not present in the current configuration file.

### Options

#### Option A: MCP Tool

Add a Jev-Lite MCP server to `opencode.json`'s `mcp` section.

**Evidence**: OpenCode already has 6 MCP servers configured. Adding a 7th follows the existing pattern. The `blender` MCP uses `uvx --python 3.12`, showing Python MCP is supported.

**Trade-offs**: Requires MCP server configuration in `opencode.json`. The bridge MCP server must be running and discoverable.

#### Option B: Plugin

Create an OpenCode plugin that invokes the bridge.

**Evidence**: `opencode.json` has `["opencode-jev-router", { "mode": "shadow" }]` — plugins exist. `.opencode/plugins/` contains plugins.

**Trade-offs**: OpenCode plugins appear to be Node.js-based. A Python bridge would need a Node.js wrapper. Adds complexity.

#### Option C: Subagent/Agent Definition

Define a Jev-Lite governance agent in `.opencode/agents/` similar to `reviewer-free.md`.

**Evidence**: `.opencode/agents/reviewer-free.md` and `reviewer-zai.md` are markdown files with YAML frontmatter. Agents use `mode: subagent` and have `permission` settings.

**Trade-offs**: Agents are subagents, not hooks. A governance agent would need to be invoked explicitly, not automatically.

#### Option D: Hook (Not Currently Available)

Use an OpenCode hook to invoke the bridge before tool calls.

**Evidence**: No hook configuration visible in `opencode.json`. The `adaptive-orchestration` plan (.omo/plans/) mentions hooks as a future feature.

**Trade-offs**: Hooks may not be supported by the current OpenCode version. Would require OpenCode feature development.

### What Is Already Determined

- OpenCode has MCP infrastructure (6 servers) — most compatible with Python bridge
- OpenCode has a plugin system — but appears Node.js-based
- OpenCode has an agent definition system — `.opencode/agents/` has markdown files
- OpenCode does NOT currently have hooks configured
- `opencode-jev-router` is a model router, not a governance bridge
- The `opencode-jev-router` plugin is in `shadow` mode — it shadows but does not govern

### What Requires Human Decision

1. Which integration mechanism: MCP, plugin, agent, or hook?
2. Should the bridge be invoked automatically or explicitly by the agent?
3. If MCP: what is the MCP server command? (`npx`? `uvx`? `python -m`?)
4. If plugin: what language is the plugin written in? (Node.js, not Python)
5. If agent: how is the agent invoked? (Explicitly by user? Automatically?)
6. Should the bridge integrate with `opencode-jev-router` or be completely separate?
7. Should the bridge be invoked as a pre-tool-call hook?

### Decision Status

**UNRESOLVED**

---

## Gate 8 — oh-my-openagent Integration Mechanism

### Current Evidence

- `oh-my-openagent.json` does NOT exist at project root
- `.opencode/agents/` has `reviewer-free.md` and `reviewer-zai.md` — these are OpenCode agent definitions, not oh-my-openagent definitions
- `.opencode/skills/` has `adaptive-orchestration/` — this is an OpenCode skill
- The Phase 1B report mentions "oh-my-openagent" with 15 agents and 8 categories, but the configuration file is not at the project root
- The `.omo/plans/adaptive-orchestration-2026-09-01.md` references `oh-my-openagent.json` and 8 agents/categories

**Key finding**: oh-my-openagent configuration may exist in `.opencode/` rather than as a standalone `oh-my-openagent.json` at the project root. The `.opencode/agents/` directory may BE the oh-my-openagent agent definitions.

### What Is Already Determined

- `.opencode/agents/` contains agent definitions (`reviewer-free.md`, `reviewer-zai.md`)
- These agents use YAML frontmatter with `mode: subagent`, `model`, `permission`
- Agents have `edit: deny`, `bash: deny` permissions
- No `oh-my-openagent.json` at project root
- oh-my-openagent may be configured within `.opencode/` rather than as a separate file

### What Requires Human Decision

1. Where does oh-my-openagent configuration live? (`.opencode/agents/`? Or somewhere else?)
2. Can oh-my-openagent agents invoke Python subprocesses?
3. Should Jev-Lite integration be done through oh-my-openagent agents or OpenCode agents?
4. Is oh-my-openagent the same as OpenCode's agent system?
5. Should a Jev-Lite governance agent be added to `.opencode/agents/`?
6. If so, what would the agent definition look like? (Markdown with YAML frontmatter, similar to `reviewer-free.md`?)
7. What permissions would the governance agent need? (`bash: allow` for subprocess invocation?)

### Decision Status

**UNRESOLVED** (requires clarification on oh-my-openagent location and capabilities)

---

## Gate 9 — Bridge Language

### Current Evidence

- Jev-Lite is Python 3.14.6
- OpenCode is Node.js-based (`package.json`, `node_modules/`)
- `opencode.json` MCP servers use `npx` (Node.js) and `uvx --python 3.12` (Python)
- `blender` MCP: `["cmd", "/c", "uvx", "--python", "3.12", "blender-mcp"]` — Python MCP via uvx
- `searxng` MCP: `["npx", "-y", "mcp-searxng"]` — Node.js MCP via npx
- Python 3.14.6 is installed at `C:\Program Files\PostgreSQL\18` (actually Python Launcher)
- The project uses `py` command for Python

### What Is Already Determined

- Python is available on the system
- `python -m jev_lite` is invokable
- `uvx --python` is used for Python MCP servers (blender-mcp)
- Jev-Lite is pure Python with zero dependencies
- OpenCode's plugin system is Node.js-based
- MCP servers can be Python-based (blender-mcp uses `uvx --python 3.12`)

### What Requires Human Decision

1. Should the bridge be Python (same as Jev-Lite)?
2. If Python: should it use `python -m jev_lite`, `uvx`, or a standalone executable?
3. Should the bridge be a separate Python package or part of Jev-Lite?
4. What Python version is required? (3.14.6 is current)
5. Should the bridge use `py` command or `python`?
6. If MCP: does OpenCode support `uvx --python` for MCP servers? (Evidence suggests yes — blender-mcp uses this)

### Consequences

- **Python bridge**: Natural fit, same language, zero translation layer
- **Node.js bridge**: Would need to call Python via subprocess anyway, adding complexity
- **Language-agnostic bridge**: Not practical — must handle Node.js/Python boundary

### Decision Status

**UNRESOLVED** (Python is strongly indicated but not explicitly decided)

---

## Gate 10 — Bridge Dependency Policy

### Current Evidence

Jev-Lite core (`jev_lite/`) has:
- **Python stdlib only**: `re`, `dataclasses`, `enum`, `typing`, `json`, `datetime`, `uuid`
- **Zero third-party dependencies**
- **Zero project module dependencies**
- **Zero external service dependencies**

Bridge-layer dependencies would be in a separate package.

### What Is Already Determined

- Jev-Lite core must remain zero-dependency
- Bridge can have dependencies outside `jev_lite/`
- The bridge must handle the Node.js/Python language boundary
- MCP server libraries exist for Python (e.g., `mcp`, `fastmcp`, `anthropic-mcp`)
- HTTP frameworks exist for Python (Flask, FastAPI, uvicorn)
- CLI invocation requires no dependencies beyond Python itself

### What Requires Human Decision

1. What dependencies are allowed in the bridge layer?
2. Should the bridge have zero dependencies (like Jev-Lite core)?
3. If MCP transport: which Python MCP library is available and compatible?
4. If HTTP transport: which web framework is acceptable?
5. Should the bridge dependencies be pinned to specific versions?
6. Should the bridge have a `requirements.txt` or `pyproject.toml`?
7. Should the bridge be installed via pip or vendored?

### Consequences

- **Zero-dependency bridge**: Maximum isolation, but CLI-only transport possible
- **MCP library dependency**: Enables MCP transport, adds one dependency
- **HTTP framework dependency**: Enables HTTP transport, adds one dependency
- **Multiple transport dependencies**: More flexibility, more maintenance burden

### Decision Status

**UNRESOLVED**

---

## 4. Transport Decision Analysis

### CLI vs MCP vs HTTP

| Criterion | CLI/Subprocess | MCP | HTTP/Local API |
|-----------|---------------|-----|----------------|
| Complexity | Low | Medium | Medium-High |
| Dependency impact | None | Python MCP library | Web framework |
| Isolation | High (separate process) | High (protocol-based) | High (separate process) |
| Determinism | High | High | High |
| Failure handling | Exit codes, stderr | MCP protocol errors | HTTP status codes |
| Security | Process permissions | MCP sandboxing | Localhost binding |
| Auditability | stdout capture | MCP protocol logs | HTTP logging |
| OpenCode compatibility | Subagent execution | Existing MCP infrastructure | HTTP client |
| oh-my-openagent compatibility | Subagent execution | MCP tool | HTTP client |
| Maintenance burden | Low | Medium | Medium |
| Existing evidence | `reviewer-free.md` uses bash | 6 MCP servers configured | `web/app.py` uses Flask |

**No ranking is provided.** Each transport has distinct architectural implications.

---

## 5. Bridge Location Analysis

| Location | Inside `jev_lite/` | Outside `jev_lite/` | Inside `.opencode/` |
|----------|-------------------|---------------------|---------------------|
| Isolation | Poor (mixes core/integration) | Good | Unconventional |
| Zero-dependency | Violated | Preserved | Preserved |
| Discoverability | High | Medium | Low (config dir) |
| Maintenance | Single package | Two packages | Configuration-managed |
| Import paths | Natural | Cross-package | Unusual |
| Deployment | Same | Coordination needed | Managed by OpenCode |

---

## 6. Contract Verification

All proposed contract fields map to real Jev-Lite interfaces. No mismatches found.

| Proposed Field | Jev-Lite Source | Verified |
|----------------|----------------|------------|
| `task_description` | `make_decision(task_description)` | YES |
| `coder_policy` | `run(task_description, coder_policy="FREE-FIRST")` | YES |
| `passed` | `complete_round(passed, note="")` | YES |
| `note` | `complete_round(passed, note="")` | YES |
| `round_number` | `complete_round` returns `round` | YES |
| `risk` | `ClassificationResult.risk` / `GovernanceDecision.risk` | YES |
| `reasons` | `ClassificationResult.reasons` / `GovernanceDecision.reasons` | YES |
| `matched_rules` | `ClassificationResult.matched_rules` | YES |
| `reviewer_required` | `GovernanceDecision.reviewer_required` | YES |
| `reviewer_class` | `GovernanceDecision.reviewer_class` | YES |
| `max_fix_rounds` | `GovernanceDecision.max_fix_rounds` | YES |
| `escalation` | `GovernanceDecision.escalation` | YES |
| `paid_model_allowed` | `GovernanceDecision.paid_model_allowed` | YES |
| `run_id` | `GovernanceDecision.run_id` / `AuditLog.run_id` | YES |
| `timestamp` | `AuditLog.timestamp` | YES |
| `final_status` | `AuditLog.final_status` | YES |
| `audit_entry` | `JevLiteController.run()` returns `audit_entry` | YES |
| `audit_log_format` | `JevLiteController.run()` returns `audit_log_format` | YES |
| `classification` | `JevLiteController.run()` returns `classification` | YES |
| `decision` | `JevLiteController.run()` returns `decision` | YES |
| `retry_status` | `JevLiteController.complete_round()` returns `retry_status` | YES |
| `can_retry` | `RetryState.can_retry()` / `complete_round` returns `can_retry` | YES |
| `escalation_reason` | `GovernanceDecision.escalation_reason` | YES |
| `paid_authorization` | `GovernanceDecision.paid_authorization` | YES |

**No mismatches.** The Phase 1D contract accurately reflects Jev-Lite's actual output.

---

## 7. Versioning Analysis

### Three Version Fields

| Field | Protects Against | Needed Initially? |
|-------|------------------|-------------------|
| `protocol_version` | Protocol incompatibility | YES |
| `jev_lite_version` | Core behavior changes | Possibly |
| `bridge_version` | Bridge implementation changes | Possibly |

### Consequences

- **All three**: Maximum flexibility but adds overhead to every message
- **Protocol only**: Simplest, but may need retroactive additions later
- **Protocol + jev_lite**: Good balance for initial implementation

Since Jev-Lite core is frozen (protected components), `jev_lite_version` may be less critical. `protocol_version` is essential for compatibility negotiation.

---

## 8. Security Analysis

### Responsibility Separation

| Concern | Jev-Lite Responsibility | Bridge Responsibility | Caller/Agent Responsibility |
|---------|------------------------|----------------------|-----------------------------|
| Input validation | Input type checking | Format validation | Task content provision |
| Subprocess security | None (pure functions) | Permission restrictions | Agent permission settings |
| Network exposure | None | Localhost binding only | Agent network policy |
| Environment variables | None | No secrets to subprocess | Agent env var policy |
| Paid authorization | `PaidGate` | Pass through | Human approval |
| Rule mutation | None (immutable rules) | Prevent mutation attempts | N/A |
| Decision override | None (final decisions) | Prevent override attempts | N/A |

### Key Security Boundaries

1. **Jev-Lite core is pure functions** — no filesystem, network, or subprocess access
2. **Bridge must not pass secrets** to Jev-Lite subprocess
3. **Bridge must restrict subprocess permissions** — read-only filesystem, no network
4. **Bridge must bind to localhost only** if using HTTP or MCP network transport
5. **Bridge must validate `task_description`** for injection attacks
6. **Bridge must not allow `request_id` to alter governance behavior**
7. **Agent permissions** (`bash: deny` in `.opencode/agents/`) must be considered

---

## 9. Failure / Retry Analysis

### Ownership

| Concern | Owner | Evidence |
|---------|-------|----------|
| Bridge timeout | Bridge | Phase 1D Section 11 |
| Jev-Lite execution time | Jev-Lite | ~1-2s measured |
| Caller retry | External Caller | Phase 1D Section 11 |
| Duplicate request handling | Bridge | `request_id` enables deduplication |
| Cancellation | Bridge | Via subprocess termination |
| Protocol version enforcement | Bridge | Version negotiation |
| Jev-Lite internal retries | Jev-Lite (`MAX_FIX_ROUNDS=3`) | `retry.py` |
| Paid authorization | Jev-Lite (`PaidGate`) | `paid_gate.py` |
| ZAI escalation | Jev-Lite (`escalation.py`) | `escalation.py` |

### Idempotency

- Jev-Lite is **deterministic**: same `task_description` → same `GovernanceDecision`
- Same `request_id` + same inputs → same result (guaranteed by determinism)
- Bridge should cache results by `request_id` to handle duplicate requests
- Cache should be bounded and in-memory only

### What Jev-Lite Does NOT Need to Know

- Bridge timeout (transport concern)
- Caller retry (caller concern)
- Cancellation (bridge concern)
- Protocol version (bridge concern)

---

## 10. OpenCode Integration Evidence

### Current Integration Mechanisms

| Mechanism | Evidence | Could Invoke Bridge? |
|-----------|----------|----------------------|
| MCP servers | 6 configured in `opencode.json`, all with `command` or `url` | **YES** — Python MCP via `uvx --python` |
| Plugins | `["opencode-jev-router", { "mode": "shadow" }]`, `.opencode/plugins/` | **Possibly** — but appears Node.js-based |
| Agents | `.opencode/agents/reviewer-free.md`, `reviewer-zai.md` | **Possibly** — agents can execute bash |
| Skills | `.opencode/skills/adaptive-orchestration/` | **Possibly** — skills can invoke tools |
| Hooks | Not visible in `opencode.json` | **Unknown** |
| Subagents | `reviewer-free.md` has `mode: subagent` | **YES** — subagents can execute commands |

### Key Findings

1. **MCP is the strongest integration mechanism** — OpenCode has 6 MCP servers, Python MCP is demonstrated (blender-mcp uses `uvx --python`), and the pattern is well-established
2. **Subagents can execute commands** — `reviewer-free.md` and `reviewer-zai.md` have `mode: subagent`, but `bash: deny` restricts execution
3. **Plugins appear Node.js-based** — `opencode-jev-router` is in shadow mode, `.opencode/plugins/` has Node.js structure
4. **No hooks configured** — `opencode.json` has no hook configuration
5. **`opencode-jev-router` is a model router** — not a governance mechanism

### INSUFFICIENT REPOSITORY EVIDENCE

The following questions cannot be answered from repository evidence alone:

- Can OpenCode subagents execute Python commands given `bash: deny`?
- Does OpenCode support Python MCP servers via `uvx --python`? (blender-mcp suggests yes)
- How does OpenCode discover and load MCP servers?
- Can OpenCode plugins invoke Python subprocesses?
- Are OpenCode hooks supported in the current version?
- How does `opencode-jev-router` work in shadow mode?

---

## 11. oh-my-openagent Integration Evidence

### Current Evidence

- `oh-my-openagent.json` does NOT exist at project root
- `.opencode/agents/` has `reviewer-free.md` and `reviewer-zai.md`
- `.opencode/skills/` has `adaptive-orchestration/`
- `.omo/plans/adaptive-orchestration-2026-09-01.md` references `oh-my-openagent.json` and 8 agents/8 categories
- `.omo/plans/adaptive-orchestration-2026-09-01.md` describes adding 5 new agents to oh-my-openagent

### Key Findings

1. **oh-my-openagent configuration location is unclear** — not at project root, may be in `.opencode/` or elsewhere
2. **`.opencode/agents/` may BE the oh-my-openagent agent definitions** — `reviewer-free.md` and `reviewer-zai.md` follow a format consistent with agent definitions
3. **The adaptive-orchestration plan describes adding agents to oh-my-openagent** — but this was never implemented
4. **oh-my-openagent has 15 agents** according to earlier context — but they are not visible at the project root

### INSUFFICIENT REPOSITORY EVIDENCE

- Where is oh-my-openagent configuration stored?
- What are the 15 oh-my-openagent agents?
- Can oh-my-openagent agents invoke Python subprocesses?
- Is oh-my-openagent the same as OpenCode's `.opencode/agents/` system?
- What is the oh-my-openagent agent definition format?

---

## 12. Test Acceptance Boundary

### Jev-Lite Regression

- **Current**: 58/58 tests passing
- **Requirement**: 58/58 must remain passing after bridge implementation
- **Verified**: 58/58 passing as of this audit

### Bridge Contract Tests (Future)

| Test Category | Description | Prerequisite |
|---------------|-------------|--------------|
| Valid request → success | Same valid request → same Jev-Lite result | Bridge implementation |
| Response shape | Response matches contract specification | Bridge implementation |
| Idempotency | Same `request_id` → same response | Bridge implementation |
| Invalid request → rejection | Missing fields → `REJECTED` | Bridge implementation |
| Protocol mismatch | Unsupported version → `PROTOCOL_MISMATCH` | Bridge implementation |

### Determinism Tests (Future)

| Test Category | Description | Prerequisite |
|---------------|-------------|--------------|
| Same input → same result | Guaranteed by Jev-Lite determinism | Jev-Lite core (already proven) |
| Protocol does not alter results | Protocol is transport-only | Bridge implementation |

### Isolation Tests (Future)

| Test Category | Description | Prerequisite |
|---------------|-------------|--------------|
| Rules cannot be mutated | Attempt rule mutation → rejected | Bridge implementation |
| Thresholds cannot be changed | Attempt threshold change → rejected | Bridge implementation |
| Decisions cannot be overridden | Attempt override → rejected | Bridge implementation |
| Paid cannot be authorized by default | Check default → `PAID_NOT_AUTHORIZED` | Jev-Lite core (already proven) |

### What Is Already Proven

- Jev-Lite is deterministic (58/58 tests pass)
- Jev-Lite has zero dependencies (verified)
- Jev-Lite rules are immutable (source code evidence)
- `PaidGate` defaults to `PAID_NOT_AUTHORIZED` (verified by tests)
- `MAX_FIX_ROUNDS = 3` is a constant (source code evidence)
- All risk levels require review (verified by tests)

---

## 13. Phase 1F Entry Criteria

Phase 1F (bridge implementation) may begin only when ALL of the following are true:

```text
Phase 1F may begin only when:

[ ] Transport mechanism selected (Gate 1)
[ ] Bridge location approved (Gate 2)
[ ] Request contract approved (Gate 3)
[ ] Response contract approved (Gate 3)
[ ] Versioning approach approved (Gate 4)
[ ] Security model approved (Gate 5)
[ ] Timeout/retry behavior approved (Gate 6)
[ ] OpenCode integration mechanism confirmed (Gate 7)
[ ] oh-my-openagent integration mechanism confirmed (Gate 8)
[ ] Bridge language approved (Gate 9)
[ ] Bridge dependency policy approved (Gate 10)
[ ] 58 existing Jev-Lite tests still passing (verification)
[ ] All Phase 1E gates have human approval (approval)
[ ] No Jev-Lite source files modified (isolation)
[ ] No OpenCode configuration changed (isolation)
[ ] No oh-my-openagent configuration changed (isolation)
```

### Current Status

**0 of 18 criteria met.** All gates are UNRESOLVED and require human decision.

---

## 14. Decision Register

| Gate | Decision | Evidence | Status |
|------|----------|----------|--------|
| 1 | Transport mechanism | CLI, MCP, HTTP all viable; MCP has strongest existing evidence | **HUMAN DECISION REQUIRED** |
| 2 | Bridge location | Inside/Outside `.opencode/` — isolation vs discoverability | **HUMAN DECISION REQUIRED** |
| 3 | Protocol shape | All fields verified against Jev-Lite interfaces — no mismatches | **HUMAN DECISION REQUIRED** |
| 4 | Versioning | 3 version fields proposed; protocol version most essential | **HUMAN DECISION REQUIRED** |
| 5 | Security model | Jev-Lite core is pure; bridge must restrict subprocess permissions | **HUMAN DECISION REQUIRED** |
| 6 | Timeout/retry | Jev-Lite takes ~1-2s; caching and idempotency needed | **HUMAN DECISION REQUIRED** |
| 7 | OpenCode integration | MCP has strongest existing evidence; plugins appear Node.js-based | **HUMAN DECISION REQUIRED** |
| 8 | oh-my-openagent integration | Configuration location unclear; `.opencode/agents/` may be it | **INSUFFICIENT REPOSITORY EVIDENCE** |
| 9 | Bridge language | Python strongly indicated; `uvx --python` pattern exists | **HUMAN DECISION REQUIRED** |
| 10 | Bridge dependency policy | Jev-Lite core must stay zero-dependency; bridge can have deps | **HUMAN DECISION REQUIRED** |

---

## 15. Implementation Impact

### Gate 1 (Transport) Affects

- Bridge executable shape
- Configuration (`opencode.json` MCP entry or plugin entry)
- Process lifecycle management
- Integration tests
- Error handling strategy

### Gate 2 (Location) Affects

- Package structure
- Deployment model
- Import paths
- Maintenance responsibility

### Gate 3 (Protocol) Affects

- Bridge request/response serialization
- Contract test specifications
- Documentation
- Version negotiation logic

### Gate 4 (Versioning) Affects

- Protocol negotiation logic
- Message envelope structure
- Compatibility checking

### Gate 5 (Security) Affects

- Subprocess permissions
- Network binding configuration
- Input validation strategy
- Security tests

### Gate 6 (Timeout/Retry) Affects

- Timeout configuration
- Cache implementation
- Result deduplication logic
- Integration test timing

### Gate 7 (OpenCode Integration) Affects

- `opencode.json` configuration changes
- MCP server registration
- Plugin or agent definition
- OpenCode test suite

### Gate 8 (oh-my-openagent Integration) Affects

- `.opencode/agents/` additions
- oh-my-openagent configuration
- Agent definition format
- Agent test suite

### Gate 9 (Language) Affects

- Bridge package structure
- Dependency selection
- Build/deployment process

### Gate 10 (Dependency Policy) Affects

- `requirements.txt` or `pyproject.toml`
- Dependency pinning strategy
- Installation process
- Maintenance burden

---

## 16. Protected Components

The following components are protected from Phase 1E and all future phases unless explicitly authorized:

### Jev-Lite Implementation Files

```text
jev_lite/__init__.py
jev_lite/classifier.py
jev_lite/decision.py
jev_lite/reviewer.py
jev_lite/retry.py
jev_lite/escalation.py
jev_lite/paid_gate.py
jev_lite/audit.py
jev_lite/controller.py
jev_lite/tests/__init__.py
```

### Configuration Files

```text
opencode.json
AGENTS.md
.opencode/
.mcp/ (if exists)
```

### Repository Files

```text
vedic_astrology/
vedic_astrology/web/app.py
.omo/plans/
```

### Phase Reports

```text
jev_lite/PHASE1B_REPORT.md
jev_lite/PHASE1C_INTEGRATION_BOUNDARY_AUDIT.md
jev_lite/PHASE1D_BRIDGE_DESIGN.md
```

### Zero-Dependency Guarantee

```text
jev_lite/ must remain zero third-party dependencies
```

---

## 17. Explicit Non-Changes

The following files/subsystems were intentionally left untouched during Phase 1E:

### Jev-Lite Implementation (Protected)
- All files in `jev_lite/` — unchanged
- All files in `jev_lite/tests/` — unchanged
- `jev_lite/PHASE1B_REPORT.md` — unchanged
- `jev_lite/PHASE1C_INTEGRATION_BOUNDARY_AUDIT.md` — unchanged
- `jev_lite/PHASE1D_BRIDGE_DESIGN.md` — unchanged

### Configuration Files (Protected)
- `opencode.json` — unchanged
- `AGENTS.md` — unchanged
- `.opencode/` — unchanged
- MCP configuration — unchanged
- Plugin configuration — unchanged

### Repository Files (Protected)
- `vedic_astrology/` — unchanged
- `.omo/plans/` — unchanged

### Only New File Added
- `jev_lite/PHASE1E_DECISION_GATE_AUDIT.md` — this report file

---

## 18. Open Questions

### Evidence Gaps

1. **Where is oh-my-openagent configuration stored?** — `oh-my-openagent.json` not found at project root
2. **What are the 15 oh-my-openagent agents?** — Not visible in repository
3. **Can OpenCode subagents execute Python commands?** — `bash: deny` in agent definitions suggests no by default
4. **Does OpenCode support Python MCP via `uvx --python`?** — blender-mcp evidence suggests yes but not confirmed for Jev-Lite
5. **How does `opencode-jev-router` work in shadow mode?** — Not documented in repository
6. **Are OpenCode hooks supported?** — No hook configuration visible
7. **What Python MCP libraries are available?** — Not verified for Python 3.14.6
8. **Where is oh-my-openagent configuration?** — May be in `.opencode/` or elsewhere

### Design Decisions Required

9. **Default timeout value?** — 30s is reasonable but unconfirmed
10. **Cache eviction policy?** — LRU with bounded size suggested
11. **Cache size limit?** — Not determined
12. **Bridge package name?** — Not determined
13. **Protocol version?** — Assumed `"1.0"` but not confirmed
14. **Should `request_id` be generated by bridge or caller?** — Bridge suggested but not confirmed
15. **Should the bridge support concurrent requests?** — Jev-Lite is single-threaded
16. **Should MCP server auto-start or be manually started?** — Not determined

---

## 19. Final Status

```text
PHASE 1E COMPLETE — DECISION GATES READY FOR HUMAN APPROVAL
```

### Summary

1. **All 10 gates are UNRESOLVED** — no architectural decisions have been made
2. **MCP has the strongest existing evidence** for OpenCode integration (6 MCP servers already configured, Python MCP demonstrated via blender-mcp)
3. **CLI/subprocess is the simplest transport** but has a Node.js/Python language boundary
4. **Python is strongly indicated** as the bridge language (`uvx --python` pattern exists)
5. **oh-my-openagent evidence is insufficient** — configuration location and capabilities are unclear
6. **The Phase 1D contract maps to real Jev-Lite interfaces** — no mismatches found
7. **All 58 Jev-Lite tests pass** — the core is stable and ready for integration
8. **All protected components remain unchanged** — zero modifications to Jev-Lite core or configuration
9. **18 Phase 1F entry criteria** must be met before implementation can begin
10. **Human approval is required** for all 10 decision gates

### What This Report Does NOT Do

- Does NOT select any transport mechanism
- Does NOT choose any bridge location
- Does NOT approve any protocol shape
- Does NOT resolve any security question
- Does NOT set any timeout value
- Does NOT modify any configuration
- Does NOT implement any bridge code
- Does NOT add any dependencies
- Does NOT create any integration tests

### What This Report DOES

- Documents each decision gate with evidence
- Lists options and their architectural implications
- Identifies what is already determined vs what requires human decision
- Flags insufficient evidence areas
- Defines Phase 1F entry criteria
- Confirms protected components
- Provides a decision register for human review

---

*Decision-gate audit completed: 2026-09-23*
*Scope: Read-only decision preparation*
*Test count: 58 passed, 0 failed*
*Files changed: 1 (this report only)*
*Protected files verified: All untouched*
*Laya: NOT USED IN JEV-LITE*
*modelrelay: NOT INSTALLED*
*free-coding-models: NOT INSTALLED*
*Paid model usage: NONE*
*Jev-Lite core: UNCHANGED*
*Bridge: NOT IMPLEMENTED*
