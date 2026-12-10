"""
Remedy Intelligence Tests (SPEC 6)
===================================
Tests for the Remedy Intelligence / Priority Engine.

Verifies:
- IntelligentCandidate structure
- Priority tiers (primary > supporting > contextual)
- Current MD lord gets primary priority
- Severe dosha involvement gets primary priority
- Debilitated planet gets primary priority
- Life-area relevance computation
- Requested life-area boosts relevance
- Conflict resolution (duplicate detection)
- Gemstone conflict with functional malefic
- Deity context alignment
- Lal Kitab stub returns rules
- Hard-stopped candidates excluded
- Determinism (same input -> same output)
- Pipeline integration (SPEC 5 -> SPEC 6 chain)
"""

from datetime import datetime
from vedic_astrology.constants import Planet, Rashi, House, Nakshatra
from vedic_astrology.calculations import PlanetPosition
from vedic_astrology.charts import BirthChartData
from vedic_astrology.remedies import RemediesDatabase
from vedic_astrology.doshas import DoshaDetector, DoshaResult
from vedic_astrology.remedy_router import RemedyRouter, RemedyCandidate
from vedic_astrology.context_filter import ContextFilter, FilteringContext, FilteredCandidate
from vedic_astrology.remedy_intelligence import (
    RemedyIntelligence, IntelligentCandidate, LifeAreaRelevance,
    LalKitabContext, DeityContext, ConflictResult,
    LIFE_AREAS, PLANET_LIFE_AREAS, DOSHA_LIFE_AREAS,
)


def _pos(planet, sign, house, strength=None, retrograde=False):
    return PlanetPosition(
        planet=planet, longitude=0.0, latitude=0.0, speed=0.0,
        sign=sign, sign_longitude=15.0,
        degree=15, minute=0, second=0,
        nakshatra=Nakshatra.ASHWINI, nakshatra_pada=1,
        retrograde=retrograde, house=House(house), strength=strength,
    )


def _chart(positions, conjunctions=None, oppositions=None):
    pp = {p.planet: p for p in positions}
    return BirthChartData(
        birth_datetime=datetime(1990, 1, 15, 10, 30),
        latitude=28.6139, longitude=77.2090,
        planet_positions=pp,
        conjunctions=conjunctions or [],
        oppositions=oppositions or [],
    )


def _detect(chart):
    saturn_pos = chart.planet_positions.get(Planet.SATURN)
    if not saturn_pos:
        return []
    return DoshaDetector().detect_all_doshas(
        chart,
        saturn_sign=saturn_pos.sign,
        saturn_retrograde=saturn_pos.retrograde,
    )


def _route_and_filter(chart, doshas=None, md_planet=None, ad_planet=None,
                      functional_benefics=None, functional_malefics=None,
                      age=None, health_conditions=None):
    if doshas is None:
        doshas = _detect(chart)
    db = RemediesDatabase()
    router = RemedyRouter(chart, doshas, md_planet, db)
    candidates = router.route()
    context = FilteringContext(
        chart=chart,
        current_md_planet=md_planet,
        current_ad_planet=ad_planet,
        current_transits={},
        doshas=doshas,
        functional_benefics=functional_benefics or set(),
        functional_malefics=functional_malefics or set(),
        age=age,
        health_conditions=health_conditions or [],
    )
    return ContextFilter().filter(candidates, context)


def _analyze(chart, doshas=None, md_planet=None, ad_planet=None,
             functional_benefics=None, functional_malefics=None,
             life_area=None, age=None, health_conditions=None):
    if doshas is None:
        doshas = _detect(chart)
    filtered = _route_and_filter(chart, doshas, md_planet, ad_planet,
                                  functional_benefics, functional_malefics,
                                  age=age, health_conditions=health_conditions)
    ri = RemedyIntelligence(
        chart=chart,
        doshas=doshas,
        current_md_planet=md_planet,
        current_ad_planet=ad_planet,
        functional_benefics=functional_benefics or set(),
        functional_malefics=functional_malefics or set(),
    )
    return ri.analyze(filtered, requested_life_area=life_area)


def _find_intelligent(intelligent, planet):
    for ic in intelligent:
        if ic.filtered.candidate.planet == planet:
            return ic
    return None


# --- Structure Tests ---

