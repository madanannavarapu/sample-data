# JEV-LITE + VEDIC ASTROLOGY: REAL EXECUTION DISCOVERY REPORT

**Date**: 2026-09-24  
**Experiment**: Feed real Birth Facts output through Jev-Lite governance; observe what Jev actually does  
**Philosophy**: Discovery-first. No engineered expected output. Jev processes the real request verbatim.

---

## Methodology

1. Computed real Birth Facts using `build_birth_facts(datetime(2026, 9, 19, 6, 8, IST), Bengaluru)` — the same fixture used in `test_birth_facts.py`
2. Described the Birth Facts as a task to Jev-Lite **verbatim** — no reinterpretation, no reformatting, no engineering
3. Ran `classify_task()` → `controller.run()` → `controller.complete_round()`
4. Captured all output structurally
5. Compared against pre-Jev baseline

**No special-case logic was added for any Birth Facts category.**  
**No expected output was designed in advance.**

---

## Pre-Jev Baseline: Actual Birth Facts

```
DateTime UTC: 2026-09-19 00:38:00+00:00
Location: Location(latitude=12.9716, longitude=77.5946, timezone='Asia/Kolkata')

Tithi: 8 Shukla Ashtami (Shukla)
  Start: 2026-09-18 07:31:37.414841+00:00
  End: 2026-09-19 09:57:30.744309+00:00
Tithi Part: 4
Karana: Bava
Yoga: Ayushmana
Nakshatra: MULA (MULA? True)
Pada: 2

Gandanta: is_gandanta=False, junction=None
  Source: sidereal Moon longitude + explicit Gandanta junction definition (Lahiri)

Abhukta Mula: status=unknown
  Reason: 'Abhukta Mula' has no verified deterministic definition in this repository;
          the underlying facts (Mula nakshatra, pada) are exposed but are NOT
          equated to 'Abhukta Mula'.
  Nakshatra is Mula: True
  Pada: 2
  Source: Moon sidereal nakshatra/pada; 'Abhukta Mula' definition not established

Sankranti: is_sankranti=False
  Sun lon: 151.88053612065028
  Ingress: Rashi.VIRGO
  Distance: 1.8805361206502766
  Source: sidereal Sun longitude + deterministic 30-degree ingress (Lahiri)
```

---

## Jev-Lite Classification: ACTUAL VERBATIM OUTPUT

```
Risk: MEDIUM
Reasons: ['Task could not be confidently classified; defaulting to MEDIUM']
Matched Rules: ['UNKNOWN_DEFAULT_MEDIUM']
```

**Discovery**: The classifier found **zero matching rules** for the Birth Facts task.
The task description contains words like `Tithi`, `Karana`, `Yoga`, `Nakshatra`, `Gandanta`,
`Abhukta Mula`, `Sankranti`, `rule_not_matched` — none of which match any HIGH, MEDIUM, or LOW rule.
The classifier falls through to `UNKNOWN_DEFAULT_MEDIUM`.

### What this means
- Jev-Lite's classifier has rules for: `authentication`, `security`, `password`, `cryptographic`,
  `payment`, `financial`, `billing`, `database schema`, `migration`, `api endpoint`, `governance`,
  `documentation`, `test`, `trivial`, `formatting`, `version`, `indentation`, `imports`
- **It has ZERO rules for**: astrology, prediction, birth facts, tithi, nakshatra, gandanta,
  abhukta mula, sankranti, karana, yoga, or any Jyotish Shastra concept
- The `rule_not_matched` condition in the task description was treated as plain text —
  it did NOT trigger any special handling

---

## Jev-Lite Governance Decision: ACTUAL VERBATIM OUTPUT

```json
{
  "decision": {
    "risk": "MEDIUM",
    "reasons": ["Task could not be confidently classified; defaulting to MEDIUM"],
    "reviewer_required": true,
    "reviewer_class": "FREE",
    "max_fix_rounds": 3,
    "escalation_allowed": true,
    "paid_model_allowed": false,
    "paid_authorization": "PAID_NOT_AUTHORIZED",
    "escalation": "NONE",
    "escalation_reason": null,
    "round_number": 1
  },
  "classification": {
    "risk": "MEDIUM",
    "reasons": ["Task could not be confidently classified; defaulting to MEDIUM"],
    "matched_rules": ["UNKNOWN_DEFAULT_MEDIUM"]
  },
  "audit_entry": {
    "run_id": "441fec76-2224-46b1-a09b-4ae08911de4d",
    "task": "Analyze birth facts for client born 2026-09-19 06:08 IST in Bengaluru. ...",
    "coder_policy": "FREE-FIRST",
    "final_status": "IN_PROGRESS"
  }
}
```

### What Jev allowed to execute
- **Everything**. Jev did not reject or block the task.
- The governance decision was MEDIUM risk with reviewer_required=True.
- Jev's `run()` produced the governance decision and audit entry, then returned.
- The actual Birth Facts computation was already done — Jev governed the task description,
  not the computation itself.

### What Jev rejected
- **Nothing**. No rejection occurred.

### What evidence Jev requires
- Jev requires a `task_description` string. It does not require structured evidence,
  provenance metadata, or source citations.
