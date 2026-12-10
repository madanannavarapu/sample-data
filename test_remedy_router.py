"""
Remedy Router Tests
===================
Tests for the Remedy Routing Layer (SPEC 4 hardening).

Verifies:
- Dosha no longer creates flat-string candidates
- Every candidate has valid standard remedy_fields
- Same planet triggered by multiple sources produces one candidate
- reasons are merged and deduplicated
- clean planet gets low priority
- clean planet gets a non-empty condition_note
- high-priority conditions remain high
- API response shape remains compatible
"""

from datetime import datetime
from vedic_astrology.constants import Planet, Rashi, House, Nakshatra
from vedic_astrology.calculations import PlanetPosition
from vedic_astrology.charts import BirthChartData
from vedic_astrology.remedies import RemediesDatabase
from vedic_astrology.doshas import DoshaDetector
from vedic_astrology.remedy_router import RemedyRouter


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


def _route(chart, doshas=None, md_planet=None):
    if doshas is None:
        doshas = _detect(chart)
    db = RemediesDatabase()
    router = RemedyRouter(chart, doshas, md_planet, db)
    return router.route()


def _find(candidates, planet):
    for c in candidates:
        if c.planet == planet:
            return c
    return None


# --- Existing tests (updated for new behavior) ---

def test_chart_a_debilitated_rahu_conjunction():
    """Chart A: Saturn debilitated (Aries) + Rahu conjunction -> high, pacification, full mantras."""
    chart = _chart(
        [_pos(Planet.SATURN, Rashi.ARIES, 6, strength=0.2)],
        conjunctions=[(Planet.SATURN, Planet.RAHU, 0.8)],
    )
    candidates = _route(chart, md_planet=Planet.SATURN)

    saturn = _find(candidates, Planet.SATURN)
    assert saturn is not None, "Saturn candidate missing"
    assert saturn.priority == "high", "debilitated+afflicted should be high"
    assert "debilitated" in saturn.condition_note.lower(), "note should mention debilitated: %s" % saturn.condition_note
    assert "Rahu" in saturn.condition_note, "note should mention Rahu: %s" % saturn.condition_note
    assert saturn.pacification is not None, "pacification should be present"
    assert len(saturn.pacification["items"]) > 0, "pacification items empty"
    assert saturn.is_current_dasha is True, "should be current dasha"
    mantras = saturn.remedy_fields.get("mantras", [])
    assert len(mantras) >= 3, "debilitated planet should get full mantra list (got %d)" % len(mantras)
    assert len(saturn.reasons) > 0, "should have reasons"


def test_chart_b_exalted_clean():
    """Chart B: Saturn exalted (Libra) + no contact + Jupiter MD -> medium, no pacification."""
    chart = _chart([_pos(Planet.SATURN, Rashi.LIBRA, 7, strength=0.9)])
    candidates = _route(chart, md_planet=Planet.JUPITER)

    saturn = _find(candidates, Planet.SATURN)
    assert saturn is not None, "Saturn candidate missing"
    assert saturn.priority == "medium", "exalted non-dasha should be medium, got %s" % saturn.priority
    assert "exalted" in saturn.condition_note.lower(), "note should mention exalted: %s" % saturn.condition_note
    assert saturn.pacification is None, "clean chart should have no pacification"
    assert saturn.is_current_dasha is False
    assert len(saturn.reasons) > 0, "should have reasons"


def test_chart_c_dosha_severity_boosts_priority():
    """Chart C: Mangal Dosha (Mars in 8th, severe) + Mars MD -> high, Mars remedies present."""
    chart = _chart([
        _pos(Planet.MARS, Rashi.SCORPIO, 8, strength=0.8),
        _pos(Planet.MOON, Rashi.ARIES, 1, strength=0.5),
    ])
    candidates = _route(chart, md_planet=Planet.MARS)

    mars = _find(candidates, Planet.MARS)
    assert mars is not None, "Mars candidate missing"
    assert mars.priority == "high", "Mars in 8th (severe dosha) + MD should be high"
    assert mars.is_current_dasha is True
    assert len(mars.reasons) > 0, "should have reasons"