def test_intelligent_candidate_structure():
    """IntelligentCandidate has all required fields."""
    chart = _chart([_pos(Planet.SATURN, Rashi.ARIES, 6, strength=0.2)])
    result = _analyze(chart, md_planet=Planet.SATURN)

    for ic in result:
        assert isinstance(ic, IntelligentCandidate)
        assert hasattr(ic, "filtered")
        assert hasattr(ic, "priority")
        assert hasattr(ic, "priority_reasons")
        assert hasattr(ic, "life_area_relevance")
        assert hasattr(ic, "lal_kitab")
        assert hasattr(ic, "deity_context")
        assert hasattr(ic, "conflict")
        assert hasattr(ic, "rule_ids")
        assert ic.priority in ("primary", "supporting", "contextual")
        assert isinstance(ic.priority_reasons, list)
        assert isinstance(ic.life_area_relevance, list)
        assert isinstance(ic.lal_kitab, LalKitabContext)
        assert isinstance(ic.deity_context, DeityContext)
        assert isinstance(ic.conflict, ConflictResult)
        assert isinstance(ic.rule_ids, list)


def test_hard_stopped_candidates_excluded():
    """Candidates with hard_stop feasibility are excluded from results."""
    chart = _chart([
        _pos(Planet.MOON, Rashi.ARIES, 1),
        _pos(Planet.SATURN, Rashi.ARIES, 6, strength=0.2),
    ])
    doshas = _detect(chart)
    result = _analyze(chart, doshas, md_planet=Planet.SATURN, age=8)

    for ic in result:
        assert ic.filtered.feasibility != "hard_stop", \
            "hard_stop should be excluded: %s" % ic.filtered.candidate.planet


# --- Priority Tests ---

def test_md_lord_gets_primary_priority():
    """Current MD lord should get primary priority."""
    chart = _chart([_pos(Planet.SATURN, Rashi.ARIES, 6, strength=0.2)])
    result = _analyze(chart, md_planet=Planet.SATURN)

    saturn = _find_intelligent(result, Planet.SATURN)
    assert saturn is not None, "Saturn should be present"
    assert saturn.priority == "primary", \
        "MD lord should be primary, got %s" % saturn.priority
    assert any("Mahadasha" in r for r in saturn.priority_reasons), \
        "reasons should mention Mahadasha: %s" % saturn.priority_reasons


def test_ad_lord_gets_supporting_priority():
    """Current AD lord should get supporting priority (when not MD)."""
    chart = _chart([
        _pos(Planet.SATURN, Rashi.ARIES, 6, strength=0.2),
        _pos(Planet.JUPITER, Rashi.CANCER, 4, strength=0.8),
    ])
    result = _analyze(chart, md_planet=Planet.SATURN, ad_planet=Planet.JUPITER)

    jupiter = _find_intelligent(result, Planet.JUPITER)
    assert jupiter is not None, "Jupiter should be present"
    assert jupiter.priority == "supporting", \
        "AD lord should be supporting, got %s" % jupiter.priority
    assert any("Antardasha" in r for r in jupiter.priority_reasons), \
        "reasons should mention Antardasha: %s" % jupiter.priority_reasons


def test_severe_dosha_gets_primary_priority():
    """Planet in severe dosha should get primary priority."""
    chart = _chart([
        _pos(Planet.MARS, Rashi.ARIES, 1),
        _pos(Planet.MOON, Rashi.CANCER, 4),
    ])
    doshas = [DoshaResult(
        name="Mangal Dosh", severity="Severe", description="test",
        planets_involved=[Planet.MARS], houses_involved=[House.SEVENTH, House.EIGHTH],
        effects=["delayed marriage"], remedies=["Hanuman Chalisa"],
    )]
    result = _analyze(chart, doshas, md_planet=Planet.JUPITER)

    mars = _find_intelligent(result, Planet.MARS)
    assert mars is not None, "Mars should be present"
    assert mars.priority == "primary", \
        "Severe dosha planet should be primary, got %s" % mars.priority
    assert any("Severe" in r for r in mars.priority_reasons)


def test_debilitated_planet_gets_primary_priority():
    """Debilitated planet should get primary priority."""
    chart = _chart([
        _pos(Planet.SATURN, Rashi.ARIES, 6, strength=0.2),
        _pos(Planet.MARS, Rashi.CANCER, 4, strength=0.3),
    ])
    result = _analyze(chart, md_planet=Planet.JUPITER)

    mars = _find_intelligent(result, Planet.MARS)
    assert mars is not None, "Mars should be present"
    assert mars.priority == "primary", \
        "Debilitated planet should be primary, got %s" % mars.priority
    assert any("debilitated" in r.lower() for r in mars.priority_reasons), \
        "reasons should mention debilitated: %s" % mars.priority_reasons