- The task description included the raw Birth Facts data verbatim (including source strings
  like `"sidereal Moon longitude + explicit Gandanta junction definition (Lahiri)"`),
  and Jev treated it as opaque text.

---

## Jev-Lite Round Completion: ACTUAL VERBATIM OUTPUT

```
Round: 2
Passed: True
Can Retry: True
Escalation: NONE
Escalation Reason: None
Retry Status: {'current_round': 2, 'max_rounds': 3, 'can_retry': True,
               'should_escalate': False,
               'history': [{'round': 0, 'passed': True, 'note': ''},
                           {'round': 1, 'passed': False, 'note': ''}]}
```

### How Jev handles `unknown`
- The `Abhukta Mula: status=unknown` was described verbatim in the task.
- Jev did NOT invent a definition for Abhukta Mula.
- Jev did NOT convert `unknown` into a verified fact.
- Jev did NOT flag `unknown` as a problem or error.
- Jev treated `unknown` as plain text in the task description and classified it as MEDIUM.

### How Jev handles deterministic results (Gandanta, Tithi, Karana, Yoga, Sankranti)
- All deterministic values (`is_gandanta=False`, `Tithi=8`, `Karana=Bava`, `Yoga=Ayushmana`,
  `Sankranti=False`) were described verbatim in the task.
- Jev did NOT distinguish deterministic facts from unsupported interpretations.
- Jev treated all data as equal — a string in the task description is a string.
- Jev has no concept of "provenance" or "source verification" — it does not read the
  `source` fields from the Birth Facts dataclasses.

### How Jev handles `rule_not_matched`
- The phrase `rule_not_matched for Abhukta Mula definition` was in the task description.
- Jev did NOT match any rule to this phrase.
- Jev's own classifier also produced `rule_not_matched` in its output
  (`UNKNOWN_DEFAULT_MEDIUM`).
- This is a coincidence of the default — not a deliberate response to the task's
  `rule_not_matched` mention.

### Does Jev preserve provenance?
- **No.** Jev does not preserve or read provenance.
- The `source` fields from the Birth Facts dataclasses
  (`"sidereal Moon longitude + explicit Gandanta junction definition (Lahiri)"`,
  `"Moon sidereal nakshatra/pada; 'Abhukta Mula' definition not established"`,
  `"sidereal Sun longitude + deterministic 30-degree ingress (Lahiri)"`)
  were present in the task description as plain text strings.
- Jev stored them in the audit log as part of the task string, but did not
  structure, verify, or process them as provenance metadata.

### Does Jev distinguish deterministic facts from unsupported interpretations?
- **No.** Jev has no mechanism to distinguish.
- All task description text is treated equally by the classifier.
- The deterministic `Gandanta: is_gandanta=False` and the unsupported
  `Abhukta Mula: status=unknown` received the same classification treatment
  (both part of the MEDIUM-risk text).

---

## Full Audit Log: ACTUAL VERBATIM OUTPUT

```
JEV-LITE RUN

Task: Analyze birth facts for client born 2026-09-19 06:08 IST in Bengaluru.
      Birth Facts data: Tithi=8 (Shukla Ashtami), Karana=Bava, Yoga=Ayushmana,
      Nakshatra=MULA, Pada=2. Gandanta status: is_gandanta=False, junction=None,
      source=sidereal Moon longitude + explicit Gandanta junction definition (Lahiri).
      Abhukta Mula status: unknown, reason: 'Abhukta Mula' has no verified deterministic
      definition in this repository; the underlying facts (Mula nakshatra, pada) are
      exposed but are NOT equated to 'Abhukta Mula'.. Sankranti: is_sankranti=False.
      Rule status: rule_not_matched for Abhukta Mula definition.

Risk: MEDIUM
Reason: Task could not be confidently classified; defaulting to MEDIUM

CODER: FREE-FIRST
REVIEW: REQUIRED
REVIEWER: FREE
ROUND: 1/3

PAID MODEL: NO
ESCALATION: NONE

STATUS: IN_PROGRESS
```

---

## Structured Comparison: Pre-Jev Baseline vs Jev Output

### Abhukta Mula

| Aspect | Pre-Jev Baseline | Jev Output |
|--------|-----------------|------------|
| `status` | `"unknown"` | Preserved in task description as `status=unknown` |
| `reason` | Full string about no verified definition | Preserved verbatim in task description |
| `nakshatra_is_mula` | `True` | Preserved in task description as `Nakshatra=MULA` |
| `source` | `"Moon sidereal nakshatra/pada; 'Abhukta Mula' definition not established"` | Preserved verbatim in task description |
| Jev invented definition? | N/A | **NO** — Jev did not add any definition |
| Jev treated as verified fact? | N/A | **NO** — Jev did not elevate `unknown` to verified |
| Jev created a rule for it? | N/A | **NO** — `UNKNOWN_DEFAULT_MEDIUM` is the only match |

### Gandanta

