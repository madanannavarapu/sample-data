# JEv-Lite Phase 1F — Human Decision Gate Matrix

## MODE: READ-ONLY / HUMAN APPROVAL PREPARATION

Do **not** implement anything.
Do **not** modify Jev-Lite.
Do **not** modify OpenCode.
Do **not** modify oh-my-openagent.
Do **not** create a bridge.
Do **not** create CLI/MCP/API code.
Do **not** add dependencies.
Do **not** make architectural decisions on behalf of the user.

The only permitted repository change is creation of:

```text
jev_lite/PHASE1F_HUMAN_DECISION_MATRIX.md
```

---

# 1. EXECUTIVE SUMMARY

Phase 1E established that **all 10 architectural decision gates remain UNRESOLVED**. No architectural decisions have been made. The Jev-Lite governance core is complete and stable (58/58 tests passing), but the bridge that would connect it to OpenCode/oh-my-openagent cannot be implemented until the human project owner resolves each gate.

This document converts the Phase 1E gate analysis into a **concise, actionable approval matrix**. Each gate is presented with its options, evidence, consequences, and a decision record line for the human owner.

**The human must decide. This document does not choose.**

```text
PHASE 1F COMPLETE — HUMAN DECISION MATRIX READY
```

---

# 2. CURRENT ARCHITECTURAL STATE

### What Exists

| Component | Status | Evidence |
|-----------|--------|----------|
| Jev-Lite core | Complete | 9 modules, 58/58 tests pass, zero dependencies |
| Jev-Lite tests | Passing | `58 passed in 0.33s` |
| Phase 1A benchmark | Complete | Laya rejected (20% vs 80% deterministic) |
| Phase 1B report | Written | `PHASE1B_REPORT.md` |
| Phase 1C audit | Complete | Integration boundary clear |
| Phase 1D design | Complete | Bridge specification written |
| Phase 1E audit | Complete | 10 gates documented, all UNRESOLVED |
| OpenCode MCP servers | 6 configured | playwright, context7, composio, searxng, llamaparse, blender |
| OpenCode agents | 2 defined | `reviewer-free.md`, `reviewer-zai.md` |
| OpenCode plugins | 2 present | `opencode-jev-router` (shadow), `opencode-context-cache` |
| oh-my-openagent.json | Does NOT exist at project root | Not found in repository |
| `.opencode/agents/` | Contains agent definitions | Markdown with YAML frontmatter |
| Bridge code | Does NOT exist | No implementation yet |

### What Is Protected

- `jev_lite/` — all source files and tests (zero dependencies, immutable)
- `opencode.json` — OpenCode configuration
- `.opencode/` — agents, plugins, skills
- `vedic_astrology/` — unrelated astrology system
- All Phase 1B–1E reports

### What Is Unresolved

All 10 decision gates (see Section 3). Zero of 18 Phase 1F entry criteria met.

---

# 3. MASTER DECISION MATRIX

| # | Decision Gate | Options | Status | Depends On | Human Action Required |
|---|--------------|---------|--------|------------|----------------------|
| 1 | Transport Mechanism | CLI/Subprocess, MCP, HTTP/Local API | UNRESOLVED | — | Choose transport(s) |
| 2 | Bridge Location | Inside `jev_lite/`, Outside `jev_lite/`, Inside `.opencode/` | UNRESOLVED | Gate 1 (partially) | Choose location |
| 3 | Protocol Shape | Request/Response contract fields | UNRESOLVED | — | Approve contract |
| 4 | Versioning | 1, 2, or 3 version fields | UNRESOLVED | — | Choose approach |
| 5 | Security Model | Subprocess permissions, binding, validation | UNRESOLVED | Gate 1 | Define boundaries |
| 6 | Timeout/Retry/Idempotency | Timeout value, caching policy, concurrent support | UNRESOLVED | Gate 1 | Define behavior |
| 7 | OpenCode Integration | MCP, Plugin, Agent, Hook | UNRESOLVED | Gate 1, Gate 2 | Choose mechanism |
| 8 | oh-my-openagent Integration | Unknown (configuration location unclear) | UNRESOLVED | Gate 7 | Clarify + choose |
| 9 | Bridge Language | Python (strongly indicated), Node.js | UNRESOLVED | Gate 1 | Confirm language |
| 10 | Bridge Dependency Policy | Zero-dep, MCP library, HTTP framework | UNRESOLVED | Gate 1, Gate 9 | Define policy |

---

# 4. GATE-BY-GATE DECISION RECORDS

---

## Gate 1 — Transport Mechanism

### Decision
Which transport mechanism(s) will the bridge use to connect OpenCode/oh-my-openagent to Jev-Lite?

### Why It Matters
The transport determines the bridge architecture, configuration, security model, and integration mechanism. All other gates depend on this choice.

