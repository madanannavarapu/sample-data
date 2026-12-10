# JEv-Lite Phase 1H — Human Decision Sheet

## MODE: DECISION PRESENTATION / READ-ONLY

Do **not** implement any bridge or integration code.
Do **not** select any human decision.
Do **not** guess.
Do **not** modify Jev-Lite source code.
Do **not** modify OpenCode configuration.
Do **not** modify oh-my-openagent configuration.
Do **not** add dependencies.
Do **not** invoke Laya.
Do **not** invoke paid models.
Do **not** proceed to implementation.

The only permitted repository change is creation of:

```text
jev_lite/PHASE1H_DECISION_SHEET.md
```

---

# 1. EXECUTIVE SUMMARY

Phase 1H presents the 10 architectural decision gates from the existing project documentation as a concise decision sheet for explicit human approval. All gates remain **NOT YET DECIDED** with status **HUMAN APPROVAL REQUIRED**.

No decisions are selected in this document. The human must fill in the decision record at the end.

```text
PHASE 1H DECISION SHEET COMPLETE — HUMAN APPROVAL REQUIRED
```

---

# 2. DOCUMENTS READ

```text
jev_lite/PHASE1D_BRIDGE_DESIGN.md — Bridge specification, 10 gates, transport analysis
jev_lite/PHASE1E_DECISION_GATE_AUDIT.md — Gate-by-gate analysis with evidence
jev_lite/PHASE1F_HUMAN_DECISION_MATRIX.md — Human approval matrix, 16 entry criteria
jev_lite/PHASE1G_DECISION_PREPARATION.md — Decision preparation with options
jev_lite/PHASE1G_DECISION_RECORD.md — Blocked status, no decisions provided
jev_lite/PHASE1B_REPORT.md — Implementation details, public interfaces
jev_lite/PHASE1C_INTEGRATION_BOUNDARY_AUDIT.md — Integration boundary analysis
```

---

# 3. THE 10 GATES — DECISION SHEETS

All gate names and options are taken exactly from `PHASE1E_DECISION_GATE_AUDIT.md` Section 2.

---

## Gate 1 — Transport Mechanism

**Why it matters**: Determines the bridge architecture, configuration, security model, and integration mechanism. All other gates depend on this choice.

**Evidence**: OpenCode is Node.js-based; Jev-Lite is Python. 6 MCP servers configured. Python MCP demonstrated via `uvx --python 3.12 blender-mcp`. OpenCode agents use `bash: deny` by default. No hooks configured. `vedic_astrology/web/app.py` is Flask-based. Jev-Lite classification takes ~1-2s.

**Option A — CLI/Subprocess**
- Bridge invoked as `python -m jev_lite` via subprocess
- Lowest complexity, preserves zero-dependency, natural process isolation
- Trade-offs: Node.js/Python boundary, ~1-2s startup overhead, `bash: deny` may block execution
- Consequences: Manual JSON serialization, exit code semantics needed, process management complexity

**Option B — MCP**
- Bridge exposes Jev-Lite as an MCP tool via existing OpenCode MCP infrastructure
- Leverages 6 existing MCP servers, Python MCP pattern proven, built-in schema/error handling
- Trade-offs: Adds Python MCP dependency, server lifecycle management, configuration in `opencode.json`
- Consequences: Server crash = governance unavailable, tool schema must be designed

**Option C — HTTP/Local API**
- Bridge runs a lightweight HTTP server, OpenCode makes HTTP requests to localhost
- Universal transport, natural JSON format, concurrent request handling, Flask expertise exists
- Trade-offs: Requires running HTTP server process, adds web framework dependency, port management
- Consequences: Server crash = governance unavailable, must bind to localhost only

**Dependencies**: Gate 2, Gate 5, Gate 6, Gate 7, Gate 9, Gate 10

**Files/components affected**: Bridge executable shape, `opencode.json` configuration, process lifecycle management

**Security implications**: Subprocess permissions must be restricted, no secrets to subprocess, environment variable control needed