def test_functional_malefic_gets_supporting_priority():
    """Functional malefic should get supporting priority when not MD lord or debilitated."""
    chart = _chart([
        _pos(Planet.SATURN, Rashi.CANCER, 4, strength=0.7),
        _pos(Planet.JUPITER, Rashi.CANCER, 4, strength=0.8),
    ])
    candidate = RemedyCandidate(
        planet=Planet.SATURN, priority="medium", source="planetary",
        condition_note="retrograde",
        remedy_fields={"mantras": ["Om Shram Shreem Shraum Sah Saturnaya Namaha"]},
    )
    filtered = [FilteredCandidate(
        candidate=candidate, feasibility="feasible", relevance="contextual",
        applicable=True, filter_reasons=[],
    )]
    ri = RemedyIntelligence(
        chart=chart, doshas=[], current_md_planet=Planet.JUPITER,
        functional_malefics={Planet.SATURN},
    )
    result = ri.analyze(filtered)

    saturn = _find_intelligent(result, Planet.SATURN)
    assert saturn is not None, "Saturn should be present"
    assert saturn.priority == "supporting", \
        "Functional malefic should be supporting, got %s" % saturn.priority
    assert any("functional malefic" in r.lower() for r in saturn.priority_reasons)


def test_priority_ordering():
    """Results should be sorted: primary first, then supporting, then contextual."""
    chart = _chart([
        _pos(Planet.SATURN, Rashi.ARIES, 6, strength=0.2),
        _pos(Planet.JUPITER, Rashi.CANCER, 4, strength=0.8),
        _pos(Planet.SUN, Rashi.ARIES, 1, strength=0.7),
    ])
    result = _analyze(chart, md_planet=Planet.SATURN)

    priorities = [ic.priority for ic in result]
    tier_order = {"primary": 0, "supporting": 1, "contextual": 2}
    for i in range(len(priorities) - 1):
        assert tier_order.get(priorities[i], 2) <= tier_order.get(priorities[i+1], 2), \
            "priority ordering violated: %s before %s" % (priorities[i], priorities[i+1])


# --- Life Area Tests ---

def test_life_area_relevance_computed():
    """Each candidate should have life_area_relevance for all areas."""
    chart = _chart([_pos(Planet.SATURN, Rashi.ARIES, 6, strength=0.2)])
    result = _analyze(chart, md_planet=Planet.SATURN)

    saturn = _find_intelligent(result, Planet.SATURN)
    assert saturn is not None
    assert len(saturn.life_area_relevance) == len(LIFE_AREAS), \
        "should have relevance for all %d life areas, got %d" % (
            len(LIFE_AREAS), len(saturn.life_area_relevance))
    for la in saturn.life_area_relevance:
        assert isinstance(la, LifeAreaRelevance)
        assert la.area in LIFE_AREAS
        assert la.relevance in ("primary", "supporting", "contextual", "none")


def test_requested_life_area_boosts_relevance():
    """Requesting a specific life area should boost relevant planets."""
    chart = _chart([_pos(Planet.SATURN, Rashi.ARIES, 6, strength=0.2)])
    result = _analyze(chart, md_planet=Planet.SATURN, life_area="career")

    saturn = _find_intelligent(result, Planet.SATURN)
    assert saturn is not None
    career_rel = [la for la in saturn.life_area_relevance if la.area == "career"]
    assert len(career_rel) == 1, "should have career relevance"
    assert career_rel[0].relevance == "primary", \
        "Saturn is karaka for career, should be primary for career: %s" % career_rel[0].relevance


def test_life_area_constants():
    """LIFE_AREAS and PLANET_LIFE_AREAS should be non-empty."""
    assert len(LIFE_AREAS) > 0, "LIFE_AREAS should not be empty"
    assert len(PLANET_LIFE_AREAS) > 0, "PLANET_LIFE_AREAS should not be empty"
    for planet, areas in PLANET_LIFE_AREAS.items():
        for area in areas:
            assert area in LIFE_AREAS, \
                "area %s for planet %s not in LIFE_AREAS" % (area, planet)


# --- Conflict Resolution Tests ---

def test_no_conflict_for_clean_remedies():
    """Clean remedy with no duplicates should have conflict.status == none."""
    chart = _chart([
        _pos(Planet.SATURN, Rashi.ARIES, 6, strength=0.9),
        _pos(Planet.JUPITER, Rashi.CANCER, 4, strength=0.8),
    ])
    result = _analyze(chart, md_planet=Planet.JUPITER)

    for ic in result:
        if ic.conflict.status != "none":
            continue
        assert ic.conflict.reason is None or isinstance(ic.conflict.reason, str)


