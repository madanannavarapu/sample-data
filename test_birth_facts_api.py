"""
SPEC 8 Phase 1R tests: GET /api/birth-facts endpoint
=====================================================

Covers the mandated API checks: endpoint existence and statelessness, the
birth_facts section structure, tithi/tithi_part consistency with the verified
Phase 1Q probe fixtures, Amavasya -> BPHS 86 match, Chaturdashi part 2 -> 87
match, Chaturdashi part 1 no-match, provenance projection into the response,
trigger-fact serialization, the BPHS 87 procedure boundary, the /api/remedies
regression (unchanged no-chart behavior), and preservation of unknown facts
(abhukta_mula stays "unknown") plus the error contract.

All values asserted here were verified against the live calculation layer in
Phase 1Q (same fixtures as test_birth_rule_projection.py).
"""

from vedic_astrology.web.app import app

client = app.test_client()

_BASE_PARAMS = {
    "latitude": "12.9716",
    "longitude": "77.5946",
    "timezone": "Asia/Kolkata",
}


def _get(birth_datetime, **overrides):
    """GET /api/birth-facts with the Bangalore/IST probe location."""
    params = dict(_BASE_PARAMS)
    params["birth_datetime"] = birth_datetime
    params.update(overrides)
    return client.get("/api/birth-facts", query_string=params)


def _ok(birth_datetime, **overrides):
    resp = _get(birth_datetime, **overrides)
    assert resp.status_code == 200, resp.get_json()
    payload = resp.get_json()
    assert "_response" not in payload and {"birth_facts", "source_rules"} == set(payload)
    return payload


def test_01_route_registered_and_stateless():
    """GET /api/birth-facts responds 200 with a valid input and does not
    depend on the chart session (no generate-chart call needed)."""
    rule_methods = {m for rule in app.url_map.iter_rules() if rule.rule == "/api/birth-facts" for m in rule.methods}
    assert "GET" in rule_methods
    resp = _get("2026-11-08T18:00")
    assert resp.status_code == 200


def test_02_birth_facts_section_structure():
    """birth_facts carries the deterministic projected facts."""
    payload = _ok("2026-11-08T18:00")
    facts = payload["birth_facts"]
    assert {
        "datetime_utc", "location", "tithi", "tithi_part", "karana",
        "yoga", "nakshatra", "pada", "gandanta", "abhukta_mula", "sankranti",
    } == set(facts)
    assert set(facts["location"]) == {"latitude", "longitude", "timezone", "elevation"}
    assert set(facts["tithi"]) == {"number", "name", "paksha", "start_utc", "end_utc"}
    assert isinstance(facts["nakshatra"], str)  # enum -> member name
    assert isinstance(facts["pada"], int)


def test_03_tithi_and_tithi_part_match_probe():
    """Amavasya probe: tithi 30 part 2; Chaturdashi probe: tithi 29 parts
    1/2/6 -- identical to the verified Phase 1Q fixtures."""
    amavasya = _ok("2026-11-08T18:00")["birth_facts"]
    assert amavasya["tithi"]["number"] == 30
    assert amavasya["tithi_part"] == 2

    p1 = _ok("2026-12-07T03:00")["birth_facts"]
    p2 = _ok("2026-12-07T07:30")["birth_facts"]
    p6 = _ok("2026-12-08T01:00")["birth_facts"]
    assert p1["tithi"]["number"] == 29 and p1["tithi_part"] == 1
    assert p2["tithi"]["number"] == 29 and p2["tithi_part"] == 2
    assert p6["tithi"]["number"] == 29 and p6["tithi_part"] == 6


def test_04_amavasya_matches_bphs_86():
    """Amavasya birth projects BPHS 86 with its claim and matched status."""
    payload = _ok("2026-11-08T18:00")
    rules = payload["source_rules"]
    assert len(rules) == 1
    rule = rules[0]
    assert rule["rule_id"] == "BPHS_86_AMAVASYA_BIRTH"
    assert rule["status"] == "matched"
    assert rule["claim_id"] == "BPHS_86_1_9"


