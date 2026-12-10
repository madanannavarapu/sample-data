"""Checks for the 9 remedy categories added to vedic_astrology.remedies.

Run: py test_remedy_categories.py   (or pytest)
"""
from vedic_astrology.constants import Planet
from vedic_astrology.remedies import YAMA_NIYAMA, RemediesDatabase

FIELDS = ["havan", "jadi", "seva", "mudras", "asanas", "yantras", "bhasma", "snan", "rudraksha"]


def test_all_planets_have_all_nine_categories():
    db = RemediesDatabase()
    for planet in Planet:
        remedy = db.remedies[planet]
        for field in FIELDS:
            data = getattr(remedy, field)
            assert isinstance(data, dict), "%s.%s must be a dict" % (planet.name, field)
            assert data.get("items"), "%s.%s missing items" % (planet.name, field)
            assert data.get("source"), "%s.%s missing source" % (planet.name, field)


def test_existing_fields_untouched():
    db = RemediesDatabase()
    remedy = db.remedies[Planet.SUN]
    assert remedy.planet_name
    assert remedy.mantras and remedy.charities and remedy.days


def test_yama_niyama_constant():
    assert len(YAMA_NIYAMA) == 10
    assert YAMA_NIYAMA[0] == "Ahimsa"
    assert YAMA_NIYAMA[-1] == "Ishvara Pranidhana"
    assert len(set(YAMA_NIYAMA)) == 10


def test_rudraksha_mapping_is_modern_convention():
    db = RemediesDatabase()
    for mukhi, planet in enumerate(Planet, start=1):
        data = db.remedies[planet].rudraksha
        assert data["items"].startswith("%d Mukhi" % mukhi), "%s should map to %d Mukhi" % (planet.name, mukhi)
        assert data.get("tradition") == "Modern Jyotisha convention"
        assert data.get("notes"), "%s rudraksha must carry the non-Puranic disclaimer" % planet.name


def test_jadi_and_bhasma_have_usage_guard():
    db = RemediesDatabase()
    for planet in Planet:
        jadi = db.remedies[planet].jadi
        bhasma = db.remedies[planet].bhasma
        assert "not an instruction to ingest" in jadi.get("usage", ""), "%s jadi guard missing" % planet.name
        assert "not for ingestion" in bhasma.get("usage", ""), "%s bhasma guard missing" % planet.name


def test_api_all_planets_response_shape():
    """planet='all' must keep returning 9 remedies plus the Yama/Niyama layer."""
    from vedic_astrology.web.app import app
    client = app.test_client()
    resp = client.post("/api/remedies", json={"planet": "all"})
    assert resp.status_code == 200, "all -> %s" % resp.status_code
    body = resp.get_json()
    assert body["status"] == "success"
    assert len(body["remedies"]) == 9
    assert len(body["yama_niyama"]) == 10
    for name, row in body["remedies"].items():
        for field in FIELDS:
            assert field in row, "%s missing %s" % (name, field)
        assert isinstance(row["gemstone"], dict), "%s.gemstone must stay a dict" % name


def test_api_single_planet_branch_returns_200():
    """Regression: this branch called .split() on the gemstone dict -> HTTP 400 for every planet."""
    from vedic_astrology.web.app import app
    client = app.test_client()
    for planet in ["Saturn", "saturn", "Sun", "Ketu"]:
        resp = client.post("/api/remedies", json={"planet": planet})
        assert resp.status_code == 200, "%s -> %s %s" % (planet, resp.status_code, resp.get_json())
        body = resp.get_json()
        assert body["status"] == "success"
        assert isinstance(body["gemstone"], dict), "%s gemstone must be a dict" % planet
        assert body["gemstone"].get("name"), "%s gemstone missing name" % planet
        assert "wear gemstone" in body["reference"], "%s reference string not built" % planet
        assert len(body["yama_niyama"]) == 10


def _build_test_chart(saturn_sign, saturn_house, saturn_strength, conjunctions):
    """Build a minimal BirthChartData with Saturn in specified condition."""
    from datetime import datetime
    from vedic_astrology.constants import Planet, Rashi, House, Nakshatra
    from vedic_astrology.calculations import PlanetPosition
    from vedic_astrology.charts import BirthChartData

    saturn_pos = PlanetPosition(
        planet=Planet.SATURN,
        longitude=0.0, latitude=0.0, speed=0.0,
        sign=saturn_sign, sign_longitude=15.0,
        degree=15, minute=0, second=0,
        nakshatra=Nakshatra.ASHWINI, nakshatra_pada=1,
        retrograde=False, house=House(saturn_house), strength=saturn_strength,
    )
    chart = BirthChartData(
        birth_datetime=datetime(1990, 1, 15, 10, 30),
        latitude=28.6139, longitude=77.2090,
        planet_positions={Planet.SATURN: saturn_pos},
        conjunctions=conjunctions, oppositions=[],
    )
    return chart


def test_planetary_condition_debilitated_with_rahu_gets_pacification():
    """Chart A: Saturn debilitated (Aries) + Rahu conjunction -> pacification present, condition_note differs."""
    from vedic_astrology.constants import Planet, Rashi
    from vedic_astrology.web.app import app, chart_data
    client = app.test_client()

    chart = _build_test_chart(
        saturn_sign=Rashi.ARIES, saturn_house=6, saturn_strength=0.2,
        conjunctions=[(Planet.SATURN, Planet.RAHU, 0.8)],
    )
    chart_data["chart"] = chart
    chart_data["mahadashas"] = None

    resp = client.post("/api/remedies", json={"planet": "Saturn"})
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["status"] == "success"

    assert "condition_note" in body, "missing condition_note"
    note = body["condition_note"]
    assert "debilitated" in note.lower(), "note should mention debilitated: %s" % note
    assert "Rahu" in note, "note should mention Rahu contact: %s" % note

    assert "pacification" in body, "missing pacification for afflicted Saturn"
    pac = body["pacification"]
    assert isinstance(pac, dict), "pacification must be a dict"
    assert len(pac.get("items", [])) > 0, "pacification items must not be empty"

    assert body["priority"] in ("high", "primary"), "debilitated+afflicted should be high/primary priority"

    # full lists returned (truncation lifted)
    assert len(body["mantras"]) >= 3, "debilitated planet should get full mantra list"


def test_planetary_condition_exalted_clean_no_pacification():
    """Chart B: Saturn exalted (Libra) + no malefic contact -> no pacification, different note."""
    from vedic_astrology.constants import Planet, Rashi
    from vedic_astrology.web.app import app, chart_data
    client = app.test_client()

    chart = _build_test_chart(
        saturn_sign=Rashi.LIBRA, saturn_house=7, saturn_strength=0.9,
        conjunctions=[],
    )
    chart_data["chart"] = chart
    chart_data["mahadashas"] = None

    resp = client.post("/api/remedies", json={"planet": "Saturn"})
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["status"] == "success"

    assert "condition_note" in body, "missing condition_note"
    note = body["condition_note"]
    assert "exalted" in note.lower(), "note should mention exalted: %s" % note
    assert "Rahu" not in note, "exalted clean chart should not mention Rahu: %s" % note

    assert "pacification" not in body, "clean chart should NOT have pacification"

    assert body["priority"] != "high" or body.get("is_current_dasha"), "exalted non-dasha should not be high"

    # existing keys still present
    assert isinstance(body["gemstone"], dict), "gemstone must be dict"
    assert "mantras" in body
    assert "yama_niyama" in body


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for test in tests:
        test()
        print("PASS", test.__name__)
    print("\n%d checks passed" % len(tests))