### Evidence
- OpenCode is Node.js-based; Jev-Lite is Python (language boundary)
- OpenCode has 6 MCP servers configured; Python MCP demonstrated via `uvx --python 3.12 blender-mcp`
- OpenCode agents use `mode: subagent` with `bash: deny` by default
- OpenCode has a plugin system but it appears Node.js-based
- No hooks are configured in `opencode.json`
- `vedic_astrology/web/app.py` is Flask-based (HTTP expertise exists)
- Jev-Lite classification takes ~1-2s (warm)

### Available Options

#### Option A — CLI/Subprocess

**Meaning**: Bridge invoked as `python -m jev_lite` via subprocess. OpenCode or an agent executes a shell command and captures stdout.

**Technical requirements**:
- Python available on PATH
- Subprocess execution permission for the calling agent
- JSON serialization via stdout/stderr
- Exit code semantics defined

**Files/configuration affected later**:
- `opencode.json` (agent permissions may need `bash: allow`)
- Bridge executable wrapper

**Dependencies**: None beyond Python itself

**Benefits**:
- Lowest complexity — no new infrastructure
- Preserves Jev-Lite zero-dependency status
- Natural process isolation
- No protocol overhead

**Trade-offs**:
- Node.js/Python language boundary
- Process startup overhead (~1-2s)
- Manual JSON serialization
- Error handling via exit codes
- `bash: deny` in agent definitions may block execution

**Risks**:
- Subprocess permissions may not allow bash execution
- Process management complexity with concurrent requests
- Environment variable passing must be controlled

**Unknowns**:
- Can OpenCode subagents execute Python with `bash: deny`?
- What is OpenCode's subprocess timeout behavior?

#### Option B — MCP

**Meaning**: Bridge exposes Jev-Lite as an MCP tool. OpenCode's existing MCP infrastructure invokes it via the MCP protocol.

**Technical requirements**:
- Python MCP server library (e.g., `mcp`, `fastmcp`)
- MCP server configuration in `opencode.json`
- MCP server must be running and discoverable
- Tool schema must be designed

**Files/configuration affected later**:
- `opencode.json` (new MCP server entry)
- Bridge MCP server code
- Tool schema definition

**Dependencies**: Python MCP library (bridge-layer only, not Jev-Lite core)

**Benefits**:
- Leverages existing OpenCode MCP infrastructure (6 servers)
- No Node.js/Python boundary issue (protocol-based)
- Built-in tool schema, error handling, audit trail
- Other agents/tool systems can also invoke the MCP server
- Python MCP pattern demonstrated (blender-mcp uses `uvx --python`)

**Trade-offs**:
- Adds a Python MCP dependency
- MCP server lifecycle management (who starts/stops?)
- Configuration must be added to `opencode.json`
- MCP protocol overhead vs direct CLI
- Server crash = governance unavailable

**Risks**:
- MCP server must bind to a port or use stdio transport
- Security: MCP server could expose more than intended
- Lifecycle management complexity

**Unknowns**:
- Which Python MCP library is compatible with Python 3.14.6?
- Does OpenCode support `python -m` MCP servers or only `npx`?
- How does OpenCode discover and load MCP servers?

#### Option C — HTTP/Local API

**Meaning**: Bridge runs a lightweight HTTP server. OpenCode makes HTTP requests to localhost.

**Technical requirements**:
- Web framework (Flask, FastAPI, uvicorn)
- HTTP server process to be running
- Localhost binding only
- Port management

**Files/configuration affected later**:
- `opencode.json` (HTTP client configuration, if any)
- Bridge HTTP server code
- Port configuration

**Dependencies**: Web framework (bridge-layer only)

**Benefits**:
- Universal transport (any HTTP client can invoke)
- Natural JSON request/response format
- Concurrent request handling
- Can integrate with existing HTTP infrastructure
- Flask expertise exists in repository (`vedic_astrology/web/app.py`)

**Trade-offs**:
- Requires a running HTTP server process
- Adds web framework dependency
- More infrastructure than CLI or MCP
- Server lifecycle management (start/stop/restart)
- Port conflicts possible

**Risks**:
- HTTP server crash = governance unavailable
- Must secure endpoint (localhost only)
- More complex than CLI or MCP

**Unknowns**:
- Does OpenCode have a built-in HTTP client for localhost services?
- What port should the bridge bind to?
- Should the server auto-start or be manual?

### If Approved

Future Phase 1G implementation would be allowed to build the bridge using the chosen transport mechanism(s).

### If Rejected

Implementation path would remain available by selecting a different transport mechanism. No gate is blocked permanently.

### Dependencies

