"""
SPEC 8 Phase 3 P2 tests: POST /api/report unified orchestration
===============================================================
Covers a full deterministic report, shared-calculation reuse, section
contracts (birth facts, panchanga/muhurta, remedies, procedures),
provenance survival, invalid input, partial failure, fatal failure,
and JSON serializability. Existing endpoint contracts are untouched.

Run: py -m pytest test_report_api.py -q
"""

import json
from unittest.mock import patch
from zoneinfo import ZoneInfo

from vedic_astrology.astronomical import Location
from vedic_astrology.charts import BirthChart
from vedic_astrology.constants import Planet
from vedic_astrology.dasha import VimshottariDasha
from vedic_astrology.doshas import DoshaDetector
from vedic_astrology.muhurta_engine import MuhurtaEngine
from vedic_astrology.nakshatras import NakshatraCalculator
from vedic_astrology.panchanga_engine import PanchangaEngine
from vedic_astrology.report_context import build_report_context
from vedic_astrology.web.app import app, planet_name
from vedic_astrology.yogas import YogaDetector

client = app.test_client()

_BIRTH = {
    "birth_datetime": "1990-01-15T10:30",
    "latitude": 28.6139,
    "longitude": 77.2090,
    "timezone": "Asia/Kolkata",
    "place_name": "Delhi",
}

_SECTIONS = (
    "chart", "dasha", "yogas", "doshas", "birth_facts",
    "panchanga", "muhurta", "remedies", "derived", "procedures",
)


def _post(**overrides):
    body = dict(_BIRTH)
    body.update(overrides)
    return client.post("/api/report", json=body)


def _ok(**overrides):
    resp = _post(**overrides)
    assert resp.status_code == 200, resp.get_json()
    payload = resp.get_json()
    assert payload["status"] in ("ok", "partial"), payload
    return payload


def test_01_full_report_ok_and_serializable():
    """Deterministic birth input yields every section; response is JSON."""
    payload = _ok()
    assert payload["status"] == "ok", payload["sections"]
    assert set(payload["sections"]) == set(_SECTIONS)
    for name, sec in payload["sections"].items():
        assert sec["status"] == "ok", (name, sec)
    assert payload["meta"]["report_version"] == "1"
    assert payload["meta"]["computed_at"]
    assert payload["input"]["birth_datetime"] == _BIRTH["birth_datetime"]
    assert payload["input"]["timezone"] == "Asia/Kolkata"
    json.dumps(payload)


def test_02_shared_calculation_runs_once():
    """ReportContext engines are constructed exactly once per report;
    section builders add no recalculation of shared components."""
    classes = [BirthChart, VimshottariDasha, NakshatraCalculator, YogaDetector, DoshaDetector]
    targets = [
        "vedic_astrology.report_context.BirthChart",
        "vedic_astrology.report_context.VimshottariDasha",
        "vedic_astrology.report_context.NakshatraCalculator",
        "vedic_astrology.report_context.YogaDetector",
        "vedic_astrology.report_context.DoshaDetector",
    ]
    with (
        patch(targets[0], wraps=classes[0]) as m0,
        patch(targets[1], wraps=classes[1]) as m1,
        patch(targets[2], wraps=classes[2]) as m2,
        patch(targets[3], wraps=classes[3]) as m3,
        patch(targets[4], wraps=classes[4]) as m4,
    ):
        payload = _ok()
    assert payload["status"] == "ok"
    assert (m0.call_count, m1.call_count, m2.call_count, m3.call_count, m4.call_count) == (1, 1, 1, 1, 1)


def test_03_report_matches_live_endpoint_contracts():
    """Orchestrated values equal the existing endpoints' values for the
    same birth (no divergence between report and tabs)."""
    payload = _ok()
    ctx = build_report_context(
        _BIRTH["birth_datetime"], _BIRTH["latitude"], _BIRTH["longitude"],
        _BIRTH["timezone"], _BIRTH["place_name"],
    )
    md_planet = ctx.current_mahadasha.planet
    assert payload["sections"]["dasha"]["data"]["current_dasha"]["mahadasha"] == planet_name(md_planet)
    assert payload["sections"]["chart"]["data"]["moon_nakshatra"]["name"] == ctx.moon_nakshatra.name
    assert [y["name"] for y in payload["sections"]["yogas"]["data"]["yogas"]] == [y.name for y in ctx.yogas]
    assert isinstance(md_planet, Planet)