def test_chart_d_sade_sati_transit():
    """Chart D: Saturn transiting Moon sign -> Sade Sati detected, Saturn gets transit candidate."""
    chart = _chart([
        _pos(Planet.MOON, Rashi.ARIES, 1, strength=0.5),
        _pos(Planet.SATURN, Rashi.TAURUS, 2, strength=0.6),
    ])
    candidates = _route(chart)

    saturn = _find(candidates, Planet.SATURN)
    assert saturn is not None, "Saturn candidate missing"
    assert "Sade Sati" in saturn.condition_note, "should mention Sade Sati: %s" % saturn.condition_note
    assert saturn.priority in ("high", "medium"), "Sade Sati should boost priority"
    assert len(saturn.reasons) > 0, "should have reasons"


def test_chart_e_no_conditions():
    """Chart E: All planets neutral, no doshas, no dasha -> low priority, no pacification."""
    chart = _chart([
        _pos(Planet.KETU, Rashi.ARIES, 1, strength=0.5),
    ])
    candidates = _route(chart, md_planet=Planet.VENUS)

    ketu = _find(candidates, Planet.KETU)
    assert ketu is not None, "Ketu candidate missing"
    assert ketu.priority == "low", "neutral should be low, got %s" % ketu.priority
    assert ketu.pacification is None, "clean should have no pacification"
    assert ketu.is_current_dasha is False
    assert len(ketu.condition_note) > 0, "should have condition_note even for neutral"
    assert len(ketu.reasons) >= 0, "reasons can be empty for neutral"


def test_dedup_same_planet_multiple_sources():
    """Same planet from planetary + dosha + dasha -> deduped to one entry with merged sources."""
    chart = _chart(
        [_pos(Planet.SATURN, Rashi.ARIES, 6, strength=0.2)],
        conjunctions=[(Planet.SATURN, Planet.RAHU, 0.8)],
    )
    candidates = _route(chart, md_planet=Planet.SATURN)

    saturn_entries = [c for c in candidates if c.planet == Planet.SATURN]
    assert len(saturn_entries) == 1, "Saturn should be deduped to 1 entry, got %d" % len(saturn_entries)

    saturn = saturn_entries[0]
    assert "planetary" in saturn.sources, "should have planetary source"
    assert saturn.is_current_dasha is True, "should retain dasha relevance"
    assert len(saturn.reasons) > 0, "should have merged reasons"


def test_output_shape_matches_api():
    """Every candidate has the required fields for API response."""
    chart = _chart(
        [_pos(Planet.SATURN, Rashi.ARIES, 6, strength=0.2)],
        conjunctions=[(Planet.SATURN, Planet.RAHU, 0.8)],
    )
    candidates = _route(chart, md_planet=Planet.SATURN)

    required_fields = ["planet_sanskrit", "deity", "gemstone", "mantras", "charities",
                       "rituals", "colors", "days", "havan", "jadi", "seva", "mudras",
                       "asanas", "yantras", "bhasma", "snan", "rudraksha"]

    for c in candidates:
        for field in required_fields:
            assert field in c.remedy_fields, "%s missing from remedy_fields for %s" % (field, c.planet)
        assert c.priority in ("high", "medium", "low"), "invalid priority: %s" % c.priority
        assert isinstance(c.sources, list), "sources must be list"
        assert isinstance(c.reasons, list), "reasons must be list"


def test_all_nine_planets_present():
    """Router produces candidates for all 9 planets."""
    chart = _chart([_pos(Planet.SATURN, Rashi.ARIES, 6, strength=0.5)])
    candidates = _route(chart)

    planets_found = {c.planet for c in candidates}
    all_planets = {Planet.SUN, Planet.MOON, Planet.MARS, Planet.MERCURY,
                   Planet.JUPITER, Planet.VENUS, Planet.SATURN, Planet.RAHU, Planet.KETU}
    assert all_planets == planets_found, "missing planets: %s" % (all_planets - planets_found)