- Gate 2 (Bridge Location) may depend on transport choice
- Gate 5 (Security Model) depends on transport choice
- Gate 6 (Timeout/Retry) depends on transport choice
- Gate 7 (OpenCode Integration) depends on transport choice
- Gate 9 (Bridge Language) may depend on transport choice
- Gate 10 (Dependency Policy) depends on transport choice

### Human Decision

```text
UNRESOLVED — HUMAN DECISION REQUIRED
```

Options: APPROVE OPTION A / APPROVE OPTION B / APPROVE OPTION C / DEFER / REQUEST MORE EVIDENCE

---

## Gate 2 — Bridge Location

### Decision
Where should the bridge code reside in the repository?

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

### Available Options

#### Option A — Inside `jev_lite/` (e.g., `jev_lite/bridge/`)

**Meaning**: Bridge code lives within the existing `jev_lite/` package.

**Benefits**: Single package, natural import paths, same deployment model

**Trade-offs**: Violates zero-dependency isolation, mixes governance with integration, changes `jev_lite/` scope

**Risks**: Accidental dependency leakage into core, `__init__.py` pollution

#### Option B — Outside `jev_lite/` (e.g., `bridge/` or `jev_lite_bridge/`)

**Meaning**: Separate package at project root level.

**Benefits**: Clean separation, zero-dependency guarantee preserved, clear responsibility boundaries

**Trade-offs**: Two packages to maintain, cross-package imports, deployment coordination

**Risks**: Circular dependency potential, version coordination needed

#### Option C — Inside `.opencode/` (e.g., `.opencode/jev_lite_bridge/`)

**Meaning**: Bridge code lives within OpenCode configuration directory.

**Benefits**: Co-located with integration mechanisms

**Trade-offs**: `.opencode/` is configuration, not code; unconventional for Python; may be managed differently

**Risks**: Unusual location for executable code, plugin system expects Node.js

### If Approved

Future Phase 1G implementation would be allowed to create bridge code at the chosen location.

### If Rejected

Implementation path would remain available by selecting a different location.

### Dependencies

- Partially depends on Gate 1 (transport choice affects location)
- Affects Gate 7 (OpenCode integration — location determines configuration path)

### Human Decision

```text
UNRESOLVED — HUMAN DECISION REQUIRED
```

Options: APPROVE OPTION A / APPROVE OPTION B / APPROVE OPTION C / DEFER / REQUEST MORE EVIDENCE

---

## Gate 3 — Protocol Shape

### Decision
What is the request/response contract shape for bridge communications?

### Why It Matters
The protocol defines how OpenCode/oh-my-openagent and Jev-Lite exchange governance data. Every integration test and contract test depends on this shape.

### Evidence
- Phase 1D proposed a request envelope with `protocol_version`, `request_id`, `operation`, `task_description`, etc.
- Phase 1D proposed a response envelope with `protocol_version`, `request_id`, `status`, `result`, `error`
- All proposed fields verified against real Jev-Lite interfaces — **no mismatches found**
- `operation` values `classify`, `run`, `complete_round` map to real Jev-Lite methods
- Jev-Lite `run()` returns `{decision, classification, audit_entry, audit_log_format}`
- Jev-Lite `complete_round()` returns `{round, passed, can_retry, escalation, retry_status}`
- `request_id` and `protocol_version` are bridge-level fields (not in Jev-Lite)

### Available Options

#### Option A — Full Protocol with All Proposed Fields

**Meaning**: Use the complete Phase 1D proposed contract with all request and response fields.

**Benefits**: Maximum compatibility, future-proof, all fields verified against Jev-Lite

**Trade-offs**: Larger message size, more fields to implement and test

#### Option B — Minimal Protocol

**Meaning**: Use only the fields strictly required for the first implementation.

**Benefits**: Smaller messages, simpler implementation

**Trade-offs**: May need retroactive additions later, less future-proof

#### Option C — Protocol with `jev_lite_version` in Every Response

**Meaning**: Add `jev_lite_version` field to every response envelope.

**Benefits**: Core compatibility tracking on every message

**Trade-offs**: Additional field in every response

### If Approved

Future Phase 1G implementation would be allowed to implement serialization/deserialization using the approved contract.

### If Rejected

Implementation path would remain available by selecting a different contract shape.

### Dependencies

- Affects Gate 3 (Test/Acceptance Boundary) — contract tests depend on protocol shape
- Affects Gate 4 (Versioning) — protocol version field must match

### Human Decision

```text
UNRESOLVED — HUMAN DECISION REQUIRED
```

Options: APPROVE OPTION A / APPROVE OPTION B / APPROVE OPTION C / DEFER / REQUEST MORE EVIDENCE

---

## Gate 4 — Versioning

### Decision
What versioning approach will the bridge protocol use?

### Why It Matters
Versioning ensures protocol compatibility as the bridge and Jev-Lite evolve over time.

