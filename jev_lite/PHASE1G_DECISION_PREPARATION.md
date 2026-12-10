# JEv-Lite Phase 1G — Human Decision Preparation

## MODE: DECISION PREPARATION / READ-ONLY

Do **not** implement the bridge.
Do **not** guess or select defaults.
Do **not** modify Jev-Lite source code.
Do **not** modify OpenCode configuration.
Do **not** modify oh-my-openagent configuration.
Do **not** modify MCP configuration.
Do **not** invoke Laya.
Do **not** invoke paid models.

The only permitted repository change is creation of:

```text
jev_lite/PHASE1G_DECISION_PREPARATION.md
```

---

# 1. PURPOSE

Phase 1G is currently **BLOCKED** because the required human decisions for the 10 bridge-design gates have not yet been explicitly provided.

This document prepares each gate for explicit human approval by presenting:
- The exact gate name from the existing design
- Why the decision matters
- Existing evidence from the repository/design audit
- Every documented option with advantages and disadvantages
- Dependencies on other gates
- A recommendation **only if existing evidence explicitly supports one option**

No decision is selected in this document. The human must approve each one.

---

# 2. EXISTING DESIGN RECORDS READ

The following reports were read to identify the exact 10 gates:

```text
jev_lite/PHASE1B_REPORT.md        — Implementation details, public interfaces, risk rules
jev_lite/PHASE1C_INTEGRATION_BOUNDARY_AUDIT.md — Integration boundary analysis
jev_lite/PHASE1D_BRIDGE_DESIGN.md — Bridge specification, transport analysis, 10 gates
jev_lite/PHASE1E_DECISION_GATE_AUDIT.md — Gate-by-gate analysis with evidence
jev_lite/PHASE1F_HUMAN_DECISION_MATRIX.md — Human approval matrix, decision record template
jev_lite/PHASE1G_DECISION_RECORD.md — Blocked status, no decisions provided
```

---

# 3. THE EXACT 10 GATES

Identified from `PHASE1E_DECISION_GATE_AUDIT.md` Section 2, "Phase 1D Gate Inventory":

| # | Gate Name | Status |
|---|-----------|--------|
| 1 | Transport Mechanism | UNRESOLVED |
| 2 | Bridge Location | UNRESOLVED |
| 3 | Protocol Shape | UNRESOLVED |
| 4 | Versioning | UNRESOLVED |
| 5 | Security Model | UNRESOLVED |
| 6 | Timeout/Retry/Idempotency | UNRESOLVED |
| 7 | OpenCode Integration Mechanism | UNRESOLVED |
| 8 | oh-my-openagent Integration Mechanism | UNRESOLVED |
| 9 | Bridge Language | UNRESOLVED |
| 10 | Bridge Dependency Policy | UNRESOLVED |

No gate names have been reconstructed or invented. This is the exact list from the project's own design documents.

---

# 4. GATE-BY-GATE PREPARATION

---

## Gate 1 — Transport Mechanism

### Why It Matters
The transport determines the bridge architecture, configuration, security model, and integration mechanism. All other gates depend on this choice.

### Evidence
- OpenCode is Node.js-based; Jev-Lite is Python (language boundary)
- OpenCode has 6 MCP servers configured (playwright, context7, composio, searxng, llamaparse, blender)
- Python MCP demonstrated via `uvx --python 3.12 blender-mcp`
- OpenCode agents use `mode: subagent` with `bash: deny` by default
- OpenCode has a plugin system but plugins appear Node.js-based
- No hooks configured in `opencode.json`
- `vedic_astrology/web/app.py` is Flask-based (HTTP expertise exists)
- Jev-Lite classification takes ~1-2s (warm)
- Phase 1E: "MCP has the strongest existing evidence"

### Option A — CLI/Subprocess

**Description**: Bridge invoked as `python -m jev_lite` via subprocess. OpenCode or an agent executes a shell command and captures stdout.

**Advantages**: Lowest complexity, no new infrastructure, preserves zero-dependency status, natural process isolation, no protocol overhead

**Disadvantages**: Node.js/Python language boundary, ~1-2s process startup overhead, manual JSON serialization, exit code semantics must be defined, `bash: deny` may block execution

**Risks**: Subprocess permissions may not allow bash execution, process management complexity with concurrent requests, environment variable passing must be controlled

**Unknowns**: Can OpenCode subagents execute Python with `bash: deny`? What is subprocess timeout behavior?

### Option B — MCP

**Description**: Bridge exposes Jev-Lite as an MCP tool. OpenCode's existing MCP infrastructure invokes it via the MCP protocol.