**Human decision required**: `APPROVE OPTION A / APPROVE OPTION B / APPROVE OPTION C / DEFER / REQUEST MORE EVIDENCE`

---

## Gate 2 — Bridge Location

**Why it matters**: Determines package structure, deployment model, dependency isolation, and maintenance responsibility.

**Evidence**: `jev_lite/` must remain zero-dependency and governance-only. `.opencode/` is configuration, not executable code. `.opencode/plugins/` contains Node.js-based plugins. `.opencode/agents/` contains agent definition markdown files. `vedic_astrology/` is unrelated.

**Option A — Inside `jev_lite/` (e.g., `jev_lite/bridge/`)**
- Bridge code lives within existing `jev_lite/` package
- Single package, natural import paths, same deployment model
- Trade-offs: Violates zero-dependency isolation, mixes governance with integration
- Consequences: Accidental dependency leakage into core, `__init__.py` pollution

**Option B — Outside `jev_lite/` (e.g., `bridge/` or `jev_lite_bridge/`)**
- Separate package at project root level
- Clean separation, zero-dependency guarantee preserved, clear responsibility boundaries
- Trade-offs: Two packages to maintain, cross-package imports, deployment coordination
- Consequences: Circular dependency risk, version coordination needed

**Option C — Inside `.opencode/` (e.g., `.opencode/jev_lite_bridge/`)**
- Bridge code lives within OpenCode configuration directory
- Co-located with integration mechanisms, natural home for OpenCode-integrated bridge
- Trade-offs: `.opencode/` is configuration, not code; unconventional for Python
- Consequences: Plugin system expects Node.js modules, may not be correct home

**Dependencies**: Partially depends on Gate 1, affects Gate 7

**Files/components affected**: Package structure, deployment model, import paths, maintenance responsibility

**Security implications**: Option A violates zero-dependency isolation; Option C mixes configuration with code

**Human decision required**: `APPROVE OPTION A / APPROVE OPTION B / APPROVE OPTION C / DEFER / REQUEST MORE EVIDENCE`

---

## Gate 3 — Protocol Shape

**Why it matters**: Defines how OpenCode/oh-my-openagent and Jev-Lite exchange governance data. Every integration test and contract test depends on this shape.

**Evidence**: Phase 1D proposed request envelope with `protocol_version`, `request_id`, `operation`, `task_description`, `coder_policy`, etc. Phase 1D proposed response envelope with `protocol_version`, `request_id`, `status`, `result`, `error`. **All proposed fields verified against real Jev-Lite interfaces — no mismatches found.** `operation` values `classify`, `run`, `complete_round` map to real Jev-Lite methods.

**Option A — Full Protocol with All Proposed Fields**
- Use complete Phase 1D proposed contract with all request and response fields
- Maximum compatibility, future-proof, all fields verified against Jev-Lite
- Trade-offs: Larger message size, more fields to implement and test
- Consequences: Contract tests must cover all fields

**Option B — Minimal Protocol**
- Use only fields strictly required for first implementation
- Smaller messages, simpler implementation, faster to implement
- Trade-offs: May need retroactive additions later, less future-proof
- Consequences: Possible refactoring when new operations are added

**Option C — Protocol with `jev_lite_version` in Every Response**
- Add `jev_lite_version` field to every response envelope
- Core compatibility tracking on every message
- Trade-offs: Additional field in every response
- Consequences: Slightly larger messages, immediate detection of core version changes

**Dependencies**: Affects Gate 4, affects Test/Acceptance Boundary

**Files/components affected**: Bridge request/response serialization, contract test specifications, version negotiation logic

**Security implications**: Protocol shape determines what data is transmitted; must ensure `request_id` cannot alter governance behavior

**Human decision required**: `APPROVE OPTION A / APPROVE OPTION B / APPROVE OPTION C / DEFER / REQUEST MORE EVIDENCE`

---

## Gate 4 — Versioning

**Why it matters**: Ensures protocol compatibility as the bridge and Jev-Lite evolve over time.