### Evidence
- Jev-Lite has `__version__ = "1.0.0"` (in `__init__.py`)
- Protocol version is needed for compatibility negotiation
- Bridge implementation will change over time
- Jev-Lite core must remain unchanged (protected)
- Phase 1D proposed three version fields: `protocol_version`, `jev_lite_version`, `bridge_version`

### Available Options

#### Option A — Three Version Fields

**Meaning**: Include `protocol_version`, `jev_lite_version`, and `bridge_version` in every message.

**Benefits**: Maximum flexibility, clear compatibility tracking for each component

**Trade-offs**: Adds complexity to every message, three version fields to manage

#### Option B — Protocol Version Only

**Meaning**: Use only `protocol_version`.

**Benefits**: Simplest, smallest message footprint

**Trade-offs**: May need retroactive additions for core compatibility tracking later

#### Option C — Protocol + Jev-Lite Version

**Meaning**: Use `protocol_version` and `jev_lite_version`.

**Benefits**: Balances simplicity with core compatibility tracking

**Trade-offs**: Bridge version not explicitly tracked per message

### If Approved

Future Phase 1G implementation would be allowed to implement version negotiation logic.

### If Rejected

Implementation path would remain available by selecting a different versioning approach.

### Dependencies

- Affects Gate 3 (Protocol Shape) — version fields are part of the protocol
- Affects Gate 3 (Test/Acceptance Boundary) — version compatibility tests

### Human Decision

```text
UNRESOLVED — HUMAN DECISION REQUIRED
```

Options: APPROVE OPTION A / APPROVE OPTION B / APPROVE OPTION C / DEFER / REQUEST MORE EVIDENCE

---

## Gate 5 — Security Model

### Decision
What security boundaries and permissions will the bridge enforce?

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

### Available Options

#### Option A — Maximum Restriction

**Meaning**: Read-only filesystem, no network, no environment variables to subprocess, localhost binding only, input validation, rate limiting.

**Benefits**: Maximum security, Jev-Lite integrity guaranteed

**Trade-offs**: May be overly restrictive for some use cases

#### Option B — Balanced Restriction

**Meaning**: Read-only filesystem, localhost binding, no secrets passed, input validation, no rate limiting initially.

**Benefits**: Balanced security and usability

**Trade-offs**: Rate limiting absent initially

#### Option C — Minimal Restriction

**Meaning**: Basic subprocess isolation, localhost binding, input validation.

**Benefits**: Simplest security model

**Trade-offs**: Less protection against misuse

### If Approved

Future Phase 1G implementation would be allowed to implement security controls at the chosen restriction level.

### If Rejected

Implementation path would remain available by selecting a different security model.

### Dependencies

- Depends on Gate 1 (transport choice determines security surface)
- Affects Gate 6 (timeout/retry — security may influence timeout values)

### Human Decision

```text
UNRESOLVED — HUMAN DECISION REQUIRED
```

Options: APPROVE OPTION A / APPROVE OPTION B / APPROVE OPTION C / DEFER / REQUEST MORE EVIDENCE

---

## Gate 6 — Timeout / Retry / Idempotency

### Decision
What timeout, caching, retry, and idempotency behavior will the bridge enforce?

### Why It Matters
These behaviors determine user experience, resource usage, and reliability of the governance system.

### Evidence
- Jev-Lite classification takes ~1-2s (warm)
- Jev-Lite is deterministic — same input → same output
- `RetryState.MAX_FIX_ROUNDS = 3`
- Jev-Lite is single-threaded
- Jev-Lite has no built-in timeout mechanism
- `request_id` enables deduplication
- Bridge should cache results by `request_id` for duplicate handling
- Cache should be bounded and in-memory only
- Jev-Lite internal retries handled by `RetryState` and `escalation.py`

### Available Options

#### Option A — Caching Enabled

**Meaning**: Bridge caches results by `request_id` with bounded LRU eviction.

**Benefits**: Duplicate requests return cached results instantly, reduces Jev-Lite load

**Trade-offs**: Memory overhead, cache invalidation complexity

#### Option B — No Caching

**Meaning**: Every request is executed by Jev-Lite.

**Benefits**: Simplest, no cache management

**Trade-offs**: Duplicate requests are re-executed, slightly higher latency

#### Option C — Caching with Short TTL

**Meaning**: Cache results for a configurable time period.

**Benefits**: Balances performance and freshness

**Trade-offs**: TTL configuration needed, stale results possible

### If Approved

Future Phase 1G implementation would be allowed to implement timeout, caching, and idempotency logic.

### If Rejected

Implementation path would remain available by selecting a different approach.

### Dependencies

- Depends on Gate 1 (transport affects timeout behavior)
- Affects Gate 5 (security may influence timeout and retry)

### Human Decision