def test_05_chaturdashi_part2_matches_bphs_87():
    payload = _ok("2026-12-07T07:30")
    rule = payload["source_rules"][0]
    assert rule["rule_id"] == "BPHS_87_KRISHNA_CHATURDASHI_PARTS_2_6"
    assert rule["status"] == "matched"
    assert rule["trigger_facts"]["tithi_part"] == 2


def test_06_chaturdashi_part1_does_not_match():
    """Part 1 must not trigger BPHS 87 -- same boundary as the 1Q tests."""
    payload = _ok("2026-12-07T03:00")
    rule = payload["source_rules"][0]
    assert rule["status"] == "rule_not_matched"
    assert rule["rule_id"] is None


def test_07_provenance_projected_into_response():
    """Claim, locator, evidence and verification statuses survive the API."""
    payload = _ok("2026-12-07T07:30")
    rule = payload["source_rules"][0]
    assert rule["claim_id"] == "BPHS_87_1_3"
    assert rule["source"] == "Brihat Parashara Hora Shastra"
    assert rule["source_locator"] == {
        "book": "Brihat Parashara Hora Shastra",
        "chapter": "87",
        "verse": "1-3",
    }
    assert rule["evidence_status"] == "sourced"
    assert rule["verification_status"] == "claim_verified"
    assert rule["convention"] is None


def test_08_trigger_facts_serialized():
    """birth_tithi serializes to the Tithi member name, tithi_part stays int."""
    payload = _ok("2026-12-07T07:30")
    facts = payload["source_rules"][0]["trigger_facts"]
    assert facts["birth_tithi"] == "KRISHNA_CHATURDASHI"
    assert facts["tithi_part"] == 2


def test_09_procedure_boundary_in_output():
    """BPHS 87 output stays at action+description; no Ch.87 v4-13 items."""
    payload = _ok("2026-12-07T07:30")
    output = payload["source_rules"][0]["output"]
    assert set(output["value"]) == {"action", "description"}
    forbidden = {
        "mantra", "count", "deity", "havan", "kalasha", "idol",
        "gemstone", "fasting", "weekday", "colour", "muhurta",
        "temple", "timing", "repetition", "procedure",
    }
    assert not (set(output["value"]) & forbidden)
    assert output["value"]["action"] == "immediate_remedial_measures"


def test_10_remedies_regression_unchanged():
    """/api/remedies keeps its pre-existing no-chart behavior: 200 success
    with the generic 9-planet remedy map (remedy-API semantics untouched by
    the new birth-facts endpoint)."""
    # No chart is ever generated in this module, so the chart session is empty.
    # The pre-existing contract for an empty session is the generic 9-planet
    # remedy set (no chart, no doshas); the new endpoint must not alter it.
    resp = client.post("/api/remedies", json={"planet": "all"})
    assert resp.status_code == 200
    payload = resp.get_json()
    assert payload["status"] == "success"
    planets = {
        "Sun", "Moon", "Mars", "Mercury", "Jupiter",
        "Venus", "Saturn", "Rahu", "Ketu",
    }
    assert set(payload["remedies"]) == planets
    assert all(isinstance(entry, dict) for entry in payload["remedies"].values())
    assert payload["filtering"]["total_candidates"] == 9


def test_11_unknown_facts_and_error_contract():
    """abhukta_mula stays 'unknown' (never inferred); malformed inputs hit
    the project-standard 400 error shape."""
    payload = _ok("2026-11-08T18:00")
    assert payload["birth_facts"]["abhukta_mula"]["status"] == "unknown"

    # Missing required parameter
    resp = client.get("/api/birth-facts", query_string={
        "birth_datetime": "2026-11-08T18:00", "latitude": "12.9716",
        "longitude": "77.5946",
    })
    assert resp.status_code == 400
    body = resp.get_json()
    assert body["status"] == "error" and "timezone" in body["message"]

    # Malformed datetime
    resp = _get("08-11-2026 18:00")
    assert resp.status_code == 400
    assert resp.get_json()["status"] == "error"

    # Invalid timezone
    resp = _get("2026-11-08T18:00", timezone="Not/AZone")
    assert resp.status_code == 400
    assert resp.get_json()["status"] == "error"

    # Invalid latitude
    resp = _get("2026-11-08T18:00", latitude="95.0")
    assert resp.status_code == 400
    assert resp.get_json()["status"] == "error"