**Evidence**: Jev-Lite has `__version__ = "1.0.0"` in `__init__.py`. Protocol version needed for compatibility negotiation. Bridge implementation will change over time. Jev-Lite core must remain unchanged (protected). Phase 1D proposed three version fields: `protocol_version`, `jev_lite_version`, `bridge_version`.

**Option A — Three Version Fields**
- Include `protocol_version`, `jev_lite_version`, and `bridge_version` in every message
- Maximum flexibility, clear compatibility tracking for each component
- Trade-offs: Adds complexity to every message, three version fields to manage
- Consequences: Version negotiation logic more complex

**Option B — Protocol Version Only**
- Use only `protocol_version`
- Simplest, smallest message footprint, easiest to implement
- Trade-offs: May need retroactive additions for core compatibility tracking later
- Consequences: Core version changes may not be detected per-message

**Option C — Protocol + Jev-Lite Version**
- Use `protocol_version` and `jev_lite_version`
- Balances simplicity with core compatibility tracking
- Trade-offs: Bridge version not explicitly tracked per message
- Consequences: Good balance for initial implementation

**Dependencies**: Affects Gate 3 (protocol version field must match), affects Test/Acceptance Boundary

**Files/components affected**: Protocol negotiation logic, message envelope structure, compatibility checking

**Security implications**: Version fields must be validated to prevent version injection attacks

**Human decision required**: `APPROVE OPTION A / APPROVE OPTION B / APPROVE OPTION C / DEFER / REQUEST MORE EVIDENCE`

---

## Gate 5 — Security Model

**Why it matters**: The bridge sits between OpenCode/oh-my-openagent (which may have broad access) and Jev-Lite (which must remain deterministic and immutable). Security failures could compromise governance integrity.

**Evidence**: Jev-Lite core has no security vulnerabilities (pure functions, no side effects). `PaidGate` enforces `PAID_NOT_AUTHORIZED` default. OpenCode agents have `permission: {edit: deny, bash: deny}` by default. Secret handling uses `{env:...}` in `opencode.json`. `opencode-jev-router` plugin is in `shadow` mode. Subprocess execution must restrict filesystem access. Bridge must bind to localhost only if using network transport. Bridge must not pass secrets to Jev-Lite subprocess. Bridge must validate `task_description` for injection attacks.

**Option A — Maximum Restriction**
- Read-only filesystem, no network, no environment variables to subprocess, localhost binding only, input validation, rate limiting
- Maximum security, Jev-Lite integrity guaranteed, no secret leakage possible
- Trade-offs: May be overly restrictive for some use cases, rate limiting may block legitimate concurrent requests
- Consequences: Strictest security posture, may limit operational flexibility

**Option B — Balanced Restriction**
- Read-only filesystem, localhost binding, no secrets passed, input validation, no rate limiting initially
- Balanced security and usability, no rate limiting overhead initially
- Trade-offs: Rate limiting absent initially
- Consequences: Good balance for operational use

**Option C — Minimal Restriction**
- Basic subprocess isolation, localhost binding, input validation
- Simplest security model, minimal overhead
- Trade-offs: Less protection against misuse, no rate limiting
- Consequences: Fastest to implement, least secure

**Dependencies**: Depends on Gate 1 (transport determines security surface), affects Gate 6

**Files/components affected**: Subprocess permissions, network binding configuration, input validation strategy, security tests

**Security implications**: Critical — determines whether Jev-Lite governance integrity can be compromised by malicious inputs or transport-level attacks

**Human decision required**: `APPROVE OPTION A / APPROVE OPTION B / APPROVE OPTION C / DEFER / REQUEST MORE EVIDENCE`

---

## Gate 6 — Timeout/Retry/Idempotency

**Why it matters**: Determines user experience, resource usage, and reliability of the governance system.

**Evidence**: Jev-Lite classification takes ~1-2s (warm). Jev-Lite is deterministic — same input → same output. `RetryState.MAX_FIX_ROUNDS = 3`. Jev-Lite is single-threaded. Jev-Lite has no built-in timeout mechanism. `request_id` enables deduplication. Bridge should cache results by `request_id` for duplicate requests. Cache should be bounded and in-memory only. Jev-Lite internal retries handled by `RetryState` and `escalation.py`.

