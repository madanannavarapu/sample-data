"""
SPEC 8 Phase 2A tests: POST /api/muhurat served by the SPEC 8 engines
====================================================================
The /api/muhurat production path must use PanchangaEngine (limbs) and
MuhurtaEngine (windows) instead of the legacy heuristic panchang.py /
MuhuratCalculator. Asserts the full JSON contract on the deterministic
probe date 2026-09-22, Delhi / Asia/Kolkata (local-noon anchor).

All values asserted here were verified against the live SPEC 8 engines
and the running endpoint before this file was written.

Run: py -m pytest test_muhurat_api.py -q
"""

from vedic_astrology.web.app import app

client = app.test_client()

_PROBE = {
    "date": "2026-09-22",
    "latitude": 28.6139,
    "longitude": 77.2090,
    "timezone": "Asia/Kolkata",
}


def _post(**overrides):
    body = dict(_PROBE)
    body.update(overrides)
    return client.post("/api/muhurat", json=body)


def _ok(**overrides):
    resp = _post(**overrides)
    assert resp.status_code == 200, resp.get_json()
    payload = resp.get_json()
    assert payload["status"] == "success", payload
    return payload


def test_01_route_registered_and_uses_spec_engines():
    """POST /api/muhurat responds 200; payload carries SPEC 8 provenance,
    not the legacy heuristic reference text."""
    payload = _ok()
    assert payload["date"] == "2026-09-22"
    assert "PanchangaEngine" in payload["reference"]
    assert "MuhurtaEngine" in payload["reference"]
    assert "Surya Siddhanta lunar calculations" not in payload["reference"]


def test_02_panchanga_limbs_match_spec_engine():
    """Vara / tithi / nakshatra+padas / yoga / karana equal the verified
    PanchangaEngine values for the probe date (legacy heuristic gave
    Monday/Amavasya/Dhanishta/Dhruva/Kimstughna here)."""
    p = _ok()["panchang"]
    assert p["vara"] == "Tuesday"
    assert p["tithi"] == "Ekadashi (Shukla)"
    assert p["tithi_number"] == 11
    assert p["tithi_phase"] == "Shukla"
    assert p["nakshatra"] == "Shravana"
    assert p["nakshatra_pada"] == 1
    assert p["yoga"] == "Atiganda"
    assert p["yoga_type"] is None
    assert p["karana"] == "Vishti"


def test_03_solar_lunar_timings_match_spec_engine():
    """Sunrise/sunset/moonrise/moonset are HH:MM strings from the SPEC 8
    astronomical events."""
    p = _ok()["panchang"]
    assert p["sunrise"] == "06:09"
    assert p["sunset"] == "18:18"
    assert p["moonrise"] == "15:48"
    assert p["moonset"] == "01:43"
    assert p["notes"] == []


def test_04_auspicious_windows_from_muhurta_engine():
    """muhurat_windows holds the two SPEC 8 shubh muhurtas (brahma, abhijit)
    with keys preserved and no invented quality/planet/interpretation."""
    payload = _ok()
    windows = payload["muhurat_windows"]
    assert [(w["start_time"], w["end_time"]) for w in windows] == [
        ("04:33", "05:21"),
        ("11:49", "12:38"),
    ]
    for w in windows:
        assert {
            "start_time", "end_time", "quality", "quality_sanskrit",
            "ruling_planet", "ruling_planet_sanskrit", "interpretation",
        } == set(w)
        assert w["quality"] is None
        assert w["quality_sanskrit"] is None
        assert w["ruling_planet"] is None
        assert w["ruling_planet_sanskrit"] is None
        assert w["interpretation"] is None


def test_05_inauspicious_kalas_in_factors():
    """Rahu/yamaganda/gulika stay in factors as SPEC 8 HH:MM spans."""
    payload = _ok()
    assert payload["factors"] == {
        "rahu_kala": "15:16 - 16:47",
        "yamaghanda": "09:11 - 10:42",
        "gulika_kala": "12:13 - 13:44",
    }


def test_06_no_heuristic_interpretation_fields():
    """Score/overall_quality/notes have no SPEC 8 source, so they are
    null/empty instead of legacy-heuristic values."""
    payload = _ok()
    assert payload["score"] is None
    assert payload["overall_quality"] is None
    assert payload["overall_quality_sanskrit"] is None
    assert payload["notes"] == []


def test_07_response_shape_survives_frontend_guards():
    """Every key the displayMuhurat renderer touches exists with a
    null-safe type (renderer uses || '' / ?. / length checks)."""
    payload = _ok()
    for key in (
        "date", "score", "overall_quality", "overall_quality_sanskrit",
        "factors", "muhurat_windows", "notes", "panchang",
        "reference", "references", "muhurtham_analysis",
    ):
        assert key in payload, key
    p = payload["panchang"]
    for key in (
        "tithi", "tithi_number", "tithi_phase", "nakshatra", "nakshatra_pada",
        "yoga", "yoga_type", "karana", "vara", "sunrise", "sunset",
        "moonrise", "moonset", "notes",
    ):
        assert key in p, key