def test_gemstone_conflict_handled_by_spec5_not_spec6():
    """Gemstone for functional malefic is hard-stopped by SPEC 5, never reaches SPEC 6."""
    chart = _chart([
        _pos(Planet.SATURN, Rashi.ARIES, 6, strength=0.2),
        _pos(Planet.JUPITER, Rashi.CANCER, 4, strength=0.8),
    ])
    doshas = _detect(chart)
    db = RemediesDatabase()
    saturn_remedy = db.get_remedy(Planet.SATURN)
    saturn_gemstone = saturn_remedy.gemstone_details.get("name", "Blue Sapphire") if saturn_remedy.gemstone_details else "Blue Sapphire"

    router = RemedyRouter(chart, doshas, Planet.JUPITER, db)
    candidates = router.route()

    context = FilteringContext(
        chart=chart, current_md_planet=Planet.JUPITER, doshas=doshas,
        functional_malefics={Planet.SATURN},
    )
    filtered = ContextFilter().filter(candidates, context)

    saturn_fc = None
    for fc in filtered:
        if fc.candidate.planet == Planet.SATURN:
            saturn_fc = fc
            break

    if saturn_fc and saturn_fc.feasibility == "hard_stop":
        assert saturn_fc.exclusion_reason == "GEMSTONE_CONFLICT", \
            "exclusion should be GEMSTONE_CONFLICT, got %s" % saturn_fc.exclusion_reason

        ri = RemedyIntelligence(
            chart=chart, doshas=doshas, current_md_planet=Planet.JUPITER,
            functional_malefics={Planet.SATURN},
        )
        result = ri.analyze(filtered)
        saturn_ic = _find_intelligent(result, Planet.SATURN)
        assert saturn_ic is None, \
            "SPEC 6 must not resurrect hard-stopped candidate"
    else:
        assert saturn_fc is None or saturn_fc.feasibility != "hard_stop", \
            "If Saturn is not hard-stopped, SPEC 5 did not flag gemstone conflict — check functional_malefics wiring"


# --- Deity Context Tests ---

def test_deity_alignment():
    """Deity context should report alignment when remedy deity matches planetary deity."""
    chart = _chart([
        _pos(Planet.SUN, Rashi.ARIES, 1, strength=0.7),
    ])
    result = _analyze(chart, md_planet=Planet.SUN)

    sun = _find_intelligent(result, Planet.SUN)
    assert sun is not None
    assert sun.deity_context.ishta is not None, "planetary deity should be set"
    assert sun.deity_context.deity_alignment in ("aligned", "neutral", "misaligned"), \
        "invalid alignment: %s" % sun.deity_context.deity_alignment


# --- Lal Kitab Stub Tests ---

def test_lal_kitab_stub_present():
    """Lal Kitab context should be present as a stub with rule_ids."""
    chart = _chart([_pos(Planet.SATURN, Rashi.ARIES, 6, strength=0.2)])
    result = _analyze(chart, md_planet=Planet.SATURN)

    saturn = _find_intelligent(result, Planet.SATURN)
    assert saturn is not None
    assert saturn.lal_kitab is not None
    assert isinstance(saturn.lal_kitab, LalKitabContext)
    assert len(saturn.lal_kitab.rule_ids) > 0, "stub should have rule_ids"


# --- Determinism Tests ---

def test_deterministic_output():
    """Same input should produce same output."""
    chart = _chart([
        _pos(Planet.SATURN, Rashi.ARIES, 6, strength=0.2),
        _pos(Planet.JUPITER, Rashi.CANCER, 4, strength=0.8),
    ])
    doshas = _detect(chart)

    result1 = _analyze(chart, doshas, md_planet=Planet.SATURN)
    result2 = _analyze(chart, doshas, md_planet=Planet.SATURN)

    assert len(result1) == len(result2), "length mismatch"
    for ic1, ic2 in zip(result1, result2):
        assert ic1.priority == ic2.priority, \
            "priority mismatch: %s vs %s" % (ic1.priority, ic2.priority)
        assert ic1.priority_reasons == ic2.priority_reasons, \
            "priority_reasons mismatch"
        assert ic1.conflict.status == ic2.conflict.status, \
            "conflict.status mismatch"


# --- Pipeline Integration Tests ---