**Advantages**: Leverages existing MCP infrastructure (6 servers), no Node.js/Python boundary issue (protocol-based), built-in tool schema/error handling/audit trail, Python MCP pattern proven via `uvx --python`

**Disadvantages**: Adds a Python MCP dependency, MCP server lifecycle management, configuration must be added to `opencode.json`, MCP protocol overhead vs direct CLI, server crash = governance unavailable

**Risks**: MCP server must bind to port or use stdio, security exposure if not restricted, lifecycle management complexity

**Unknowns**: Which Python MCP library is compatible with Python 3.14.6? Does OpenCode support `python -m` MCP servers? How does OpenCode discover MCP servers?

### Option C — HTTP/Local API

**Description**: Bridge runs a lightweight HTTP server. OpenCode makes HTTP requests to localhost.

**Advantages**: Universal transport (any HTTP client can invoke), natural JSON request/response format, concurrent request handling, can integrate with existing HTTP infrastructure, Flask expertise exists in repository

**Disadvantages**: Requires a running HTTP server process, adds a web framework dependency, more infrastructure than CLI or MCP, server lifecycle management, port conflicts possible

**Risks**: HTTP server crash = governance unavailable, must secure endpoint (localhost only), more complex than CLI or MCP

**Unknowns**: Does OpenCode have a built-in HTTP client for localhost services? What port should the bridge bind to? Should the server auto-start or be manual?

### Dependencies
- Gate 2 (Bridge Location) — partially depends on transport choice
- Gate 5 (Security Model) — depends on transport choice
- Gate 6 (Timeout/Retry) — depends on transport choice
- Gate 7 (OpenCode Integration) — depends on transport choice
- Gate 9 (Bridge Language) — may depend on transport choice
- Gate 10 (Dependency Policy) — depends on transport choice

### Recommended Option

**NO EVIDENCE-BASED RECOMMENDATION**

Phase 1E states: "MCP has the strongest existing evidence" but this is a statement about existing infrastructure, not a recommendation to choose MCP. Each option has distinct architectural implications that only the human can weigh.

---

## Gate 2 — Bridge Location

### Why It Matters
The location determines package structure, deployment model, dependency isolation, and maintenance responsibility.

### Evidence
- `jev_lite/` must remain zero-dependency and governance-only
- `.opencode/` is configuration, not executable code
- `.opencode/plugins/` contains Node.js-based plugins
- `.opencode/agents/` contains agent definition markdown files
- `.opencode/skills/` contains skill directories
- `vedic_astrology/` is unrelated
- Bridge can reference `jev_lite` but must not mix with it

### Option A — Inside `jev_lite/` (e.g., `jev_lite/bridge/`)

**Description**: Bridge code lives within the existing `jev_lite/` package.

**Advantages**: Single package, easy to find and maintain, natural import paths, same deployment model

**Disadvantages**: Violates zero-dependency isolation, mixes governance with integration, changes `jev_lite/` scope beyond its stated purpose

**Risks**: Accidental dependency leakage into core, `__init__.py` exports become polluted, testing becomes more complex

### Option B — Outside `jev_lite/` (e.g., `bridge/` or `jev_lite_bridge/`)

**Description**: Separate package at project root level.

**Advantages**: Clean separation, zero-dependency guarantee preserved, clear responsibility boundaries, can have different dependency policy

**Disadvantages**: Two packages to maintain, cross-package imports, deployment coordination needed, less discoverable

**Risks**: Circular dependency potential, version coordination needed, two packages must be installed/deployed together

### Option C — Inside `.opencode/` (e.g., `.opencode/jev_lite_bridge/`)

**Description**: Bridge code lives within OpenCode configuration directory.

**Advantages**: Co-located with integration mechanisms, natural home for OpenCode-integrated bridge

**Disadvantages**: `.opencode/` is configuration, not code, OpenCode plugins are Node.js-based, unconventional for Python code

**Risks**: `.opencode/` is a configuration directory, plugin system expects Node.js modules, may not be the right home for executable Python code

### Dependencies
- Partially depends on Gate 1 (transport choice affects location)
- Affects Gate 7 (OpenCode integration — location determines configuration path)

### Recommended Option

**NO EVIDENCE-BASED RECOMMENDATION**

Each location has a clear trade-off between isolation and discoverability. The zero-dependency guarantee of `jev_lite/` rules out Option A unless the bridge has zero dependencies itself, but this cannot be assumed.

---

## Gate 3 — Protocol Shape

### Why It Matters
The protocol defines how OpenCode/oh-my-openagent and Jev-Lite exchange governance data. Every integration test and contract test depends on this shape.