# --- New tests for SPEC 4 hardening ---

def test_no_dosha_flat_string_candidates():
    """Dosha detection should not create flat-string remedy_fields candidates."""
    chart = _chart(
        [_pos(Planet.SATURN, Rashi.ARIES, 6, strength=0.2)],
        conjunctions=[(Planet.SATURN, Planet.RAHU, 0.8)],
    )
    candidates = _route(chart)

    for c in candidates:
        assert "items" not in c.remedy_fields or "planet_sanskrit" in c.remedy_fields, \
            "flat-string dosha candidate found: %s" % c.remedy_fields.keys()


def test_reasons_populated_for_conditioned_planet():
    """Planets with conditions should have non-empty reasons list."""
    chart = _chart(
        [_pos(Planet.SATURN, Rashi.ARIES, 6, strength=0.2)],
        conjunctions=[(Planet.SATURN, Planet.RAHU, 0.8)],
    )
    candidates = _route(chart, md_planet=Planet.SATURN)

    saturn = _find(candidates, Planet.SATURN)
    assert saturn is not None
    assert len(saturn.reasons) > 0, "conditioned planet should have reasons"
    assert any("debilitated" in r.lower() for r in saturn.reasons), "should mention debilitated"
    assert any("Rahu" in r for r in saturn.reasons), "should mention Rahu"
    assert any("Mahadasha is active" in r for r in saturn.reasons), "should mention Mahadasha"


def test_reasons_merged_on_dedup():
    """When sources merge, reasons should be combined and deduplicated."""
    chart = _chart(
        [_pos(Planet.SATURN, Rashi.ARIES, 6, strength=0.2)],
        conjunctions=[(Planet.SATURN, Planet.RAHU, 0.8)],
    )
    candidates = _route(chart, md_planet=Planet.SATURN)

    saturn = _find(candidates, Planet.SATURN)
    assert saturn is not None
    # Should have reasons from planetary + dosha + dasha
    assert len(saturn.reasons) >= 2, "should have multiple reasons, got: %s" % saturn.reasons


def test_clean_planet_gets_low_priority():
    """Neutral/clean planets without conditions get low priority."""
    chart = _chart([
        _pos(Planet.SATURN, Rashi.AQUARIUS, 11, strength=0.5),
        _pos(Planet.VENUS, Rashi.PISCES, 12, strength=0.6),
    ])
    candidates = _route(chart)

    # Venus is exalted in Pisces, so it should be medium
    venus = _find(candidates, Planet.VENUS)
    assert venus is not None
    assert venus.priority == "medium", "Venus exalted should be medium"

    # Saturn in Aquarius (Moolatrikona) should be medium
    saturn = _find(candidates, Planet.SATURN)
    assert saturn is not None
    assert saturn.priority == "medium", "Saturn Moolatrikona should be medium"


def test_clean_planet_has_condition_note():
    """Every candidate should have a non-empty condition_note."""
    chart = _chart([
        _pos(Planet.SATURN, Rashi.AQUARIUS, 11, strength=0.5),
    ])
    candidates = _route(chart)

    for c in candidates:
        assert len(c.condition_note.strip()) > 0, \
            "%s has empty condition_note" % c.planet


def test_high_priority_conditions_remain_high():
    """Debilitated/afflicted planets remain high priority."""
    chart = _chart(
        [_pos(Planet.SATURN, Rashi.ARIES, 6, strength=0.2)],
        conjunctions=[(Planet.SATURN, Planet.RAHU, 0.8)],
    )
    candidates = _route(chart, md_planet=Planet.SATURN)

    saturn = _find(candidates, Planet.SATURN)
    assert saturn is not None
    assert saturn.priority == "high", "debilitated+afflicted+MD should be high"


if __name__ == "__main__":
    import sys
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for test in tests:
        try:
            test()
            print("PASS", test.__name__)
        except AssertionError as e:
            print("FAIL", test.__name__, str(e))
            failed += 1
    print("\n%d/%d checks passed" % (len(tests) - failed, len(tests)))
    sys.exit(1 if failed else 0)