```text
UNRESOLVED — HUMAN DECISION REQUIRED
```

Options: APPROVE OPTION A / APPROVE OPTION B / APPROVE OPTION C / DEFER / REQUEST MORE EVIDENCE

---

## Gate 7 — OpenCode Integration Mechanism

### Decision
How will the bridge integrate with OpenCode?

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
- MCP has the strongest existing evidence for Python bridge integration

### Available Options

#### Option A — MCP Tool

**Meaning**: Add a Jev-Lite MCP server to `opencode.json`'s `mcp` section.

**Benefits**: Leverages existing MCP infrastructure, Python MCP pattern proven, built-in schema/error handling, audit trail

**Trade-offs**: MCP server lifecycle, configuration in `opencode.json`, dependency on MCP library

#### Option B — Plugin

**Meaning**: Create an OpenCode plugin that invokes the bridge.

**Benefits**: Follows existing plugin pattern

**Trade-offs**: Plugins appear Node.js-based, Python bridge would need Node.js wrapper, adds complexity

#### Option C — Agent Definition

**Meaning**: Define a Jev-Lite governance agent in `.opencode/agents/` similar to `reviewer-free.md`.

**Benefits**: Follows existing agent pattern, simple to add

**Trade-offs**: Agents are subagents, not hooks; would need explicit invocation; `bash: deny` may block execution

#### Option D — Hook

**Meaning**: Use an OpenCode hook to invoke the bridge before tool calls.

**Benefits**: Automatic invocation, no manual trigger needed

**Trade-offs**: Hooks not currently configured in `opencode.json`, may not be supported, would require OpenCode feature development

### If Approved

Future Phase 1G implementation would be allowed to configure the bridge integration in OpenCode.

### If Rejected

Implementation path would remain available by selecting a different integration mechanism.

### Dependencies

- Depends on Gate 1 (transport choice affects integration mechanism)
- Depends on Gate 2 (location affects configuration path)
- Affects Gate 8 (oh-my-openagent integration)

### Human Decision

```text
UNRESOLVED — HUMAN DECISION REQUIRED
```

Options: APPROVE OPTION A / APPROVE OPTION B / APPROVE OPTION C / APPROVE OPTION D / DEFER / REQUEST MORE EVIDENCE

---

## Gate 8 — oh-my-openagent Integration Mechanism

### Decision
How will the bridge integrate with oh-my-openagent?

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
- Integration mechanism may be the same as OpenCode (MCP, agent, or plugin)

### Available Options

#### Option A — Same as OpenCode Integration

**Meaning**: Use whatever mechanism is chosen for OpenCode (MCP, plugin, agent, or hook).

**Benefits**: Consistent integration, single bridge serves both platforms

**Trade-offs**: May not account for oh-my-openagent-specific requirements

#### Option B — Separate oh-my-openagent Configuration

**Meaning**: Create a separate `oh-my-openagent.json` or equivalent configuration.

**Benefits**: Platform-specific configuration, clear separation

**Trade-offs**: Duplicate configuration, maintenance overhead, unknown file location

#### Option C — Agent Definition in `.opencode/agents/`

**Meaning**: Add a Jev-Lite governance agent definition alongside existing agents.

**Benefits**: Follows existing pattern, `.opencode/agents/` may already be the oh-my-openagent configuration

**Trade-offs**: May not be the correct home for oh-my-openagent configuration

### If Approved

Future Phase 1G implementation would be allowed to configure the bridge integration for oh-my-openagent.

### If Rejected

Implementation path would remain available by selecting a different integration mechanism.

### Dependencies

- Depends on Gate 7 (OpenCode integration mechanism)
- Requires clarification on oh-my-openagent configuration location

### Human Decision

```text
UNRESOLVED — HUMAN DECISION REQUIRED (INSUFFICIENT REPOSITORY EVIDENCE)
```

Options: APPROVE OPTION A / APPROVE OPTION B / APPROVE OPTION C / DEFER / REQUEST MORE EVIDENCE

**Note**: Repository evidence is insufficient to fully evaluate this gate. The location and format of oh-my-openagent configuration must be clarified before a decision can be made.

---

## Gate 9 — Bridge Language

### Decision
What language will the bridge be written in?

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

### Available Options

#### Option A — Python

**Meaning**: Bridge is written in Python, same language as Jev-Lite.

**Benefits**: Natural fit, same language, zero translation layer, `uvx --python` pattern proven for MCP, `python -m jev_lite` invokable

**Trade-offs**: Must bridge Node.js/Python boundary via subprocess or MCP

#### Option B — Node.js

**Meaning**: Bridge is written in Node.js, same language as OpenCode.

**Benefits**: Matches OpenCode ecosystem, npm packages available

**Trade-offs**: Would need to call Python via subprocess anyway, adds complexity, translation layer needed