### Evidence
- Phase 1D proposed a request envelope with `protocol_version`, `request_id`, `operation`, `task_description`, `coder_policy`, etc.
- Phase 1D proposed a response envelope with `protocol_version`, `request_id`, `status`, `result`, `error`
- **All proposed fields verified against real Jev-Lite interfaces — no mismatches found**
- `operation` values `classify`, `run`, `complete_round` map to real Jev-Lite methods
- Jev-Lite `run()` returns `{decision, classification, audit_entry, audit_log_format}`
- Jev-Lite `complete_round()` returns `{round, passed, can_retry, escalation, retry_status}`
- `request_id` and `protocol_version` are bridge-level fields (not in Jev-Lite)
- Phase 1E: Contract has zero mismatches

### Option A — Full Protocol with All Proposed Fields

**Description**: Use the complete Phase 1D proposed contract with all request and response fields.

**Advantages**: Maximum compatibility, future-proof, all fields verified against Jev-Lite interfaces

**Disadvantages**: Larger message size, more fields to implement and test

### Option B — Minimal Protocol

**Description**: Use only the fields strictly required for the first implementation.

**Advantages**: Smaller messages, simpler implementation, faster to implement

**Disadvantages**: May need retroactive additions later, less future-proof

### Option C — Protocol with `jev_lite_version` in Every Response

**Description**: Add `jev_lite_version` field to every response envelope.

**Advantages**: Core compatibility tracking on every message, immediate detection of core version changes

**Disadvantages**: Additional field in every response, slightly larger messages

### Dependencies
- Affects Gate 4 (Versioning) — protocol version field must match
- Affects Test/Acceptance Boundary — contract tests depend on protocol shape

### Recommended Option

**NO EVIDENCE-BASED RECOMMENDATION**

The Phase 1E contract verification confirmed zero mismatches, but this proves the proposed contract is valid — it does not recommend any particular shape over another.

---

## Gate 4 — Versioning

### Why It Matters
Versioning ensures protocol compatibility as the bridge and Jev-Lite evolve over time.

### Evidence
- Jev-Lite has `__version__ = "1.0.0"` (in `__init__.py`)
- Protocol version is needed for compatibility negotiation
- Bridge implementation will change over time
- Jev-Lite core must remain unchanged (protected)
- Phase 1D proposed three version fields: `protocol_version`, `jev_lite_version`, `bridge_version`

### Option A — Three Version Fields

**Description**: Include `protocol_version`, `jev_lite_version`, and `bridge_version` in every message.

**Advantages**: Maximum flexibility, clear compatibility tracking for each component

**Disadvantages**: Adds complexity to every message, three version fields to manage and verify

### Option B — Protocol Version Only

**Description**: Use only `protocol_version`.

**Advantages**: Simplest, smallest message footprint, easiest to implement

**Disadvantages**: May need retroactive additions for core compatibility tracking later

### Option C — Protocol + Jev-Lite Version

**Description**: Use `protocol_version` and `jev_lite_version`.

**Advantages**: Balances simplicity with core compatibility tracking

**Disadvantages**: Bridge version not explicitly tracked per message

### Dependencies
- Affects Gate 3 (Protocol Shape) — version fields are part of the protocol
- Affects Test/Acceptance Boundary — version compatibility tests

### Recommended Option

**NO EVIDENCE-BASED RECOMMENDATION**

Phase 1E analysis noted that "since Jev-Lite core is frozen (protected components), `jev_lite_version` may be less critical" — but this is an observation, not a recommendation. The core is frozen now, but future changes to the core could require version tracking.

---

## Gate 5 — Security Model

### Why It Matters
The bridge sits between OpenCode/oh-my-openagent (which may have broad access) and Jev-Lite (which must remain deterministic and immutable). Security failures could compromise governance integrity.

### Evidence
- Jev-Lite core has no security vulnerabilities (pure functions, no side effects)
- `PaidGate` enforces `PAID_NOT_AUTHORIZED` default
- OpenCode agents have `permission: {edit: deny, bash: deny}` by default
- Secret handling uses `{env:...}` in `opencode.json`
- `opencode-jev-router` plugin is in `shadow` mode
- Subprocess execution must restrict filesystem access
- Bridge must bind to localhost only if using network transport
- Bridge must not pass secrets to Jev-Lite subprocess
- Bridge must validate `task_description` for injection attacks
- Jev-Lite rules are immutable (source code evidence)
- `PaidGate` defaults to `PAID_NOT_AUTHORIZED` (verified by tests)

### Option A — Maximum Restriction

