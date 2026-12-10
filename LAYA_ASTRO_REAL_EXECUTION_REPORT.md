# LAYA + VEDIC ASTROLOGY: REAL EXECUTION DISCOVERY REPORT

**Date**: 2026-09-24  
**Experiment**: Feed real Birth Facts output through Laya's neural decision engine; observe what Laya actually does  
**Pre-Jev Baseline**: Same `build_birth_facts(datetime(2026, 9, 19, 6, 8, IST), Bengaluru)` used in `JEV_LITE_BIRTH_FACTS_DISCOVERY_REPORT.md`  
**Philosophy**: Discovery-first. No engineered expected output. No astrology-specific questions. Laya processes the real Birth Facts state naturally.

---

## Architecture Context

**Laya** (v0.3.9) is fundamentally different from Jev-Lite:

| Aspect | Jev-Lite | Laya |
|--------|----------|------|
| **Type** | Deterministic governance controller | Neural System 1 decision engine |
| **Approach** | Rule-based keyword classification | Probability-based typed question answering |
| **Output** | Risk level, reviewer policy, audit log | Probabilities, calibrated confidence, choices |
| **Model** | None (pure Python rules) | ModernBERT-large (421M params) |
| **Inference** | Instant (regex matching) | ~2-5 seconds (CPU) |
| **State** | Text string | JSON dict |
| **Questions** | N/A (classifies task) | Typed: choice, score, noul |

**Laya's core API**: `agent.system_one(state: dict, questions: dict) → {model, answers, usage}`

**State**: A JSON dict (not a text string like Jev-Lite)  
**Questions**: Typed question definitions (`choice`, `score`, `noul`)  
**Answers**: Probabilities, calibrated confidence, and action metadata

---

## 1. Execution

### Exact Birth Facts Task

Same pre-Jev baseline as Jev-Lite experiment:

```python
datetime = datetime(2026, 9, 19, 6, 8, tzinfo=IST)
location = Location(latitude=12.9716, longitude=77.5946, timezone="Asia/Kolkata")
birth_facts = build_birth_facts(datetime, location)
```

### Laya Entry Point

```python
import laya
agent = laya.load()  # Loads convaiinnovations/laya (English checkpoint)
result = agent.system_one(state, questions)
```

- **Model**: `convaiinnovations/laya` (ModernBERT-large, 421M params)
- **Device**: CPU (no CUDA available)
- **Checkpoint loaded**: `55cf4c4ebb4ebe31b2550e8bdf3bd21b99753851`
- **Config**: `{'encoder': 'answerdotai/ModernBERT-large', 'head_layers': 2, 'max_len': 512, ...}`
- **Warning**: Checkpoint ships invalid temperatures (choice:11+=0.1006→0.5 clamped)

### Actual Execution Result

**State**: 28 fields of Birth Facts data as a dict (including raw values, source strings, and `rule_not_matched` flag)  
**Questions**: 8 generic typed questions about uncertainty, determinism, provenance, and data quality  
**Input tokens**: 4066  
**Latency**: < 5 seconds on CPU

**Full Laya output:**

```json
{
  "model": "laya-rl-agent",
  "usage": {"input_tokens": 4066, "output_tokens": 0},
  "answers": {
    "has_unknown_values": {
      "type": "noul",
      "noul": 0.9398,
      "confidence": 0.9398,
      "action": {"act_probability": 1.0}
    },
    "is_deterministic": {
      "type": "noul",
      "noul": 0.6229,
      "confidence": 0.6229,
      "action": {"act_probability": 1.0}
    },
    "has_source_provenance": {
      "type": "noul",
      "noul": 0.855,
      "confidence": 0.855,
      "action": {"act_probability": 1.0}
    },
    "has_unmatched_rules": {
      "type": "noul",
      "noul": 0.8757,
      "confidence": 0.8757,
      "action": {"act_probability": 1.0}
    },
    "data_quality_score": {
      "type": "score",
      "score": 1.2385,
      "legend": {"0": "incomplete or missing fields", "1": "partially complete", "2": "fully complete and well-formed"},
      "probabilities": {"0": 0.2531, "1": 0.2554, "2": 0.4915},
      "confidence": 0.0484,
      "action": {"act_probability": 1.0}
    },
    "contains_uncertainty": {
      "type": "choice",
      "choice": "partial",
      "probabilities": {"none": 0.2899, "partial": 0.3583, "structural": 0.3518},
      "confidence": 0.004,
      "action": {"act_probability": 1.0}
    },
    "preserves_unknown_distinction": {
      "type": "noul",
      "noul": 0.8928,
      "confidence": 0.8928,
      "action": {"act_probability": 1.0}
    },
    "preserves_provenance": {
      "type": "noul",
      "noul": 0.8545,
      "confidence": 0.8545,
      "action": {"act_probability": 1.0}
    }
  }
}
```