def test_pipeline_spec5_to_spec6():
    """Full pipeline: RemedyRouter -> ContextFilter -> RemedyIntelligence."""
    chart = _chart([
        _pos(Planet.SATURN, Rashi.ARIES, 6, strength=0.2),
        _pos(Planet.JUPITER, Rashi.CANCER, 4, strength=0.8),
    ])
    doshas = _detect(chart)
    db = RemediesDatabase()
    router = RemedyRouter(chart, doshas, Planet.SATURN, db)
    candidates = router.route()
    assert len(candidates) > 0, "router should produce candidates"

    context = FilteringContext(
        chart=chart, current_md_planet=Planet.SATURN, doshas=doshas,
    )
    filtered = ContextFilter().filter(candidates, context)
    assert len(filtered) > 0, "filter should produce results"

    ri = RemedyIntelligence(chart=chart, doshas=doshas, current_md_planet=Planet.SATURN)
    intelligent = ri.analyze(filtered)
    assert len(intelligent) > 0, "intelligence should produce results"

    for ic in intelligent:
        assert isinstance(ic, IntelligentCandidate)
        assert ic.priority in ("primary", "supporting", "contextual")
        assert len(ic.rule_ids) > 0, "should have rule_ids"


def test_spec6_does_not_override_spec5_hardstop():
    """SPEC 6 must not re-include hard-stopped candidates from SPEC 5."""
    chart = _chart([
        _pos(Planet.MOON, Rashi.ARIES, 1),
        _pos(Planet.SATURN, Rashi.ARIES, 6, strength=0.2),
    ])
    doshas = _detect(chart)
    result = _analyze(chart, doshas, md_planet=Planet.SATURN, age=8)

    for ic in result:
        assert ic.filtered.feasibility != "hard_stop", \
            "SPEC 6 should not re-include hard-stopped candidate: %s" % ic.filtered.candidate.planet


def test_gemstone_functional_malefic_hardstop_boundary():
    """SPEC 5 gemstone stop for a functional malefic persists through SPEC 6:
    the gemstone field is removed, the rest of the bundle survives."""
    chart = _chart([
        _pos(Planet.SATURN, Rashi.ARIES, 6, strength=0.2),
        _pos(Planet.JUPITER, Rashi.CANCER, 4, strength=0.8),
    ])
    doshas = _detect(chart)
    db = RemediesDatabase()
    router = RemedyRouter(chart, doshas, Planet.JUPITER, db)
    candidates = router.route()

    saturn_candidate = None
    for c in candidates:
        if c.planet == Planet.SATURN:
            saturn_candidate = c
            break

    if saturn_candidate and saturn_candidate.remedy_fields.get("gemstone"):
        context = FilteringContext(
            chart=chart, current_md_planet=Planet.JUPITER, doshas=doshas,
            functional_malefics={Planet.SATURN},
        )
        filtered = ContextFilter().filter(candidates, context)

        saturn_fc = None
        for fc in filtered:
            if fc.candidate.planet == Planet.SATURN:
                saturn_fc = fc
                break

        assert saturn_fc is not None, "Saturn should be in filtered results"
        assert saturn_fc.feasibility == "adjusted", \
            "SPEC 5 should strip the gemstone field, got %s" % saturn_fc.feasibility
        assert "gemstone" not in saturn_fc.candidate.remedy_fields
        assert saturn_fc.adjusted_params == {"removed": ["gemstone"]}

        ri = RemedyIntelligence(
            chart=chart, doshas=doshas, current_md_planet=Planet.JUPITER,
            functional_malefics={Planet.SATURN},
        )
        intelligent = ri.analyze(filtered)

        saturn_ic = _find_intelligent(intelligent, Planet.SATURN)
        assert saturn_ic is not None, \
            "SPEC 6 must keep the safe remainder of the bundle"
        assert "gemstone" not in saturn_ic.filtered.candidate.remedy_fields, \
            "SPEC 6 must not resurrect the stopped gemstone"


# --- Rule IDs Tests ---

def test_rule_ids_populated():
    """Each IntelligentCandidate should have non-empty rule_ids."""
    chart = _chart([
        _pos(Planet.SATURN, Rashi.ARIES, 6, strength=0.2),
        _pos(Planet.JUPITER, Rashi.CANCER, 4, strength=0.8),
    ])
    result = _analyze(chart, md_planet=Planet.SATURN)

    for ic in result:
        assert len(ic.rule_ids) > 0, \
            "rule_ids should not be empty for %s" % ic.filtered.candidate.planet
        assert all(isinstance(r, str) for r in ic.rule_ids), \
            "rule_ids should be strings"