**Option A — Caching Enabled**
- Bridge caches results by `request_id` with bounded LRU eviction
- Duplicate requests return cached results instantly, reduces Jev-Lite load, better user experience
- Trade-offs: Memory overhead, cache invalidation complexity, cache size must be bounded
- Consequences: Improved performance for repeated requests, cache management overhead

**Option B — No Caching**
- Every request is executed by Jev-Lite
- Simplest, no cache management, guaranteed freshness
- Trade-offs: Duplicate requests are re-executed, slightly higher latency under repeated requests
- Consequences: Simple implementation, no cache concerns

**Option C — Caching with Short TTL**
- Cache results for a configurable time period
- Balances performance and freshness, configurable behavior
- Trade-offs: TTL configuration needed, stale results possible within TTL window
- Consequences: Configurable behavior, potential staleness

**Dependencies**: Depends on Gate 1 (transport affects timeout behavior), affects Gate 5

**Files/components affected**: Timeout configuration, cache implementation, result deduplication logic, integration test timing

**Security implications**: Cache must not leak governance data between different `request_id`s; timeout must prevent resource exhaustion

**Human decision required**: `APPROVE OPTION A / APPROVE OPTION B / APPROVE OPTION C / DEFER / REQUEST MORE EVIDENCE`

---

## Gate 7 — OpenCode Integration Mechanism

**Why it matters**: OpenCode is the primary platform that will invoke Jev-Lite governance. The integration mechanism determines configuration, invocation pattern, and maintenance responsibility.

**Evidence**: OpenCode has 6 MCP servers configured. Python MCP demonstrated via `uvx --python 3.12 blender-mcp`. OpenCode has a plugin system (`opencode-jev-router` in shadow mode). Plugins appear Node.js-based. `.opencode/agents/` has `reviewer-free.md` and `reviewer-zai.md` with `mode: subagent`. Agents have `permission: {edit: deny, bash: deny}`. `.opencode/skills/` has `adaptive-orchestration/`. No hooks visible in `opencode.json`. `opencode-jev-router` is a model router, not a governance mechanism.

**Option A — MCP Tool**
- Add a Jev-Lite MCP server to `opencode.json`'s `mcp` section
- Leverages existing MCP infrastructure (6 servers), Python MCP pattern proven, built-in schema/error handling/audit trail
- Trade-offs: MCP server lifecycle management, configuration in `opencode.json`, dependency on MCP library
- Consequences: Server crash = governance unavailable, other agents can also invoke the MCP server

**Option B — Plugin**
- Create an OpenCode plugin that invokes the bridge
- Follows existing plugin pattern
- Trade-offs: Plugins appear Node.js-based, Python bridge would need Node.js wrapper, adds complexity
- Consequences: Adds a translation layer between Python bridge and Node.js plugin

**Option C — Agent Definition**
- Define a Jev-Lite governance agent in `.opencode/agents/` similar to `reviewer-free.md`
- Follows existing agent pattern, simple to add
- Trade-offs: Agents are subagents, not hooks; would need explicit invocation; `bash: deny` may block execution
- Consequences: Manual invocation required, not automatic

**Option D — Hook**
- Use an OpenCode hook to invoke the bridge before tool calls
- Automatic invocation, no manual trigger needed
- Trade-offs: Hooks not currently configured in `opencode.json`, may not be supported, would require OpenCode feature development
- Consequences: Requires OpenCode feature that may not exist yet

**Dependencies**: Depends on Gate 1, depends on Gate 2, affects Gate 8

**Files/components affected**: `opencode.json` configuration, MCP server registration, plugin or agent definition

**Security implications**: MCP server must be restricted to localhost; agent permissions must be carefully configured; hook must not bypass security boundaries

**Human decision required**: `APPROVE OPTION A / APPROVE OPTION B / APPROVE OPTION C / APPROVE OPTION D / DEFER / REQUEST MORE EVIDENCE`

---

## Gate 8 — oh-my-openagent Integration Mechanism