#### Option C — Language-Agnostic (e.g., via gRPC)

**Meaning**: Bridge uses a language-agnostic protocol.

**Benefits**: Maximum flexibility

**Trade-offs**: Not practical for this scale, adds significant complexity

### If Approved

Future Phase 1G implementation would be allowed to write bridge code in the chosen language.

### If Rejected

Implementation path would remain available by selecting a different language.

### Dependencies

- Depends on Gate 1 (transport choice may influence language)
- Affects Gate 10 (dependency policy)

### Human Decision

```text
UNRESOLVED — HUMAN DECISION REQUIRED
```

Options: APPROVE OPTION A / APPROVE OPTION B / APPROVE OPTION C / DEFER / REQUEST MORE EVIDENCE

**Note**: Python is strongly indicated by existing evidence (`uvx --python` pattern, `python -m jev_lite`), but this is not an explicit decision.

---

## Gate 10 — Bridge Dependency Policy

### Decision
What dependencies are allowed in the bridge layer?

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

### Available Options

#### Option A — Zero Dependencies

**Meaning**: Bridge has zero third-party dependencies, like Jev-Lite core.

**Benefits**: Maximum isolation, no dependency management, CLI-only transport possible

**Trade-offs**: Limits transport to CLI only (no MCP, no HTTP without stdlib hacks)

#### Option B — MCP Library Dependency

**Meaning**: Bridge depends on a Python MCP library.

**Benefits**: Enables MCP transport, single dependency

**Trade-offs**: Adds one dependency, dependency compatibility must be verified

#### Option C — Web Framework Dependency

**Meaning**: Bridge depends on a Python web framework.

**Benefits**: Enables HTTP transport

**Trade-offs**: Adds one dependency, more infrastructure

#### Option D — Multiple Transport Dependencies

**Meaning**: Bridge depends on MCP library and/or web framework.

**Benefits**: Maximum flexibility

**Trade-offs**: More dependencies, more maintenance burden, compatibility matrix larger

### If Approved

Future Phase 1G implementation would be allowed to add dependencies to the bridge layer.

### If Rejected

Implementation path would remain available by selecting a different dependency policy.

### Dependencies

- Depends on Gate 1 (transport determines which dependencies are needed)
- Depends on Gate 9 (language determines dependency ecosystem)

### Human Decision

```text
UNRESOLVED — HUMAN DECISION REQUIRED
```

Options: APPROVE OPTION A / APPROVE OPTION B / APPROVE OPTION C / APPROVE OPTION D / DEFER / REQUEST MORE EVIDENCE

---

# 5. DECISION DEPENDENCY GRAPH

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
   ├──→ Gate 4 (Versioning)
   │    └── Protocol version field must match
   │
   └──→ Test/Acceptance Boundary
        └── Contract tests depend on protocol shape

Gate 7 — OpenCode Integration
   │
   └──→ Gate 8 (oh-my-openagent Integration)
        └── oh-my-openagent likely uses same or similar mechanism

MUST DECIDE FIRST:
  - Gate 1 (Transport) — all other gates depend on it
  - Gate 3 (Protocol Shape) — independent but foundational

CAN DECIDE IN PARALLEL:
  - Gate 4 (Versioning) — only depends on Gate 3
  - Gate 5 (Security Model) — depends on Gate 1 but not Gate 2
  - Gate 6 (Timeout/Retry) — depends on Gate 1
  - Gate 9 (Bridge Language) — depends on Gate 1
  - Gate 10 (Dependency Policy) — depends on Gates 1 and 9
```

---

# 6. MINIMUM DECISION SET

### Must Decide First

| Gate | Reason |
|------|--------|
| Gate 1 (Transport) | All other gates depend on transport choice |
| Gate 3 (Protocol Shape) | Foundational contract, independent of transport |

### Can Decide in Parallel with Gate 1

| Gate | Reason |
|------|--------|
| Gate 4 (Versioning) | Only depends on Gate 3 |
| Gate 5 (Security Model) | Depends on transport but not on location |
| Gate 6 (Timeout/Retry) | Depends on transport |
| Gate 9 (Bridge Language) | Depends on transport |
| Gate 10 (Dependency Policy) | Depends on transport and language |

### Must Wait for Gate 1 + Gate 2

| Gate | Reason |
|------|--------|
| Gate 7 (OpenCode Integration) | Depends on transport and location |
| Gate 8 (oh-my-openagent Integration) | Depends on Gate 7 + evidence gap |

---

# 7. PHASE 1G ENTRY CHECKLIST

Phase 1G (bridge implementation) may begin only when ALL of the following are true:

```text
[ ] Gate 1 — Transport Mechanism approved
[ ] Gate 2 — Bridge Location approved
[ ] Gate 3 — Request protocol approved
[ ] Gate 3 — Response protocol approved
[ ] Gate 4 — Versioning approach approved
[ ] Gate 5 — Security model approved
[ ] Gate 6 — Timeout/retry behavior approved
[ ] Gate 7 — OpenCode integration mechanism confirmed
[ ] Gate 8 — oh-my-openagent integration mechanism confirmed
[ ] Gate 9 — Bridge language approved
[ ] Gate 10 — Bridge dependency policy approved
[ ] 58 existing Jev-Lite tests still passing (verification)
[ ] All Phase 1E gates have human approval
[ ] No Jev-Lite source files modified (isolation)
[ ] No OpenCode configuration changed (isolation)
[ ] No oh-my-openagent configuration changed (isolation)
```

### Current Status

**0 of 16 criteria met.** All gates are UNRESOLVED and require human decision.

```text
Phase 1G implementation authorization:
NOT AUTHORIZED
```

---

# 8. HUMAN DECISION RECORD TEMPLATE

Copy and fill in this template to record decisions:

```text
JEv-Lite Bridge Decision Record

