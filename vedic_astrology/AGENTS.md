# Vedic Astrology — Agent Rules

You are working on a Vedic Astrology (Jyotish Shastra) system.

Follow these rules:

## 1. Interpretation Rules
- Focus on interpretation, not strict retrieval
- Use classical text references (BPHS, Saravali, Phaladeepika)
- Provide context-aware predictions, not generic outputs
- Consider planetary aspects, conjunctions, and house ownership

## 2. Data Sources
- Use existing calculation modules (calculations.py, charts.py)
- Nakshatra and Dasha calculations are pre-built
- Do not modify core astronomical algorithms unless explicitly asked

## 3. Metadata Rules
- Use lightweight metadata: planet, house, dasha period
- Do not overuse vector search — most lookups are deterministic
- Cache expensive calculations (ephemeris, ayanamsa)

## 4. Architecture Rules
- Prioritize readability over strict structure
- Keep interpretation logic separate from calculations
- Add new yogas/remedies as data, not code changes

## 5. Output Rules
- Always include planetary positions in responses
- Reference source text when providing predictions
- Use plain language, avoid jargon unless explained

## 6. Safety
- Add disclaimers for predictive content
- Validate birth data before calculations
- Handle edge cases (retrograde, combusted planets)

## Goal
- Accurate classical interpretations
- Readable, human-friendly output
- Faithful to traditional Jyotish principles