def test_04_birth_facts_present_with_rules():
    """Facts plus rule evaluation survive. The 1990 Delhi fixture matches
    no production rule (honest rule_not_matched with trigger facts); the
    known Amavasya fixture matches BPHS 86 with its claim."""
    data = _ok()["sections"]["birth_facts"]["data"]
    assert "tithi" in data["facts"] and "nakshatra" in data["facts"]
    assert len(data["rules"]) == 1
    unmatched = data["rules"][0]
    assert unmatched["status"] == "rule_not_matched"
    assert unmatched["rule_id"] is None
    assert unmatched["trigger_facts"]

    matched = _ok(
        birth_datetime="2026-11-08T18:00", latitude=12.9716,
        longitude=77.5946,
    )["sections"]["birth_facts"]["data"]["rules"][0]
    assert matched["rule_id"] == "BPHS_86_AMAVASYA_BIRTH"
    assert matched["claim_id"] == "BPHS_86_1_9"


def test_05_panchanga_muhurta_from_spec_engines():
    """Limbs and windows equal direct SPEC 8 runs at the birth instant;
    no legacy score/quality keys."""
    from datetime import datetime
    aware = datetime(1990, 1, 15, 10, 30, tzinfo=ZoneInfo("Asia/Kolkata"))
    loc = Location(latitude=28.6139, longitude=77.2090, timezone="Asia/Kolkata")
    limbs = PanchangaEngine().calculate(aware, loc)
    data = _ok()["sections"]["panchanga"]["data"]
    assert data["vara"] == limbs.vara.name
    assert data["nakshatra"] == limbs.nakshatra.name
    assert data["karana"] == limbs.karana.name
    assert "score" not in data and "quality" not in data
    windows = MuhurtaEngine().calculate(aware, loc)
    mdata = _ok()["sections"]["muhurta"]["data"]
    assert mdata["factors"]["rahu_kala"] is not None
    assert windows.rahu_kalam.status.value == "available"
    assert data["context"] == "birth"
    assert data["today"] and data["today"].get("tithi")
    assert mdata["context"] == "birth"
    assert mdata["birth_muhurta"]["verdict"] in ("auspicious", "inauspicious", "neutral")
    assert mdata["birth_muhurta"]["reason"]
    assert mdata["today"] and mdata["today"].get("windows") is not None
    dg = data["today"].get("daily_guide")
    assert dg and not dg.get("error")
    assert set(dg) >= {"summary", "activities", "mantras", "schedule", "fasting", "weekday_vrat",
                       "weekday_practice", "hora", "choghadiya", "transit",
                       "day_verdict", "color_of_day", "seva_today", "avoid_windows"}
    assert dg["summary"] and len(dg["summary"]) <= 3
    assert dg["day_verdict"]["verdict"] in ("favorable", "neutral", "caution")
    assert dg["day_verdict"]["reason"]
    assert dg["schedule"]["wake"] and dg["schedule"]["sleep"]
    sand = dg["schedule"]["sandhya"]
    assert sand["pratah"]["start"] and sand["pratah"]["end"]
    assert sand["sayam"]["start"] and sand["sayam"]["end"]
    assert dg["schedule"]["surya_namaskar"]["start"]
    assert dg["schedule"]["sunset_puja"]["start"]
    assert dg["mantras"] and dg["mantras"][0]["count"] in (108, 324)
    assert any(m.get("scope") == "mahadasha" for m in dg["mantras"])
    assert any(m.get("scope") == "daily" for m in dg["mantras"])
    assert dg["activities"]["good"] and dg["activities"]["avoid"]
    assert dg["weekday_vrat"]  # always set for a valid weekday
    assert dg["color_of_day"]
    assert dg["seva_today"]
    assert dg["avoid_windows"] and all(x["label"] and x["span"] for x in dg["avoid_windows"])
    assert len(dg["hora"]) == 12
    assert all(h.get("action") for h in dg["hora"])
    assert len(dg["choghadiya"]) == 8
    assert all(c.get("action") for c in dg["choghadiya"])
    assert dg["transit"] and dg["transit"]["notes"]  # gochar Jupiter/Saturn from natal Moon
    assert dg["transit"]["actions"]  # mantra/donation/seva per transiting planet
    if dg["fasting"]:
        assert dg["fasting"]["scope"] in ("full_day", "twilight")
        assert dg["fasting"]["practice"] and dg["fasting"]["deity"]


def test_06_remedies_chain_represented():
    """Full chain output present with enrichment intact."""
    data = _ok()["sections"]["remedies"]["data"]
    assert len(data["remedies"]) > 0
    first = next(iter(data["remedies"].values()))
    for key in ("priority", "priority_reasons", "rule_ids", "feasibility", "filter_reasons"):
        assert key in first, key
    assert data["filtering"]["total_candidates"] > 0


def test_07_procedures_explicit_no_fabrication():
    """Procedures carry engine statuses verbatim, including unresolved."""
    data = _ok()["sections"]["procedures"]["data"]
    assert len(data["procedures"]) > 0
    for proc in data["procedures"]:
        assert proc["procedure_status"] in ("resolved", "partially_resolved", "unresolved", "conflict")
        assert "unresolved_fields" in proc and "sources" in proc
    assert data["references"]["claim"] == "BPHS_87_4_13_PROCEDURE"