**Why it matters**: oh-my-openagent is the agent orchestration layer that manages task execution. The bridge must integrate with it to receive governance decisions.

**Evidence**: `oh-my-openagent.json` does NOT exist at project root. `.opencode/agents/` has `reviewer-free.md` and `reviewer-zai.md`. `.opencode/agents/` may BE the oh-my-openagent agent definitions. `.omo/plans/adaptive-orchestration-2026-09-01.md` references `oh-my-openagent.json` and 8 agents/8 categories. `.omo/plans/adaptive-orchestration-2026-09-01.md` describes adding 5 new agents to oh-my-openagent. oh-my-openagent has 15 agents according to earlier context. Configuration location is unclear. **Phase 1E: INSUFFICIENT REPOSITORY EVIDENCE.**

**Option A — Same as OpenCode Integration**
- Use whatever mechanism is chosen for OpenCode (MCP, plugin, agent, or hook)
- Consistent integration, single bridge serves both platforms, no duplicate configuration
- Trade-offs: May not account for oh-my-openagent-specific requirements
- Consequences: May miss oh-my-openagent-specific features or constraints

**Option B — Separate oh-my-openagent Configuration**
- Create a separate `oh-my-openagent.json` or equivalent configuration
- Platform-specific configuration, clear separation
- Trade-offs: Duplicate configuration, maintenance overhead, unknown file location
- Consequences: Two configuration files to maintain

**Option C — Agent Definition in `.opencode/agents/`**
- Add a Jev-Lite governance agent definition alongside existing agents
- Follows existing pattern, `.opencode/agents/` may already be the oh-my-openagent configuration
- Trade-offs: May not be the correct home for oh-my-openagent configuration
- Consequences: May conflict with OpenCode agent system if `.opencode/agents/` is not oh-my-openagent

**Dependencies**: Depends on Gate 7 (OpenCode integration mechanism), requires clarification on oh-my-openagent configuration location

**Files/components affected**: `.opencode/agents/` additions, oh-my-openagent configuration, agent definition format

**Security implications**: Agent permissions must be carefully configured; governance agent may need `bash: allow` for subprocess invocation

**Human decision required**: `APPROVE OPTION A / APPROVE OPTION B / APPROVE OPTION C / DEFER / REQUEST MORE EVIDENCE`

**Note**: Repository evidence is insufficient to fully evaluate this gate. Configuration location and format must be clarified before a decision can be made.

---

## Gate 9 — Bridge Language

**Why it matters**: Determines the dependency ecosystem, deployment model, and integration complexity with the Node.js-based OpenCode platform.

**Evidence**: Jev-Lite is Python 3.14.6. OpenCode is Node.js-based. `opencode.json` MCP servers use `npx` (Node.js) and `uvx --python 3.12` (Python). `blender` MCP uses `["cmd", "/c", "uvx", "--python", "3.12", "blender-mcp"]`. `searxng` MCP uses `["npx", "-y", "mcp-searxng"]`. `python -m jev_lite` is invokable. `uvx --python` is used for Python MCP servers. Python is available on the system. OpenCode's plugin system is Node.js-based.

**Option A — Python**
- Bridge is written in Python, same language as Jev-Lite
- Natural fit, same language, zero translation layer, `uvx --python` pattern proven for MCP, `python -m jev_lite` invokable
- Trade-offs: Must bridge Node.js/Python boundary via subprocess or MCP
- Consequences: `uvx --python` pattern aligns with existing OpenCode MCP infrastructure

**Option B — Node.js**
- Bridge is written in Node.js, same language as OpenCode
- Matches OpenCode ecosystem, npm packages available
- Trade-offs: Would need to call Python via subprocess anyway, adds complexity, translation layer needed
- Consequences: Adds a translation layer between Node.js bridge and Python Jev-Lite core

**Option C — Language-Agnostic (e.g., via gRPC)**
- Bridge uses a language-agnostic protocol
- Maximum flexibility
- Trade-offs: Not practical for this scale, adds significant complexity, over-engineering
- Consequences: Substantial infrastructure overhead

