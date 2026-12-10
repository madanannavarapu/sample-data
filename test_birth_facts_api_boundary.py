"""SPEC 8 Phase 1S — API boundary & invariant audit tests.

Validation-only. Exercises GET /api/birth-facts directly with deterministic
instants: representative Chaturdashi parts, the tithi transition, Amavasya,
the timezone invariant, provenance/procedure invariants, determinism and
session isolation. All instants were verified against the production path
during Phase 1S probing.
"""

import copy

from vedic_astrology.birth_facts import build_birth_facts
from vedic_astrology.birth_rule_projection import evaluate_birth_facts
from vedic_astrology.web.app import app

BPHS_87 = "BPHS_87_KRISHNA_CHATURDASHI_PARTS_2_6"
BPHS_86 = "BPHS_86_AMAVASYA_BIRTH"

# Deterministic whole-minute instants (IST wall clock) inside the Dec 2026
# Krishna Chaturdashi interval and the tithi after it.
CASE_P1 = dict(birth_datetime="2026-12-07T02:23", tithi=29, part=1)   # no BPHS 87
CASE_P2 = dict(birth_datetime="2026-12-07T06:42", tithi=29, part=2)   # BPHS 87
CASE_P6 = dict(birth_datetime="2026-12-07T23:55", tithi=29, part=6)   # BPHS 87
CASE_NEXT = dict(birth_datetime="2026-12-08T04:14", tithi=30, part=1)  # Amavasya
CASE_AMAVASYA = dict(birth_datetime="2026-11-08T18:00", tithi=30, part=2)  # BPHS 86
CASE_WRONG_TITHI = dict(birth_datetime="2026-09-18T17:30", tithi=8, part=2)  # no match

BASE = {"latitude": "12.9716", "longitude": "77.5946", "timezone": "Asia/Kolkata"}

FORBIDDEN = {"mantra", "count", "deity", "havan", "kalasha", "idol", "gemstone",
             "fasting", "weekday", "colour", "muhurta", "temple", "timing",
             "repetition", "procedure", "materials"}


def _call(client, case, timezone="Asia/Kolkata"):
    return client.get("/api/birth-facts",
                      query_string={**BASE, "timezone": timezone,
                                    "birth_datetime": case["birth_datetime"]})


class TestApiBoundary:
    """1S-D: representative boundary cases through the API."""

    def test_01_krishna_chaturdashi_part_one_no_match(self):
        r = _call(app.test_client(), CASE_P1)
        j = r.get_json()
        assert r.status_code == 200
        bf = j["birth_facts"]
        assert bf["tithi"]["number"] == 29 and bf["tithi"]["name"] == "Krishna Chaturdashi"
        assert bf["tithi_part"] == 1
        assert j["source_rules"][0]["rule_id"] is None
        assert j["source_rules"][0]["status"] == "rule_not_matched"

    def test_02_krishna_chaturdashi_part_two_matches(self):
        j = _call(app.test_client(), CASE_P2).get_json()
        assert j["birth_facts"]["tithi"]["number"] == 29
        assert j["birth_facts"]["tithi_part"] == 2
        assert j["source_rules"][0]["rule_id"] == BPHS_87
        assert j["source_rules"][0]["status"] == "matched"

    def test_03_krishna_chaturdashi_part_six_matches(self):
        j = _call(app.test_client(), CASE_P6).get_json()
        assert j["birth_facts"]["tithi"]["number"] == 29
        assert j["birth_facts"]["tithi_part"] == 6
        assert j["source_rules"][0]["rule_id"] == BPHS_87
        assert j["source_rules"][0]["status"] == "matched"

    def test_04_next_tithi_after_chaturdashi(self):
        j = _call(app.test_client(), CASE_NEXT).get_json()
        assert j["birth_facts"]["tithi"]["number"] == 30  # Amavasya (tithi after Chaturdashi)
        assert j["birth_facts"]["tithi_part"] == 1
        # Verified pre-existing behavior: Amavasya part 1 fires BPHS 86.
        assert j["source_rules"][0]["rule_id"] == BPHS_86

    def test_05_amavasya(self):
        j = _call(app.test_client(), CASE_AMAVASYA).get_json()
        assert j["birth_facts"]["tithi"]["number"] == 30
        assert j["birth_facts"]["tithi_part"] == 2
        assert j["source_rules"][0]["rule_id"] == BPHS_86

    def test_06_wrong_tithi_part_two_no_match(self):
        j = _call(app.test_client(), CASE_WRONG_TITHI).get_json()
        assert j["birth_facts"]["tithi"]["number"] == 8
        assert j["birth_facts"]["tithi_part"] == 2
        assert j["source_rules"][0]["rule_id"] is None
        assert j["source_rules"][0]["status"] == "rule_not_matched"

    def test_07_api_agrees_with_internal_calculation(self):
        import datetime as _dt
        from zoneinfo import ZoneInfo
        from vedic_astrology.astronomical import Location
        client = app.test_client()
        loc = Location(12.9716, 77.5946, "Asia/Kolkata")
        for case in (CASE_P1, CASE_P2, CASE_P6, CASE_NEXT, CASE_AMAVASYA, CASE_WRONG_TITHI):
            j = _call(client, case).get_json()
            dt_str = case["birth_datetime"]  # "2026-12-07T02:23"
            bf = build_birth_facts(_dt.datetime.fromisoformat(dt_str).replace(tzinfo=ZoneInfo("Asia/Kolkata")), loc)
            res = evaluate_birth_facts(bf)
            api_bf = j["birth_facts"]
            assert api_bf["tithi"]["number"] == bf.tithi.number
            assert api_bf["tithi_part"] == bf.tithi_part
            assert api_bf["nakshatra"] == bf.nakshatra.name
            assert api_bf["pada"] == bf.pada
            assert j["source_rules"][0]["rule_id"] == res.rule_id
            assert j["source_rules"][0]["status"] == res.status.value