**Description**: Read-only filesystem, no network, no environment variables to subprocess, localhost binding only, input validation, rate limiting.

**Advantages**: Maximum security, Jev-Lite integrity guaranteed, no secret leakage possible

**Disadvantages**: May be overly restrictive for some use cases, rate limiting may block legitimate concurrent requests

### Option B — Balanced Restriction

**Description**: Read-only filesystem, localhost binding, no secrets passed, input validation, no rate limiting initially.

**Advantages**: Balanced security and usability, no rate limiting overhead initially

**Disadvantages**: Rate limiting absent initially

### Option C — Minimal Restriction

**Description**: Basic subprocess isolation, localhost binding, input validation.

**Advantages**: Simplest security model, minimal overhead

**Disadvantages**: Less protection against misuse, no rate limiting

### Dependencies
- Depends on Gate 1 (transport choice determines security surface)
- Affects Gate 6 (timeout/retry — security may influence timeout values)

### Recommended Option

**NO EVIDENCE-BASED RECOMMENDATION**

Phase 1E identified key security boundaries (Jev-Lite is pure functions, no secrets, localhost binding) but did not select a specific restriction level. The choice depends on threat model assessment.

---

## Gate 6 — Timeout/Retry/Idempotency

### Why It Matters
These behaviors determine user experience, resource usage, and reliability of the governance system.

### Evidence
- Jev-Lite classification takes ~1-2s (warm)
- Jev-Lite is deterministic — same input → same output
- `RetryState.MAX_FIX_ROUNDS = 3`
- Jev-Lite is single-threaded
- Jev-Lite has no built-in timeout mechanism
- `request_id` enables deduplication
- Bridge should cache results by `request_id` for duplicate requests
- Cache should be bounded and in-memory only
- Jev-Lite internal retries handled by `RetryState` and `escalation.py`
- Phase 1E: "Jev-Lite takes ~1-2s; caching and idempotency needed"

### Option A — Caching Enabled

**Description**: Bridge caches results by `request_id` with bounded LRU eviction.

**Advantages**: Duplicate requests return cached results instantly, reduces Jev-Lite load, better user experience

**Disadvantages**: Memory overhead, cache invalidation complexity, cache size must be bounded

### Option B — No Caching

**Description**: Every request is executed by Jev-Lite.

**Advantages**: Simplest, no cache management, guaranteed freshness

**Disadvantages**: Duplicate requests are re-executed, slightly higher latency under repeated requests

### Option C — Caching with Short TTL

**Description**: Cache results for a configurable time period.

**Advantages**: Balances performance and freshness, configurable behavior

**Disadvantages**: TTL configuration needed, stale results possible within TTL window

### Dependencies
- Depends on Gate 1 (transport affects timeout behavior)
- Affects Gate 5 (security may influence timeout and retry)

### Recommended Option

**NO EVIDENCE-BASED RECOMMENDATION**

Phase 1E confirmed Jev-Lite is deterministic (idempotency is inherent) and that caching could improve performance for duplicate requests, but the choice between caching and no caching depends on usage patterns that have not been established.

---

## Gate 7 — OpenCode Integration Mechanism

### Why It Matters
OpenCode is the primary platform that will invoke Jev-Lite governance. The integration mechanism determines configuration, invocation pattern, and maintenance responsibility.

### Evidence
- OpenCode has 6 MCP servers configured (playwright, context7, composio, searxng, llamaparse, blender)
- Python MCP demonstrated via `uvx --python 3.12 blender-mcp`
- OpenCode has a plugin system (`opencode-jev-router` in shadow mode)
- Plugins appear Node.js-based
- `.opencode/agents/` has `reviewer-free.md` and `reviewer-zai.md` with `mode: subagent`
- Agents have `permission: {edit: deny, bash: deny}`
- `.opencode/skills/` has `adaptive-orchestration/`
- No hooks visible in `opencode.json`
- `opencode-jev-router` is a model router, not a governance mechanism
- Phase 1E: "MCP has the strongest existing evidence for OpenCode integration"

### Option A — MCP Tool

**Description**: Add a Jev-Lite MCP server to `opencode.json`'s `mcp` section.

**Advantages**: Leverages existing MCP infrastructure (6 servers), Python MCP pattern proven via `uvx --python`, built-in schema/error handling/audit trail, other agents/tool systems can also invoke the MCP server

**Disadvantages**: MCP server lifecycle management, configuration in `opencode.json`, dependency on MCP library, server crash = governance unavailable

**Unknowns**: Which Python MCP library is compatible with Python 3.14.6? Does OpenCode support `python -m` MCP servers?