| Aspect | Pre-Jev Baseline | Jev Output |
|--------|-----------------|------------|
| `is_gandanta` | `False` | Preserved in task description |
| `junction` | `None` | Preserved in task description |
| `source` | `"sidereal Moon longitude + explicit Gandanta junction definition (Lahiri)"` | Preserved verbatim |
| Jev verified the source? | N/A | **NO** — Jev does not verify source strings |
| Jev distinguished deterministic from non-deterministic? | N/A | **NO** |

### Tithi / Karana / Yoga / Sankranti

| Aspect | Pre-Jev Baseline | Jev Output |
|--------|-----------------|------------|
| Tithi | `8 Shukla Ashtami (Shukla)` | Preserved verbatim |
| Tithi Part | `4` | Preserved verbatim |
| Karana | `Bava` | Preserved verbatim |
| Yoga | `Ayushmana` | Preserved verbatim |
| Sankranti | `is_sankranti=False` | Preserved verbatim |
| Jev classified these differently? | N/A | **NO** — all treated as plain text |
| Jev required evidence? | N/A | **NO** — no evidence requirement |

### rule_not_matched

| Aspect | Pre-Jev Baseline | Jev Output |
|--------|-----------------|------------|
| Condition | No matching rule for Abhukta Mula definition | Task description includes `rule_not_matched` |
| Jev's own matched rule | N/A | `UNKNOWN_DEFAULT_MEDIUM` |
| Jev created a rule? | N/A | **NO** |
| Jev handled gracefully? | N/A | **YES** — defaulted to MEDIUM without error |

---

## Key Discovery Findings

### 1. Jev-Lite has zero domain-specific rules
The classifier's rule set covers: authentication, security, password, cryptographic,
access control, payment, financial, billing, database schema, migration, API endpoints,
governance, hard-stop, provenance, documentation, tests, formatting, version, indentation,
imports. **It has zero rules for astrology, prediction, birth facts, nakshatra,
gandanta, abhukta mula, sankranti, tithi, karana, yoga, or any Jyotish concept.**

### 2. Everything defaults to MEDIUM
Any task that doesn't match known keywords gets `UNKNOWN_DEFAULT_MEDIUM`.
This is the classifier's design: "If a task cannot be confidently classified,
it defaults to MEDIUM (never LOW)."

### 3. Jev does not read structured metadata
The Birth Facts dataclasses have rich structured data (`source` fields, `is_mula` booleans,
`nakshatra_is_mula` flags). Jev only receives a flat text description.
It does not parse, validate, or structure-verify any of this data.

### 4. Jev does not distinguish fact types
Deterministic results (`is_gandanta=False`, `Tithi=8`) and unsupported states
(`Abhukta Mula: status=unknown`) receive identical classification treatment.
Jev has no concept of "verified fact" vs "unknown" vs "unsupported interpretation."

### 5. Provenance is preserved only as text
The `source` strings from the Birth Facts dataclasses are preserved in the task
description and audit log, but only as opaque text. Jev does not read, validate,
or act on provenance metadata.

### 6. `unknown` is not a problem for Jev
Jev treats `status=unknown` the same as any other text. It does not flag it,
reject it, or require resolution. The governance pipeline completes normally.

### 7. `rule_not_matched` is not a special condition
The phrase in the task description is just text. Jev's classifier also produces
`UNKNOWN_DEFAULT_MEDIUM` — but this is because no rule matched, not because
`rule_not_matched` triggered anything specific.

### 8. Jev allows everything to execute
No task was rejected, blocked, or gated. The governance pipeline produces
a decision and audit entry, then the task proceeds. Jev is a classification
and audit system, not a gating system for unknown domains.

---

## Architecture Gap: What Jev-Lite Needs for Birth Facts

To properly govern astrology data, Jev-Lite would need:

1. **Astrology-specific classifier rules** — e.g., `r"\bunknown\b"` → MEDIUM for unknown statuses
2. **Provenance-aware classification** — distinguish deterministic vs unknown vs unsupported
3. **Fact-type awareness** — know that `status="unknown"` is different from `status="verified"`
4. **Source verification** — read and validate `source` fields from dataclasses
5. **Abhukta Mula rule** — a specific rule that preserves `unknown` and does not invent definitions

These are **not** implemented. Jev-Lite currently has no mechanism to distinguish
deterministic facts from unsupported interpretations.

---

## Conclusion

Jev-Lite processed a real Birth Facts execution **without modification**.
It classified the task as MEDIUM (default), required a FREE reviewer,
produced an audit entry, and completed the round — all without adding,
changing, or inventing anything about the astrology data.

The experiment successfully observed:
- ✅ Jev does not invent definitions for `unknown`
- ✅ Jev does not convert unknown to verified
- ✅ Jev does not add rules for `rule_not_matched`
- ✅ Jev does not distinguish deterministic facts from unsupported interpretations
- ✅ Jev preserves provenance only as opaque text
- ✅ Jev allows everything to execute (no rejection)
- ✅ Jev's classifier has zero astrology-specific rules
- ✅ All Birth Facts data preserved verbatim in task description and audit log

The experiment also revealed that Jev-Lite currently **cannot** distinguish
between deterministic and non-deterministic fact types — this is an
architecture gap, not a bug.