**Dependencies**: Depends on Gate 1 (transport choice may influence language), affects Gate 10

**Files/components affected**: Bridge package structure, dependency selection, build/deployment process

**Security implications**: Language choice affects subprocess isolation model and attack surface

**Human decision required**: `APPROVE OPTION A / APPROVE OPTION B / APPROVE OPTION C / DEFER / REQUEST MORE EVIDENCE`

---

## Gate 10 — Bridge Dependency Policy

**Why it matters**: Determines the bridge's maintainability, installation complexity, and compatibility with the zero-dependency guarantee of Jev-Lite core.

**Evidence**: Jev-Lite core has zero third-party dependencies (Python stdlib only). Jev-Lite core must remain zero-dependency. Bridge can have dependencies outside `jev_lite/`. MCP server libraries exist for Python (e.g., `mcp`, `fastmcp`, `anthropic-mcp`). HTTP frameworks exist for Python (Flask, FastAPI, uvicorn). CLI invocation requires no dependencies beyond Python itself. OpenCode uses `npx` and `uvx` for MCP server management.

**Option A — Zero Dependencies**
- Bridge has zero third-party dependencies, like Jev-Lite core
- Maximum isolation, no dependency management, CLI-only transport possible
- Trade-offs: Limits transport to CLI only (no MCP, no HTTP without stdlib hacks)
- Consequences: Transport choice is effectively constrained to CLI/Subprocess

**Option B — MCP Library Dependency**
- Bridge depends on a Python MCP library
- Enables MCP transport, single dependency, follows OpenCode's MCP infrastructure pattern
- Trade-offs: Adds one dependency, dependency compatibility must be verified
- Consequences: Must verify which Python MCP library works with Python 3.14.6

**Option C — Web Framework Dependency**
- Bridge depends on a Python web framework
- Enables HTTP transport
- Trade-offs: Adds one dependency, more infrastructure
- Consequences: Must choose between Flask, FastAPI, uvicorn, etc.

**Option D — Multiple Transport Dependencies**
- Bridge depends on MCP library and/or web framework
- Maximum flexibility, supports multiple transports
- Trade-offs: More dependencies, more maintenance burden, compatibility matrix larger
- Consequences: Larger dependency tree, more maintenance overhead

**Dependencies**: Depends on Gate 1 (transport determines which dependencies are needed), depends on Gate 9 (language determines dependency ecosystem)

**Files/components affected**: `requirements.txt` or `pyproject.toml`, dependency pinning strategy, installation process, maintenance burden

**Security implications**: Each dependency adds a potential vulnerability surface; dependency versions must be pinned to avoid supply chain attacks

**Human decision required**: `APPROVE OPTION A / APPROVE OPTION B / APPROVE OPTION C / APPROVE OPTION D / DEFER / REQUEST MORE EVIDENCE`

---

# 4. DEPENDENCY MAP

```text
Gate 1 — Transport Mechanism (MUST DECIDE FIRST)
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

Gate 3 — Protocol Shape (MUST DECIDE FIRST)
   │
   └──→ Gate 4 (Versioning)
        └── Protocol version field must match

Gate 7 — OpenCode Integration
   │
   └──→ Gate 8 (oh-my-openagent Integration)
        └── oh-my-openagent likely uses same or similar mechanism

INDEPENDENT DECISIONS:
- Gate 3 (Protocol Shape) — independent of all others except Gate 4
- Gate 4 (Versioning) — depends only on Gate 3

DEPENDENT DECISIONS (must wait for Gate 1):
- Gate 5 (Security Model)
- Gate 6 (Timeout/Retry/Idempotency)
- Gate 7 (OpenCode Integration)
- Gate 9 (Bridge Language)
- Gate 10 (Dependency Policy)

CAN BE DEFERRED SAFELY:
- Gate 8 (oh-my-openagent Integration) — blocked by evidence gap regardless of other decisions
- Gate 4 (Versioning) — can be decided alongside Gate 3

MUST BE DECIDED TOGETHER:
- Gate 1 and Gate 10 are tightly coupled — transport choice determines dependency policy
- Gate 9 and Gate 10 are tightly coupled — language choice determines dependency ecosystem
```