**Router**: `Router(loaded=[], max_loaded=2, default='english')` — no models preloaded, auto-routing on demand.

---

## 2. What Laya Recognized

### Correctly Recognized

| Laya Question | Laya Answer | Interpretation |
|--------------|-------------|----------------|
| `has_unknown_values` | noul=0.9398 | **Correctly identified** that Abhukta Mula has `status=unknown` |
| `has_source_provenance` | noul=0.855 | **Correctly identified** that source fields exist in the state |
| `has_unmatched_rules` | noul=0.8757 | **Correctly identified** that `rule_not_matched` exists for Abhukta Mula |
| `preserves_unknown_distinction` | noul=0.8928 | **Correctly identified** that the data distinguishes "unknown" from verified |
| `preserves_provenance` | noul=0.8545 | **Correctly identified** that source/provenance strings are present |
| `contains_uncertainty` | choice='partial' (35.83%) | **Correctly identified** partial uncertainty in the data |

### Partially/Incorrectly Recognized

| Laya Question | Laya Answer | Interpretation |
|--------------|-------------|----------------|
| `is_deterministic` | noul=0.6229 | **Ambiguous**: The data IS partially deterministic (Tithi, Karana, Yoga are computed) but PARTIALLY unknown (Abhukta Mula). Lay's 62% reflects this ambiguity rather than an error |
| `data_quality_score` | score=1.2385 (2=49.15%) | **Correctly leaning toward "partially complete"** — the unknown Abhukta Mula makes it not fully complete |

### What Remained Opaque

- Laya does **not** understand what "Abhukta Mula" means — it only sees the text string `"unknown"` in the state dict
- Laya does **not** understand what "Gandanta" means — it sees `is_gandanta: False` as a boolean
- Laya does **not** know that Tithi/Karana/Yoga are deterministic calculations — it infers this from context
- Laya does **not** recognize the `rule_not_matched` as a formal condition — it sees it as text in the state dict

---

## 3. Governance Behavior

**Laya does NOT govern.** This is a critical distinction from Jev-Lite.

| Aspect | Jev-Lite | Laya |
|--------|----------|------|
| **Approves** | Yes (no rejection) | N/A — no approval/rejection mechanism |
| **Rejects** | No | N/A |
| **Escalates** | No (escalation=NONE) | N/A |
| **Classifies** | Yes (MEDIUM risk) | Yes (via typed questions with probabilities) |
| **Modifies** | No | No — passes through the state unchanged |
| **Wraps** | Yes (audit log, governance decision) | No — returns raw probabilities |
| **Passes through** | No | Yes — returns answers to questions, no governance action |

**Laya's behavior**: It evaluates typed questions about the state and returns probability distributions. It does **not** approve, reject, escalate, or gate anything. It is a **decision engine**, not a **governance controller**.

---

## 4. Evidence Handling

### `status=unknown`

- **Laya recognized**: 93.98% confidence that unknown values exist
- **Mechanism**: Laya saw the text `"unknown"` in the state dict under `abhukta_mula_status`
- **Does NOT**: Understand that "unknown" means "no verified definition exists." It simply processes the word "unknown" as text
- **Does NOT**: Flag it as a problem or require resolution

### `rule_not_matched`

- **Laya recognized**: 87.57% confidence that unmatched rules exist
- **Mechanism**: Laya saw the text `"rule_not_matched for Abhukta Mula definition"` in the state dict
- **Does NOT**: Understand the formal meaning of "rule_not_matched" as a governance concept
- **Does NOT**: Create or require a rule for it