### Option B — Plugin

**Description**: Create an OpenCode plugin that invokes the bridge.

**Advantages**: Follows existing plugin pattern

**Disadvantages**: Plugins appear Node.js-based, Python bridge would need Node.js wrapper, adds complexity

**Unknowns**: Can OpenCode plugins invoke Python subprocesses? What language are plugins written in?

### Option C — Agent Definition

**Description**: Define a Jev-Lite governance agent in `.opencode/agents/` similar to `reviewer-free.md`.

**Advantages**: Follows existing agent pattern, simple to add

**Disadvantages**: Agents are subagents, not hooks, would need explicit invocation, `bash: deny` may block execution

**Unknowns**: Can OpenCode subagents execute Python commands with `bash: deny`?

### Option D — Hook

**Description**: Use an OpenCode hook to invoke the bridge before tool calls.

**Advantages**: Automatic invocation, no manual trigger needed

**Disadvantages**: Hooks not currently configured in `opencode.json`, may not be supported, would require OpenCode feature development

**Unknowns**: Are OpenCode hooks supported in the current version?

### Dependencies
- Depends on Gate 1 (transport choice affects integration mechanism)
- Depends on Gate 2 (location affects configuration path)
- Affects Gate 8 (oh-my-openagent integration)

### Recommended Option

**NO EVIDENCE-BASED RECOMMENDATION**

Phase 1E states "MCP has the strongest existing evidence" but this is a statement about existing infrastructure, not an endorsement. The choice depends on the human's assessment of operational requirements, maintenance burden, and OpenCode capabilities that are not fully documented.

---

## Gate 8 — oh-my-openagent Integration Mechanism

### Why It Matters
oh-my-openagent is the agent orchestration layer that manages task execution. The bridge must integrate with it to receive governance decisions.

### Evidence
- `oh-my-openagent.json` does NOT exist at project root
- `.opencode/agents/` has `reviewer-free.md` and `reviewer-zai.md`
- `.opencode/agents/` may BE the oh-my-openagent agent definitions
- `.omo/plans/adaptive-orchestration-2026-09-01.md` references `oh-my-openagent.json` and 8 agents/8 categories
- `.omo/plans/adaptive-orchestration-2026-09-01.md` describes adding 5 new agents to oh-my-openagent
- oh-my-openagent has 15 agents according to earlier context
- Configuration location is unclear
- Phase 1E: "oh-my-openagent evidence is insufficient — configuration location and capabilities are unclear"

### Option A — Same as OpenCode Integration

**Description**: Use whatever mechanism is chosen for OpenCode (MCP, plugin, agent, or hook).

**Advantages**: Consistent integration, single bridge serves both platforms, no duplicate configuration

**Disadvantages**: May not account for oh-my-openagent-specific requirements

**Unknowns**: Is oh-my-openagent the same as OpenCode's `.opencode/agents/` system?

### Option B — Separate oh-my-openagent Configuration

**Description**: Create a separate `oh-my-openagent.json` or equivalent configuration.

**Advantages**: Platform-specific configuration, clear separation

**Disadvantages**: Duplicate configuration, maintenance overhead, unknown file location

**Unknowns**: Where would the configuration live?

### Option C — Agent Definition in `.opencode/agents/`

**Description**: Add a Jev-Lite governance agent definition alongside existing agents.

**Advantages**: Follows existing pattern, `.opencode/agents/` may already be the oh-my-openagent configuration

**Disadvantages**: May not be the correct home for oh-my-openagent configuration

**Unknowns**: Is `.opencode/agents/` the oh-my-openagent configuration?

### Dependencies
- Depends on Gate 7 (OpenCode integration mechanism)
- Requires clarification on oh-my-openagent configuration location

### Recommended Option

**NO EVIDENCE-BASED RECOMMENDATION**

Phase 1E explicitly states this gate has **INSUFFICIENT REPOSITORY EVIDENCE**. The location and format of oh-my-openagent configuration is unknown. This gate cannot be approved without additional investigation.

---

## Gate 9 — Bridge Language

### Why It Matters
The language determines the dependency ecosystem, deployment model, and integration complexity with the Node.js-based OpenCode platform.

### Evidence
- Jev-Lite is Python 3.14.6
- OpenCode is Node.js-based
- `opencode.json` MCP servers use `npx` (Node.js) and `uvx --python 3.12` (Python)
- `blender` MCP: `["cmd", "/c", "uvx", "--python", "3.12", "blender-mcp"]` — Python MCP via uvx
- `searxng` MCP: `["npx", "-y", "mcp-searxng"]` — Node.js MCP via npx
- `python -m jev_lite` is invokable
- `uvx --python` is used for Python MCP servers
- Python is available on the system
- OpenCode's plugin system is Node.js-based
- Phase 1E: "Python is strongly indicated as the bridge language"