class TestApiTimezoneInvariant:
    """1S-E: same physical instant via two timezone representations."""

    def test_08_utc_and_kolkata_representations_agree(self):
        client = app.test_client()
        ist = _call(client, dict(birth_datetime="2026-12-07T02:23"), timezone="Asia/Kolkata").get_json()
        utc = _call(client, dict(birth_datetime="2026-12-06T20:53"), timezone="UTC").get_json()
        a, b = ist["birth_facts"], utc["birth_facts"]
        assert a["datetime_utc"] == b["datetime_utc"] == "2026-12-06T20:53:00+00:00"
        # aware datetime NOT reinterpreted as naive local time: the UTC
        # representation must not be shifted by +5:30.
        assert b["datetime_utc"].endswith("+00:00") and "+05:30" not in b["datetime_utc"]
        assert a["tithi"]["number"] == b["tithi"]["number"] == 29
        assert a["tithi_part"] == b["tithi_part"] == 1
        assert a["nakshatra"] == b["nakshatra"] == "VISHAKHA"
        assert a["pada"] == b["pada"] == 2
        assert a["yoga"]["number"] == b["yoga"]["number"] == 6
        assert a["karana"]["number"] == b["karana"]["number"]
        # Only the timezone label may differ.
        assert a["location"]["timezone"] == "Asia/Kolkata"
        assert b["location"]["timezone"] == "UTC"


class TestProvenanceAndProcedure:
    """1S-G / 1S-H: provenance identity and forbidden-field invariants."""

    def test_09_bphs87_provenance_invariants(self):
        j = _call(app.test_client(), CASE_P2).get_json()
        sr = j["source_rules"][0]
        assert sr["rule_id"] == BPHS_87
        assert sr["claim_id"] == "BPHS_87_1_3"
        assert sr["source"] == "Brihat Parashara Hora Shastra"
        assert sr["source_id"] == "BPHS"
        assert sr["source_locator"] == {"book": "Brihat Parashara Hora Shastra",
                                        "chapter": "87", "verse": "1-3"}
        assert sr["evidence_status"] == "sourced"
        assert sr["verification_status"] == "claim_verified"
        assert sr["convention"] is None
        assert sr["trigger_facts"] == {"birth_tithi": "KRISHNA_CHATURDASHI", "tithi_part": 2}

    def test_10_no_unsupported_chapter87_procedure_fields(self):
        client = app.test_client()
        for case in (CASE_P1, CASE_P2, CASE_P6, CASE_NEXT, CASE_AMAVASYA, CASE_WRONG_TITHI):
            j = _call(client, case).get_json()
            for sr in j["source_rules"]:
                out = sr.get("output") or {}
                value = out.get("value") or {}
                assert set(value).issubset({"action", "description"}), value.keys()
                if sr["rule_id"] == BPHS_87:
                    assert value["action"] == "immediate_remedial_measures"
                    assert FORBIDDEN.isdisjoint(value)
                    assert FORBIDDEN.isdisjoint(out.get("label", "").lower().split())


class TestDeterminismAndIsolation:
    """1S-I / 1S-J: repeated requests, no session contamination."""

    def test_11_repeated_requests_identical(self):
        client = app.test_client()
        first = _call(client, CASE_P2).get_json()
        for _ in range(3):
            again = _call(client, CASE_P2).get_json()
            assert again == first

    def test_12_cross_request_no_leakage(self):
        client = app.test_client()
        a1 = _call(client, CASE_P1).get_json()
        _b = _call(client, CASE_P2).get_json()     # different request in between
        a2 = _call(client, CASE_P1).get_json()
        assert a2 == a1

    def test_13_remedies_unchanged_after_birth_facts_requests(self):
        client = app.test_client()
        for case in (CASE_P1, CASE_P2, CASE_P6, CASE_AMAVASYA):
            assert _call(client, case).status_code == 200
        r = client.post("/api/remedies", json={})
        j = r.get_json()
        assert r.status_code == 200
        # Verified pre-existing empty-session contract: generic 9-planet map.
        assert j["status"] == "success"
        assert j["filtering"]["total_candidates"] == 9