Gate 1 — Transport Mechanism:
Decision: __________________
(APPROVE OPTION A / APPROVE OPTION B / APPROVE OPTION C / DEFER / REQUEST MORE EVIDENCE)

Gate 2 — Bridge Location:
Decision: __________________
(APPROVE OPTION A / APPROVE OPTION B / APPROVE OPTION C / DEFER / REQUEST MORE EVIDENCE)

Gate 3 — Protocol Shape:
Decision: __________________
(APPROVE OPTION A / APPROVE OPTION B / APPROVE OPTION C / DEFER / REQUEST MORE EVIDENCE)

Gate 4 — Versioning:
Decision: __________________
(APPROVE OPTION A / APPROVE OPTION B / APPROVE OPTION C / DEFER / REQUEST MORE EVIDENCE)

Gate 5 — Security Model:
Decision: __________________
(APPROVE OPTION A / APPROVE OPTION B / APPROVE OPTION C / DEFER / REQUEST MORE EVIDENCE)

Gate 6 — Timeout/Retry/Idempotency:
Decision: __________________
(APPROVE OPTION A / APPROVE OPTION B / APPROVE OPTION C / DEFER / REQUEST MORE EVIDENCE)

Gate 7 — OpenCode Integration:
Decision: __________________
(APPROVE OPTION A / APPROVE OPTION B / APPROVE OPTION C / APPROVE OPTION D / DEFER / REQUEST MORE EVIDENCE)

Gate 8 — oh-my-openagent Integration:
Decision: __________________
(APPROVE OPTION A / APPROVE OPTION B / APPROVE OPTION C / DEFER / REQUEST MORE EVIDENCE)

Gate 9 — Bridge Language:
Decision: __________________
(APPROVE OPTION A / APPROVE OPTION B / APPROVE OPTION C / DEFER / REQUEST MORE EVIDENCE)

Gate 10 — Bridge Dependency Policy:
Decision: __________________
(APPROVE OPTION A / APPROVE OPTION B / APPROVE OPTION C / APPROVE OPTION D / DEFER / REQUEST MORE EVIDENCE)
```

For each decision, the following values are allowed:
- `APPROVE OPTION A` — Select the first listed option for that gate
- `APPROVE OPTION B` — Select the second listed option for that gate
- `APPROVE OPTION C` — Select the third listed option for that gate
- `APPROVE OPTION D` — Select the fourth listed option for that gate (where applicable)
- `DEFER` — Postpone this decision to a later phase
- `REQUEST MORE EVIDENCE` — Need additional repository investigation before deciding

No default selection is provided for any gate.

---

# 9. OPEN QUESTIONS

### Evidence Gaps

| # | Question | Why It Matters | Blocks Implementation | Belongs To |
|---|----------|----------------|----------------------|------------|
| 1 | Where is oh-my-openagent configuration stored? | Gate 8 cannot be decided without knowing the configuration format and location | Yes | Gate 8 |
| 2 | What are the 15 oh-my-openagent agents? | Gate 8 needs to know the existing agent structure | Yes | Gate 8 |
| 3 | Can OpenCode subagents execute Python commands given `bash: deny`? | CLI transport depends on subprocess execution | Yes | Gates 1, 7 |
| 4 | Does OpenCode support Python MCP via `uvx --python`? | MCP transport depends on this capability | Yes | Gates 1, 7 |
| 5 | How does `opencode-jev-router` work in shadow mode? | May affect integration strategy | Partially | Gate 7 |
| 6 | Are OpenCode hooks supported? | Hook integration depends on this | Partially | Gate 7 |
| 7 | What Python MCP libraries are available for Python 3.14.6? | MCP transport depends on a compatible library | Yes | Gates 1, 10 |
| 8 | Where is oh-my-openagent configuration? | Duplicate of #1 | Yes | Gate 8 |

### Design Decisions Required

| # | Question | Why It Matters | Blocks Implementation | Belongs To |
|---|----------|----------------|----------------------|------------|
| 9 | Default timeout value? | Gate 6 needs a specific value | Yes | Gate 6 |
| 10 | Cache eviction policy? | Gate 6 needs a specific strategy | Yes | Gate 6 |
| 11 | Cache size limit? | Gate 6 needs bounds | Yes | Gate 6 |
| 12 | Bridge package name? | Gate 2 needs a specific name | Yes | Gate 2 |
| 13 | Protocol version? | Gate 4 needs a specific value | Yes | Gate 4 |
| 14 | Should `request_id` be generated by bridge or caller? | Protocol design question | Yes | Gate 3 |
| 15 | Should the bridge support concurrent requests? | Jev-Lite is single-threaded | Yes | Gate 6 |
| 16 | Should MCP server auto-start or be manually started? | MCP transport lifecycle | Yes | Gates 1, 7 |

---

# 10. PROTECTED COMPONENTS

The following components remain untouched and must not be modified unless explicitly authorized:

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
  PHASE1B_REPORT.md
  PHASE1C_INTEGRATION_BOUNDARY_AUDIT.md
  PHASE1D_BRIDGE_DESIGN.md
  PHASE1E_DECISION_GATE_AUDIT.md
  PHASE1F_HUMAN_DECISION_MATRIX.md (this file)

opencode.json
AGENTS.md
.opencode/ (agents, plugins, skills)
MCP configuration
Plugin configuration
vedic_astrology/
.omo/plans/
```