---

# 5. FINAL HUMAN DECISION TABLE

| Gate | Exact Gate Name | Selected Option | Status |
|------|-----------------|-----------------|--------|
| 1 | Transport Mechanism | NOT YET DECIDED | HUMAN APPROVAL REQUIRED |
| 2 | Bridge Location | NOT YET DECIDED | HUMAN APPROVAL REQUIRED |
| 3 | Protocol Shape | NOT YET DECIDED | HUMAN APPROVAL REQUIRED |
| 4 | Versioning | NOT YET DECIDED | HUMAN APPROVAL REQUIRED |
| 5 | Security Model | NOT YET DECIDED | HUMAN APPROVAL REQUIRED |
| 6 | Timeout/Retry/Idempotency | NOT YET DECIDED | HUMAN APPROVAL REQUIRED |
| 7 | OpenCode Integration Mechanism | NOT YET DECIDED | HUMAN APPROVAL REQUIRED |
| 8 | oh-my-openagent Integration Mechanism | NOT YET DECIDED | HUMAN APPROVAL REQUIRED |
| 9 | Bridge Language | NOT YET DECIDED | HUMAN APPROVAL REQUIRED |
| 10 | Bridge Dependency Policy | NOT YET DECIDED | HUMAN APPROVAL REQUIRED |

---

# 6. HUMAN DECISION RECORD

Copy and fill in this template to record decisions:

```text
JEV-LITE BRIDGE — HUMAN DECISION RECORD

Gate 1: Transport Mechanism
Decision: __________________
(APPROVE OPTION A / APPROVE OPTION B / APPROVE OPTION C / DEFER / REQUEST MORE EVIDENCE)

Gate 2: Bridge Location
Decision: __________________
(APPROVE OPTION A / APPROVE OPTION B / APPROVE OPTION C / DEFER / REQUEST MORE EVIDENCE)

Gate 3: Protocol Shape
Decision: __________________
(APPROVE OPTION A / APPROVE OPTION B / APPROVE OPTION C / DEFER / REQUEST MORE EVIDENCE)

Gate 4: Versioning
Decision: __________________
(APPROVE OPTION A / APPROVE OPTION B / APPROVE OPTION C / DEFER / REQUEST MORE EVIDENCE)

Gate 5: Security Model
Decision: __________________
(APPROVE OPTION A / APPROVE OPTION B / APPROVE OPTION C / DEFER / REQUEST MORE EVIDENCE)

Gate 6: Timeout/Retry/Idempotency
Decision: __________________
(APPROVE OPTION A / APPROVE OPTION B / APPROVE OPTION C / DEFER / REQUEST MORE EVIDENCE)

Gate 7: OpenCode Integration Mechanism
Decision: __________________
(APPROVE OPTION A / APPROVE OPTION B / APPROVE OPTION C / APPROVE OPTION D / DEFER / REQUEST MORE EVIDENCE)

Gate 8: oh-my-openagent Integration Mechanism
Decision: __________________
(APPROVE OPTION A / APPROVE OPTION B / APPROVE OPTION C / DEFER / REQUEST MORE EVIDENCE)

Gate 9: Bridge Language
Decision: __________________
(APPROVE OPTION A / APPROVE OPTION B / APPROVE OPTION C / DEFER / REQUEST MORE EVIDENCE)

Gate 10: Bridge Dependency Policy
Decision: __________________
(APPROVE OPTION A / APPROVE OPTION B / APPROVE OPTION C / APPROVE OPTION D / DEFER / REQUEST MORE EVIDENCE)
```

**Allowed values for each gate**:
- `APPROVE OPTION A` — Select the first documented option for that gate
- `APPROVE OPTION B` — Select the second documented option for that gate
- `APPROVE OPTION C` — Select the third documented option for that gate
- `APPROVE OPTION D` — Select the fourth documented option for that gate (Gates 7 and 10 only)
- `DEFER` — Postpone this decision to a later phase
- `REQUEST MORE EVIDENCE` — Need additional repository investigation before deciding