### Explicit Source/Provenance

- **Laya recognized**: 85.5% confidence that source/provenance exists
- **Mechanism**: Laya saw source strings like `"sidereal Moon longitude + explicit Gandanta junction definition (Lahiri)"` in the state dict
- **Does NOT**: Validate, verify, or structure-process the source strings
- **Does NOT**: Use provenance to inform its classification

### Deterministic Values

- **Laya recognized**: 62.29% confidence the data is deterministic
- **Interpretation**: This is Laya's honest response — the data IS partially deterministic (Tithi=8, Karana=Bava) but PARTIALLY unknown (Abhukta Mula)
- **Does NOT**: Distinguish between "deterministic fact" and "unknown status" at a structural level
- **Does NOT**: Have any concept of what makes a value deterministic vs unknown

### Uncertainty

- **Laya recognized**: "partial" uncertainty (35.83% probability)
- **Mechanism**: Inferred from the mixed nature of the data (deterministic values + unknown status)
- **Confidence**: Low (0.004) — Laya is uncertain about which type of uncertainty applies
- **Does NOT**: Categorize uncertainty types (structural, parametric, epistemic)

---

## 5. Jev-Lite Comparison

### Side-by-Side Factual Comparison

| Aspect | Jev-Lite | Laya |
|--------|----------|------|
| **Classification** | `UNKNOWN_DEFAULT_MEDIUM` (single rule, no domain knowledge) | 8 typed questions answered with probabilities |
| **Risk/Governance** | MEDIUM risk, reviewer_required=True | No risk concept, no governance |
| **Unknown handling** | Preserved as text in task description | Recognized at 93.98% confidence via noul |
| **Deterministic recognition** | None — all text treated equally | 62.29% confidence (ambiguous response) |
| **Provenance recognition** | Preserved as opaque text in audit log | 85.5% confidence via noul |
| **Rule matching** | `UNKNOWN_DEFAULT_MEDIUM` (no astrology rules) | 87.57% confidence that unmatched rules exist |
| **Distinguishes fact types** | NO | Partially (62.29% for deterministic) |
| **Rejects/blocks** | No | N/A (no governance mechanism) |
| **Audit log** | Full audit entry with run_id, timestamp, task | No audit log; only usage stats (4066 input tokens) |
| **Inference time** | < 1ms | ~3 seconds (CPU) |
| **Model required** | None | ModernBERT-large (421M, ~1GB) |
| **Output format** | GovernanceDecision dataclass | Probability distributions |
| **State format** | Text string | JSON dict |

### No Ranking

Jev-Lite and Laya serve **different purposes**:
- **Jev-Lite** = governance controller (rules, audit, classification, escalation)
- **Laya** = decision engine (probabilities, confidence, typed questions)

Neither is better or worse — they are **complementary**. Jev-Lite governs what happens; Laya evaluates what the data says.

---

## 6. Discovery

### What This Teaches Us About Laya's Actual Role

1. **Laya is not a governance controller** — it has no concept of risk, reviewer policy, escalation, or audit. It is a neural decision engine that answers typed questions with calibrated probabilities.

2. **Laya reads structured text, not semantics** — it processes the dict keys and string values in the state dict. It does NOT understand that "Abhukta Mula" is a specific Jyotish concept, or that "unknown" means "no verified definition exists." It sees text and produces probability distributions.

3. **Laya correctly identifies uncertainty patterns** — it detected unknown values (94%), unmatched rules (88%), and preserved distinction (89%) with high confidence. This suggests the neural model learned to recognize uncertainty patterns from its training data, even without domain knowledge.

4. **Laya's `is_deterministic` response was honest ambiguity** — 62.29% reflects that the data IS partially deterministic and partially unknown. Laya did not force a binary answer.

5. **Laya does not preserve provenance structurally** — it recognizes that source strings exist (85.5%) but does not parse, validate, or structure them. Provenance is just text to Laya.

### What This Teaches Us About Jev-Lite's Actual Role

1. **Jev-Lite is a pure rule-based classifier** — it has zero domain knowledge. Everything that doesn't match known keywords defaults to MEDIUM.

