"""
SPEC 8 Phase 2B tests: POST /api/dasha effects contract
========================================================
Regression for the renderer crash `cd.effects.map is not a function`:
DASHA_MEANINGS stores effects as a comma-separated string, but the
displayDasha renderer calls .map()/.forEach() on effects, ad_effects
and dashalu reasons. The route must normalize them to arrays.

Deterministic for any current date: assertions hold regardless of which
planet currently rules, by cross-checking content against DASHA_MEANINGS.

Run: py -m pytest test_dasha_api.py -q
"""

from vedic_astrology.constants import DASHA_MEANINGS, Planet
from vedic_astrology.web.app import app, planet_name

client = app.test_client()

_NAME_TO_PLANET = {planet_name(p): p for p in Planet if p in DASHA_MEANINGS}


def _seeded_dasha():
    seed = client.post("/api/generate-chart", json={
        "birth_datetime": "1990-01-15T10:30",
        "latitude": 28.6139,
        "longitude": 77.2090,
        "place_name": "Delhi",
    })
    assert seed.status_code == 200, seed.get_json()
    resp = client.post("/api/dasha")
    assert resp.status_code == 200, resp.get_json()
    payload = resp.get_json()
    assert payload["status"] == "success", payload
    return payload


def _expected_effects(planet_label):
    raw = DASHA_MEANINGS[_NAME_TO_PLANET[planet_label]]["effects"]
    return [e.strip() for e in raw.split(",") if e.strip()]


def test_01_current_dasha_effects_is_list():
    """current_dasha.effects renders via .map(); must be an array."""
    cd = _seeded_dasha()["current_dasha"]
    assert isinstance(cd["effects"], list)
    assert all(isinstance(e, str) for e in cd["effects"])
    assert cd["effects"] == _expected_effects(cd["mahadasha"])
    if "ad_effects" in cd:
        assert isinstance(cd["ad_effects"], list)
        assert cd["ad_effects"] == _expected_effects(cd["antardasha"])


def test_02_mahadasha_effects_are_lists():
    """Every mahadasha entry effects renders via list iteration."""
    payload = _seeded_dasha()
    assert isinstance(payload["mahadashas"], list)
    assert len(payload["mahadashas"]) > 0
    for md in payload["mahadashas"]:
        assert isinstance(md["effects"], list), md["planet"]
        assert md["effects"] == _expected_effects(md["planet"])


def test_03_dashalu_reasons_are_lists():
    """dashalu reasons render via .forEach(); must be arrays."""
    current = _seeded_dasha()["dashalu"]["current"]
    assert isinstance(current["reasons"], list)
    if "ad_reasons" in current:
        assert isinstance(current["ad_reasons"], list)