def test_08_provenance_aggregated():
    """Section-level provenance reaches the top-level list deduplicated."""
    payload = _ok()
    texts = [p["text"] for p in payload["provenance"]]
    assert len(texts) == len(set(texts)) > 0
    assert "BPHS_87_4_13_PROCEDURE" in texts


def test_09_invalid_input_is_400():
    """Missing/unknown inputs fail explicitly."""
    assert _post(birth_datetime=None).status_code == 400
    assert _post(timezone="Mars/Olympus").status_code == 400
    assert _post(latitude=999.0).status_code == 400
    resp = client.post("/api/report", json={})
    assert resp.status_code == 400
    assert resp.get_json()["status"] == "error"


def test_10_partial_on_section_failure():
    """One failing section yields HTTP 200 + partial with it marked."""
    with patch("vedic_astrology.report.PanchangaEngine", side_effect=RuntimeError("ephemeris down")):
        payload = _ok()
    assert payload["status"] == "partial"
    assert payload["sections"]["panchanga"]["status"] == "error"
    assert payload["sections"]["chart"]["status"] == "ok"
    assert payload["sections"]["remedies"]["status"] == "ok"


def test_11_fatal_when_context_impossible():
    """Context-level engine failure yields HTTP 500 + error."""
    with patch("vedic_astrology.report.build_report_context", side_effect=RuntimeError("no chart")):
        resp = _post()
    assert resp.status_code == 500
    assert resp.get_json()["status"] == "error"


def test_12_daily_guide_by_date():
    """POST /api/daily_guide returns panchanga + guide for a fixed future date."""
    resp = client.post("/api/daily_guide", json=dict(_BIRTH, guide_date="2026-10-01"))
    assert resp.status_code == 200, resp.get_json()
    data = resp.get_json()
    assert data["status"] == "ok"
    assert data["date"] == "2026-10-01"
    assert data["panchanga"]["tithi"]
    dg = data["daily_guide"]
    assert set(dg) >= {"summary", "day_verdict", "hora", "choghadiya", "mantras"}
    assert len(dg["hora"]) == 12
    assert client.post("/api/daily_guide", json=dict(_BIRTH, guide_date="nope")).status_code == 400
    assert client.post("/api/daily_guide", json=dict(_BIRTH)).status_code == 400


# --- Phase 0: real practice context, derived section, adhikara, claim metadata ---

def test_13_derived_section_is_labelled():
    """Derived remedies are in the report and explicitly labelled derived."""
    sec = _ok()["sections"]["derived"]
    assert sec["status"] == "ok"
    data = sec["data"]
    assert data["source_type"] == "derived"
    assert data["track"] == "derived"
    assert isinstance(data["derived_remedies"], list)


def test_14_child_gets_no_gemstone_but_keeps_practices():
    """Age is derived from birth data; a minor loses gemstones, not everything."""
    payload = _ok(birth_datetime="2020-01-15T10:30")
    remedies = payload["sections"]["remedies"]["data"]["remedies"]
    assert remedies, "safe practices should survive for a child"
    for entry in remedies.values():
        assert not entry.get("gemstone"), "child must not receive a gemstone"
        assert entry.get("adjusted_params"), "gemstone removal must be recorded"


def test_15_health_context_removes_fasting():
    """A supplied health condition removes fasting fields, keeps the rest."""
    payload = _ok(practice_context={"health_conditions": ["diabetes"]})
    remedies = payload["sections"]["remedies"]["data"]["remedies"]
    for entry in remedies.values():
        assert not entry.get("fasting_days"), "fasting must be removed on medical grounds"


def test_16_mudra_adhikara_is_surfaced():
    """Guru-required mudra claims are flagged wherever mudras are emitted."""
    remedies = _ok()["sections"]["remedies"]["data"]["remedies"]
    flagged = [e for e in remedies.values() if e.get("mudras")]
    assert flagged, "expected at least one mudra bundle"
    for entry in flagged:
        assert entry["mudra_adhikara"] == "guru_required"


def test_17_claim_metadata_carries_confidence():
    """Rendered claim ids carry stratum + confidence from PRIORITY."""
    meta = _ok()["sections"]["procedures"]["data"]["claim_metadata"]
    assert meta["claim"] == "BPHS_87_4_13_PROCEDURE"
    assert meta["stratum"] == "vedanga"
    assert meta["confidence"] == "translation-verified-single"

def test_18_report_distinguishes_three_remedy_sections():
    payload = _ok()
    data = payload["sections"]["derived"]["data"]
    assert "derived_remedies" in data
    assert "conditional_remedies" in data
    assert "birth_condition_remedies" in data
    assert isinstance(data["derived_remedies"], list)
    assert isinstance(data["conditional_remedies"], list)
    assert isinstance(data["birth_condition_remedies"], list)