### Option A — Python

**Description**: Bridge is written in Python, same language as Jev-Lite.

**Advantages**: Natural fit, same language, zero translation layer, `uvx --python` pattern proven for MCP, `python -m jev_lite` invokable, existing Python expertise in repository

**Disadvantages**: Must bridge Node.js/Python boundary via subprocess or MCP

### Option B — Node.js

**Description**: Bridge is written in Node.js, same language as OpenCode.

**Advantages**: Matches OpenCode ecosystem, npm packages available

**Disadvantages**: Would need to call Python via subprocess anyway, adds complexity, translation layer needed

### Option C — Language-Agnostic (e.g., via gRPC)

**Description**: Bridge uses a language-agnostic protocol.

**Advantages**: Maximum flexibility

**Disadvantages**: Not practical for this scale, adds significant complexity, over-engineering

### Dependencies
- Depends on Gate 1 (transport choice may influence language)
- Affects Gate 10 (dependency policy)

### Recommended Option

**NO EVIDENCE-BASED RECOMMENDATION**

Phase 1E states "Python is strongly indicated" but this is based on the `uvx --python` pattern and `python -m jev_lite` availability. The existing evidence does not explicitly recommend Python over Node.js — it only notes that Python is a natural fit. The human must decide.

---

## Gate 10 — Bridge Dependency Policy

### Why It Matters
The dependency policy determines the bridge's maintainability, installation complexity, and compatibility with the zero-dependency guarantee of Jev-Lite core.

### Evidence
- Jev-Lite core has zero third-party dependencies (Python stdlib only)
- Jev-Lite core must remain zero-dependency
- Bridge can have dependencies outside `jev_lite/`
- MCP server libraries exist for Python (e.g., `mcp`, `fastmcp`, `anthropic-mcp`)
- HTTP frameworks exist for Python (Flask, FastAPI, uvicorn)
- CLI invocation requires no dependencies beyond Python itself
- OpenCode uses `npx` and `uvx` for MCP server management
- Phase 1E: "Jev-Lite core must stay zero-dependency; bridge can have deps"

### Option A — Zero Dependencies

**Description**: Bridge has zero third-party dependencies, like Jev-Lite core.

**Advantages**: Maximum isolation, no dependency management, CLI-only transport possible

**Disadvantages**: Limits transport to CLI only (no MCP, no HTTP without stdlib hacks)

### Option B — MCP Library Dependency

**Description**: Bridge depends on a Python MCP library.

**Advantages**: Enables MCP transport, single dependency, follows OpenCode's MCP infrastructure pattern

**Disadvantages**: Adds one dependency, dependency compatibility must be verified

**Unknowns**: Which Python MCP library is compatible with Python 3.14.6?

### Option C — Web Framework Dependency

**Description**: Bridge depends on a Python web framework.

**Advantages**: Enables HTTP transport

**Disadvantages**: Adds one dependency, more infrastructure

### Option D — Multiple Transport Dependencies

**Description**: Bridge depends on MCP library and/or web framework.

**Advantages**: Maximum flexibility, supports multiple transports

**Disadvantages**: More dependencies, more maintenance burden, compatibility matrix larger

### Dependencies
- Depends on Gate 1 (transport determines which dependencies are needed)
- Depends on Gate 9 (language determines dependency ecosystem)

### Recommended Option

**NO EVIDENCE-BASED RECOMMENDATION**

Phase 1E states "Jev-Lite core must stay zero-dependency; bridge can have deps" but does not specify which dependencies. The choice depends on the transport decision (Gate 1) and language decision (Gate 9), both of which are unresolved.

---

# 5. MASTER DECISION TABLE

| Gate | Decision Required | Current Status |
|------|-------------------|----------------|
| 1 | Transport Mechanism | UNRESOLVED |
| 2 | Bridge Location | UNRESOLVED |
| 3 | Protocol Shape | UNRESOLVED |
| 4 | Versioning | UNRESOLVED |
| 5 | Security Model | UNRESOLVED |
| 6 | Timeout/Retry/Idempotency | UNRESOLVED |
| 7 | OpenCode Integration | UNRESOLVED |
| 8 | oh-my-openagent Integration | UNRESOLVED (INSUFFICIENT EVIDENCE) |
| 9 | Bridge Language | UNRESOLVED |
| 10 | Bridge Dependency Policy | UNRESOLVED |