No default selection is provided for any gate.

---

# 7. ENTRY CRITERIA STATUS (from Phase 1F)

| # | Entry Criterion | Status | Evidence |
|---|----------------|--------|----------|
| 1 | Transport mechanism selected | NOT MET | No human decision |
| 2 | Bridge location approved | NOT MET | No human decision |
| 3 | Request contract approved | NOT MET | No human decision |
| 4 | Response contract approved | NOT MET | No human decision |
| 5 | Versioning approach approved | NOT MET | No human decision |
| 6 | Security model approved | NOT MET | No human decision |
| 7 | Timeout/retry behavior approved | NOT MET | No human decision |
| 8 | OpenCode integration mechanism confirmed | NOT MET | No human decision |
| 9 | oh-my-openagent integration mechanism confirmed | NOT MET | No human decision |
| 10 | Bridge language approved | NOT MET | No human decision |
| 11 | Bridge dependency policy approved | NOT MET | No human decision |
| 12 | 58 existing Jev-Lite tests still passing | MET | `58 passed in 0.42s` |
| 13 | All Phase 1E gates have human approval | NOT MET | 0 of 10 gates have decisions |
| 14 | No Jev-Lite source files modified | MET | `jev_lite/` untracked, no modifications |
| 15 | No OpenCode configuration changed | MET | `opencode.json` untracked, not modified |
| 16 | No oh-my-openagent configuration changed | MET | No configuration file exists |

**Phase 1G implementation authorization: NOT AUTHORIZED**

---

# 8. UNRESOLVED QUESTIONS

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

# 9. EXPLICIT NON-CHANGES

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
  - jev_lite/PHASE1G_DECISION_PREPARATION.md — unchanged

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

# 10. MANDATORY SAFETY VERIFICATION

- [x] No bridge code implemented
- [x] No OpenCode configuration modified
- [x] No oh-my-openagent configuration modified
- [x] No MCP configuration modified
- [x] No dependencies added
- [x] No protected files modified
- [x] Laya not invoked
- [x] Paid models not invoked
- [x] No routing daemon created
- [x] Jev-Lite architecture unchanged
- [x] No option marked as approved
- [x] No implementation proceeded
- [x] Human decision gate not bypassed
- [x] 58/58 tests passing (verified)
- [x] Only new file: `PHASE1H_DECISION_SHEET.md`

---

# 11. FINAL STATUS

```text
PHASE 1H DECISION SHEET COMPLETE — HUMAN APPROVAL REQUIRED
```

### Summary

1. All 10 gates identified from existing project documentation — no gates reconstructed or invented
2. All documented options presented with consequences for each
3. Repository and design evidence cited for each gate
4. Dependencies mapped between gates
5. No decision selected for any gate
6. No implementation occurred
7. No protected files modified
8. Human decision record template provided
9. 16 open questions carried forward
10. 16 Phase 1F entry criteria — 3 MET (tests pass, no Jev-Lite changes, no OpenCode changes), 13 NOT MET (all require human decisions)
11. Phase 1G implementation authorization: **NOT AUTHORIZED**
12. `PHASE 1H DECISION SHEET COMPLETE — HUMAN APPROVAL REQUIRED`

### What This Document Does

- Presents the exact 10 gates from the project's design documents
- Documents all options with consequences for each
- Maps dependencies between gates
- Provides a copy/paste decision record for human approval
- Confirms all protected components remain unchanged
- Verifies mandatory safety rules are followed
- Provides entry criteria status

### What This Document Does NOT Do

- Does NOT select any option for any gate
- Does NOT guess or infer human preferences
- Does NOT implement the bridge
- Does NOT modify any configuration
- Does NOT add any dependencies
- Does NOT mark any gate as approved
- Does NOT proceed to implementation
- Does NOT bypass the human decision gate

---

*Phase 1H decision sheet: 2026-09-23*
*Scope: Read-only decision presentation*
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
*Phase 1H authorization: NOT AUTHORIZED*