---

# 11. EXPLICIT NON-CHANGES

The following were intentionally left untouched during all phases:

```text
Jev-Lite Implementation:
  - All files in jev_lite/ — unchanged
  - All files in jev_lite/tests/ — unchanged
  - jev_lite/PHASE1B_REPORT.md — unchanged
  - jev_lite/PHASE1C_INTEGRATION_BOUNDARY_AUDIT.md — unchanged
  - jev_lite/PHASE1D_BRIDGE_DESIGN.md — unchanged
  - jev_lite/PHASE1E_DECISION_GATE_AUDIT.md — unchanged

Configuration Files:
  - opencode.json — unchanged
  - AGENTS.md — unchanged
  - .opencode/ — unchanged
  - MCP configuration — unchanged
  - Plugin configuration — unchanged

Repository Files:
  - vedic_astrology/ — unchanged
  - .omo/plans/ — unchanged

Bridge:
  - NOT IMPLEMENTED

Dependencies:
  - NONE ADDED

oh-my-openagent:
  - NO CONFIGURATION CHANGED
```

---

# 12. FINAL STATUS

```text
PHASE 1F COMPLETE — HUMAN DECISION MATRIX READY
```

### Summary

1. **All 10 gates are UNRESOLVED** — no architectural decisions have been made
2. **Gate 1 (Transport) is the primary blocker** — all other gates depend on it
3. **Gate 3 (Protocol Shape) is foundational** — independent of transport but must be approved early
4. **MCP has the strongest existing evidence** for OpenCode integration (6 MCP servers configured, Python MCP demonstrated via `uvx --python`)
5. **Python is strongly indicated** as the bridge language (`uvx --python` pattern exists, `python -m jev_lite` invokable)
6. **oh-my-openagent evidence is insufficient** — configuration location and capabilities are unclear
7. **All 58 Jev-Lite tests pass** — the core is stable and ready for integration
8. **All protected components remain unchanged** — zero modifications to Jev-Lite core or configuration
9. **16 Phase 1F entry criteria** must be met before implementation can begin
10. **Human approval is required** for all 10 decision gates
11. **Phase 1G implementation authorization: NOT AUTHORIZED**

### What This Document Does NOT Do

- Does NOT select any transport mechanism
- Does NOT choose any bridge location
- Does NOT approve any protocol shape
- Does NOT resolve any security question
- Does NOT set any timeout value
- Does NOT modify any configuration
- Does NOT implement any bridge code
- Does NOT add any dependencies
- Does NOT create any integration tests
- Does NOT make any architectural decision on behalf of the human project owner

### What This Document DOES

- Presents all 10 decision gates with options and evidence
- Provides a master decision matrix for quick review
- Defines decision dependencies and parallel decision opportunities
- Includes a copy/paste decision record template
- Lists open questions and evidence gaps
- Defines Phase 1G entry criteria
- Confirms protected components
- Documents explicit non-changes

---

*Human decision matrix prepared: 2026-09-23*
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
*Phase 1G authorization: NOT AUTHORIZED*