**No gate has been approved, deferred, or resolved. All remain UNRESOLVED.**

---

# 6. HUMAN DECISION RECORD

```text
JEV-LITE BRIDGE — HUMAN DECISION RECORD

Gate 1: __________________
Decision: __________________
(APPROVE OPTION A / APPROVE OPTION B / APPROVE OPTION C / DEFER / REQUEST MORE EVIDENCE)

Gate 2: __________________
Decision: __________________
(APPROVE OPTION A / APPROVE OPTION B / APPROVE OPTION C / DEFER / REQUEST MORE EVIDENCE)

Gate 3: __________________
Decision: __________________
(APPROVE OPTION A / APPROVE OPTION B / APPROVE OPTION C / DEFER / REQUEST MORE EVIDENCE)

Gate 4: __________________
Decision: __________________
(APPROVE OPTION A / APPROVE OPTION B / APPROVE OPTION C / DEFER / REQUEST MORE EVIDENCE)

Gate 5: __________________
Decision: __________________
(APPROVE OPTION A / APPROVE OPTION B / APPROVE OPTION C / DEFER / REQUEST MORE EVIDENCE)

Gate 6: __________________
Decision: __________________
(APPROVE OPTION A / APPROVE OPTION B / APPROVE OPTION C / DEFER / REQUEST MORE EVIDENCE)

Gate 7: __________________
Decision: __________________
(APPROVE OPTION A / APPROVE OPTION B / APPROVE OPTION C / APPROVE OPTION D / DEFER / REQUEST MORE EVIDENCE)

Gate 8: __________________
Decision: __________________
(APPROVE OPTION A / APPROVE OPTION B / APPROVE OPTION C / DEFER / REQUEST MORE EVIDENCE)

Gate 9: __________________
Decision: __________________
(APPROVE OPTION A / APPROVE OPTION B / APPROVE OPTION C / DEFER / REQUEST MORE EVIDENCE)

Gate 10: _________________
Decision: __________________
(APPROVE OPTION A / APPROVE OPTION B / APPROVE OPTION C / APPROVE OPTION D / DEFER / REQUEST MORE EVIDENCE)
```

---

# 7. GATE DEPENDENCIES

```text
Gate 1 — Transport Mechanism
   │
   ├──→ Gate 5 (Security Model)
   │    └── Transport determines security surface
   │
   ├──→ Gate 6 (Timeout/Retry/Idempotency)
   │    └── Transport determines timeout behavior
   │
   ├──→ Gate 7 (OpenCode Integration)
   │    └── Transport determines viable integration mechanisms
   │
   ├──→ Gate 9 (Bridge Language)
   │    └── Transport may influence language choice
   │
   └──→ Gate 10 (Dependency Policy)
        └── Transport determines required dependencies

Gate 2 — Bridge Location
   │
   ├──→ Gate 7 (OpenCode Integration)
   │    └── Location affects configuration path
   │
   └──→ Gate 3 (Protocol Shape) — partially
        └── Location affects import paths for protocol code

Gate 3 — Protocol Shape
   │
   └──→ Gate 4 (Versioning)
        └── Protocol version field must match

Gate 7 — OpenCode Integration
   │
   └──→ Gate 8 (oh-my-openagent Integration)
        └── oh-my-openagent likely uses same or similar mechanism

MUST DECIDE FIRST:
  - Gate 1 (Transport) — all other gates depend on it
  - Gate 3 (Protocol Shape) — independent but foundational

CAN DECIDE IN PARALLEL:
  - Gate 4 (Versioning) — only depends on Gate 3
  - Gate 5 (Security Model) — depends on Gate 1
  - Gate 6 (Timeout/Retry) — depends on Gate 1
  - Gate 9 (Bridge Language) — depends on Gate 1
  - Gate 10 (Dependency Policy) — depends on Gates 1 and 9
```

---

# 8. UNRESOLVED QUESTIONS CARRIED FORWARD

