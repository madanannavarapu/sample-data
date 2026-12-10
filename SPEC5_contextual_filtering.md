# SPEC 5: Contextual Filtering

## Purpose

Given all valid remedies from SPEC 4, filter and re-rank them based on the person's current astrological context. Answers: **"Which of these remedies are relevant right now?"**

## Principle

Deterministic astrology logic only. No LLM/agent decides applicability. The model explains; it doesn't invent.

```
SPEC 4 candidate generation
        ↓
SPEC 5 contextual filtering  ← we are here
        ↓
Deterministic prioritized remedy set
        ↓
LLM later → explanation only
```

## Architecture

```python
class ContextFilter:
    """Filters and re-ranks remedy candidates based on current context."""
    
    def filter(self, candidates, context) -> List[RemedyCandidate]:
        """Main entry point. Returns filtered, re-ranked candidates."""
```

### Context Object

```python
@dataclass
class FilteringContext:
    """Current astrological context for filtering."""
    chart: BirthChartData
    current_md_planet: Optional[Planet]
    current_ad_planet: Optional[Planet]
    current_transits: Dict[Planet, Rashi]  # planet -> current sign
    doshas: List[DoshaResult]
    functional_benefics: Set[Planet]  # planets that are functional benefics for this lagna
    functional_malefics: Set[Planet]  # planets that are functional malefics for this lagna
```

### Output

Each candidate gets:

```python
@dataclass
class FilteredCandidate:
    """A filtered remedy candidate with relevance metadata."""
    candidate: RemedyCandidate
    relevance: str        # "primary" | "supporting" | "contextual" | "skip"
    applicable: bool      # whether this remedy applies to current context
    filter_reasons: List[str]  # why this relevance was assigned
```

## Filters (10 total)

### 1. Current Mahadasha / Antardasha
- If a planet is current MD/AD lord → "primary"
- If a planet rules a house occupied by MD/AD lord → "supporting"
- Otherwise → baseline

### 2. Current Major Transit
- If a planet is transiting a sensitive house (1, 4, 7, 8, 10, 12) → boost
- If Saturn transiting 1st/7th (Sade Sati) → "primary" for Saturn
- If Jupiter transiting 1st/5th/9th → "primary" for Jupiter

### 3. Dosha Severity
- Severe dosha → "primary" for involved planets
- Moderate dosha → "supporting"
- Mild dosha → "contextual"

### 4. Planetary Dignity
- Debilitated → "primary" (needs remediation)
- Exalted → "contextual" (already strong, less urgent)
- Own sign / Moolatrikona → "supporting"

### 5. Functional Benefic/Malefic Status
- Functional benefic in good dignity → "supporting"
- Functional malefic in any dignity → boost relevance
- Functional benefic debilitated → "primary"

### 6. House Significance
- Planets in Kendra (1, 4, 7, 10) → boost
- Planets in Trikona (1, 5, 9) → boost
- Planets in Dusthana (6, 8, 12) → "primary" if afflicted

### 7. Natal vs Temporary Conditions
- Natal conditions (permanent in chart) → higher weight
- Transit conditions (temporary) → lower weight, mark as "contextual"

### 8. Duplicate/Overlapping Remedies
- Same remedy for multiple planets → keep highest relevance only
- Same mantra for different purposes → merge

### 9. Remedy Applicability
- Gemstones: skip if planet is functional malefic
- Mantras: always applicable
- Charities: always applicable
- Rituals: skip if not relevant to current dasha

### 10. Primary vs Supporting Remedies
- Primary: 3-5 planets maximum
- Supporting: 5-10 planets
- Contextual: remainder (FYI only)

## Priority Levels (redefined)

| Level | Meaning | Count |
|---|---|---|
| primary | Act on these now | 3-5 planets |
| supporting | Worth attention | 5-10 planets |
| contextual | FYI, good to know | remainder |
| skip | Not applicable right now | filtered out |

## API Changes

The `/api/remedies` endpoint response adds:

```json
{
  "status": "success",
  "remedies": {
    "Saturn": {
      ...existing fields...,
      "relevance": "primary",
      "applicable": true,
      "filter_reasons": ["Saturn is current MD lord", "Saturn is debilitated"]
    }
  },
  "filtering": {
    "total_candidates": 9,
    "primary_count": 3,
    "supporting_count": 4,
    "contextual_count": 2,
    "skipped_count": 0
  },
  "yama_niyama": {...}
}
```

## Determinism

Same chart + same context → same filtered output. No randomness, no LLM calls.

## Files

- `vedic_astrology/context_filter.py` — NEW
- `vedic_astrology/web/app.py` — Wire filter into endpoints
- `test_context_filter.py` — NEW