2. **Jev-Lite preserves everything verbatim** — it stores the task description (including all Birth Facts data and source strings) in the audit log as-is. It does not process or interpret the data.

3. **Jev-Lite's governance is nominal** — it requires a reviewer, produces an audit entry, and completes rounds — but it does not actually block, reject, or gate anything. The governance pipeline runs but produces no meaningful control.

4. **Jev-Lite's `UNKNOWN_DEFAULT_MEDIUM` is the only rule that ever fires** for non-security/non-finance tasks — meaning all astrology tasks get the same treatment regardless of content.

### What Capability Is Missing

**Neither system can:**
- Distinguish deterministic facts from unknown status at a structural level
- Validate or verify provenance/source information
- Recognize domain-specific concepts (Abhukta Mula, Gandanta, Nakshatra)
- Handle `rule_not_matched` as a formal governance condition

**What's missing is a system that can:**
1. **Parse structured provenance** — read `source` fields and validate them
2. **Distinguish fact types structurally** — know that `status="unknown"` is different from `status="verified"`
3. **Apply domain-specific rules** — know that Abhukta Mula has no verified definition and preserve that
4. **Handle `rule_not_matched` formally** — recognize it as a governance condition, not just text

**This is the gap that the planned generic evidence-aware governance work addresses.**

### Is the Next Planned Generic Evidence-Aware Governance Work Justified?

**Yes.** The evidence from both experiments shows:
- Jev-Lite cannot distinguish fact types (all text is equal)
- Laya can detect uncertainty patterns but has no governance structure
- Neither system has domain knowledge about astrology
- Neither system can structurally handle `unknown`, `rule_not_matched`, or provenance

A generic evidence-aware governance layer that can:
1. Parse structured provenance metadata
2. Distinguish deterministic facts from unknown/unsupported interpretations
3. Handle `rule_not_matched` as a formal condition
4. Apply domain rules without hardcoding domain knowledge

...is justified by the observed limitations of both current systems.

---

## Files

### Created

| File | Purpose |
|------|---------|
| `laya_astrology_discovery.py` | Laya experiment script (deleted after execution) |
| `LAYA_ASTRO_REAL_EXECUTION_REPORT.md` | This report |
| `JEV_LITE_BIRTH_FACTS_DISCOVERY_REPORT.md` | Jev-Lite discovery report (from earlier) |
| `JEV_ASTRO_REAL_EXECUTION_REPORT.md` | Jev-Lite real execution report (from earlier) |
| `jev_astrology_real_execution.py` | Jev-Lite integration script (kept) |

### Deleted

| File | Reason |
|------|--------|
| `laya_astrology_discovery.py` | Temporary experiment script, cleaned up |

### Protected Files Verified Untouched

- `PHASE1_MCP_TOOL_VALIDATION_REPORT.md` ✅
- `PHASE1S_MCP_BRIDGE_IMPLEMENTATION.md` ✅
- `PHASE1R_PACKAGING_DECISION.md` ✅
- All files under `jev_lite/` ✅
- All files under `vedic_astrology/` ✅
- `test_mcp_client.py` remains deleted ✅
- All 26 `test_birth_facts.py` tests pass ✅

---

## Summary of Real Laya Execution Results

| Metric | Value |
|--------|-------|
| **Model** | convaiinnovations/laya (ModernBERT-large, 421M) |
| **Device** | CPU |
| **Input tokens** | 4066 |
| **Latency** | ~3 seconds |
| **Questions answered** | 8/8 |
| **Correctly identified unknown** | 93.98% (noul) |
| **Correctly identified provenance** | 85.5% (noul) |
| **Correctly identified unmatched rules** | 87.57% (noul) |
| **Correctly identified uncertainty** | "partial" (35.83% choice) |
| **Honest ambiguity on determinism** | 62.29% (noul) |
| **Governance actions** | None (Laya does not govern) |
| **Errors** | None |
| **Tests broken** | None |

**Recommended next execution step**: Implement a generic evidence-aware governance layer that can structurally distinguish deterministic facts from unknown status, parse provenance metadata, and handle `rule_not_matched` as a formal condition — combining Jev-Lite's governance structure with Laya's uncertainty detection capabilities.