| # | Question | Belongs To | Blocks Implementation? |
|---|----------|------------|----------------------|
| 1 | Where is oh-my-openagent configuration stored? | Gate 8 | Yes |
| 2 | What are the 15 oh-my-openagent agents? | Gate 8 | Yes |
| 3 | Can OpenCode subagents execute Python commands? | Gates 1, 7 | Yes |
| 4 | Does OpenCode support Python MCP via `uvx --python`? | Gates 1, 7 | Yes |
| 5 | How does `opencode-jev-router` work in shadow mode? | Gate 7 | Partially |
| 6 | Are OpenCode hooks supported? | Gate 7 | Partially |
| 7 | What Python MCP libraries are available? | Gates 1, 10 | Yes |
| 8 | Default timeout value? | Gate 6 | Yes |
| 9 | Cache eviction policy? | Gate 6 | Yes |
| 10 | Protocol version? | Gate 4 | Yes |
| 11 | Should `request_id` be generated by bridge or caller? | Gate 3 | Yes |
| 12 | Should the bridge support concurrent requests? | Gate 6 | Yes |
| 13 | Should MCP server auto-start or be manually started? | Gates 1, 7 | Yes |
| 14 | Bridge package name? | Gate 2 | Yes |
| 15 | Cache size limit? | Gate 6 | Yes |
| 16 | Should the bridge integrate with `opencode-jev-router`? | Gate 7 | Partially |

---

# 9. ACCEPTANCE CRITERIA CHECK

| Criterion | Status | Evidence |
|-----------|--------|----------|
| Exact existing 10 gates identified | ✓ | From `PHASE1E_DECISION_GATE_AUDIT.md` Section 2 |
| All documented options shown | ✓ | Options A/B/C (and D for Gates 7, 10) presented |
| Evidence shown for each gate | ✓ | Repository and design evidence cited |
| Dependencies shown | ✓ | Per-gate dependency analysis provided |
| Unsupported assumptions marked | ✓ | All gates marked `NO EVIDENCE-BASED RECOMMENDATION` |
| No decision silently selected | ✓ | No option approved or chosen |
| No implementation occurred | ✓ | Zero bridge code |
| No protected file modified | ✓ | All verified via git status |
| Clean human decision table produced | ✓ | Section 6 above |

---

# 10. EXPLICIT NON-CHANGES

```text
Jev-Lite Implementation:
  - All files in jev_lite/ — unchanged
  - All files in jev_lite/tests/ — unchanged
  - jev_lite/PHASE1B_REPORT.md — unchanged
  - jev_lite/PHASE1C_INTEGRATION_BOUNDARY_AUDIT.md — unchanged
  - jev_lite/PHASE1D_BRIDGE_DESIGN.md — unchanged
  - jev_lite/PHASE1E_DECISION_GATE_AUDIT.md — unchanged
  - jev_lite/PHASE1F_HUMAN_DECISION_MATRIX.md — unchanged
  - jev_lite/PHASE1G_DECISION_RECORD.md — unchanged

Configuration Files:
  - opencode.json — unchanged
  - AGENTS.md — unchanged
  - .opencode/ — unchanged
  - MCP configuration — unchanged
  - Plugin configuration — unchanged

Repository Files:
  - vedic_astrology/ — unchanged
  - .omo/plans/ — unchanged

Bridge: NOT IMPLEMENTED
Dependencies: NONE ADDED
oh-my-openagent: NO CONFIGURATION CHANGED
```

---

# 11. FINAL STATUS

```text
PHASE 1G DECISION PREPARATION COMPLETE — HUMAN APPROVAL REQUIRED
```

### Summary

1. All 10 gates identified from existing design documents — no gates reconstructed or invented
2. All documented options presented with advantages and disadvantages
3. Repository and design evidence cited for each gate
4. Dependencies mapped between gates
5. All gates marked `NO EVIDENCE-BASED RECOMMENDATION` — no decision selected
6. No implementation occurred
7. No protected files modified
8. Human decision record template provided
9. 16 open questions carried forward
10. `PHASE 1G BLOCKED — HUMAN DECISIONS NOT PROVIDED`

### What This Document Does

- Presents the exact 10 gates from the project's design documents
- Documents all options with evidence for each
- Maps dependencies between gates
- Provides a blank decision record for human approval
- Marks unsupported assumptions explicitly
- Confirms all protected components remain unchanged

### What This Document Does NOT Do

- Does NOT select any option for any gate
- Does NOT guess or infer human preferences
- Does NOT implement the bridge
- Does NOT modify any configuration
- Does NOT add any dependencies
- Does NOT mark any gate as approved

---

*Phase 1G decision preparation: 2026-09-23*
*Scope: Read-only decision preparation*
*Test count: 58 passed, 0 failed*
*Files changed: 1 (this file only)*
*Protected files verified: All untouched*
*Laya: NOT USED IN JEV-LITE*
*modelrelay: NOT INSTALLED*
*free-coding-models: NOT INSTALLED*
*Paid model usage: NONE*
*Jev-Lite core: UNCHANGED*
*Bridge: NOT IMPLEMENTED*
*Human decisions provided: NONE*
*Phase 1G authorization: NOT AUTHORIZED*
