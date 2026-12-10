"""Contract tests for the deity reference route/module.

The point: the route composes existing data (graha→deity mapping, scripture
grounding queries, curated temple data) without creating claims, without
writing engine data into S5, and always labels source_type.
"""
import pytest

from vedic_astrology.constants import Planet
from vedic_astrology.deity_reference import (
    deity_reference,
    deity_reference_all,
    resolve_graha,
)
from vedic_astrology.scripture_grounding import query


class TestResolveGraha:
    def test_by_enum_name(self):
        assert resolve_graha("MARS") is Planet.MARS
        assert resolve_graha("mars") is Planet.MARS

    def test_by_int(self):
        assert resolve_graha(2) is Planet.MARS
        assert resolve_graha("2") is Planet.MARS

    def test_by_sanskrit_name(self):
        assert resolve_graha("Mangal") is Planet.MARS
        assert resolve_graha("Shani") is Planet.SATURN

    def test_by_alias(self):
        assert resolve_graha("Kartikeya") is Planet.MARS
        assert resolve_graha("Skanda") is Planet.MARS

    def test_unknown_raises(self):
        with pytest.raises(ValueError):
            resolve_graha("PLUTO")


class TestDeityReference:
    def test_returns_required_keys(self):
        profile = deity_reference("MARS")
        required = {
            "graha", "graha_sanskrit", "associated_deity", "deity_source_type",
            "s2_claim", "s2_status_note", "s5_worship", "s5_source_type",
            "temple_options", "temple_source_type", "adhikara",
            "source_types_present",
        }
        assert required <= set(profile.keys())

    def test_deity_source_type_is_valid(self):
        for p in deity_reference_all():
            assert p["deity_source_type"] in ("scripture_s2", "engine")

    def test_s5_source_type_is_valid(self):
        for p in deity_reference_all():
            assert p["s5_source_type"] in ("scripture_s5", "none")

    def test_s5_empty_message(self):
        # devata has 0 cells — S5 must be empty with honest message
        profile = deity_reference("MARS")
        assert profile["s5_source_type"] == "none"
        assert "No verified" in profile["s5_worship"]["message"]
        assert profile["s5_worship"]["procedures"] == []

    def test_temple_source_type(self):
        for p in deity_reference_all():
            assert p["temple_source_type"] in ("app_curated", "s6_reception", "none")

    def test_temple_options_have_source_type(self):
        profile = deity_reference("MARS")
        for t in profile["temple_options"]:
            assert "source_type" in t
            assert t["source_type"] in ("app_curated", "s6_reception")

    def test_source_types_present_keys(self):
        profile = deity_reference("SUN")
        stp = profile["source_types_present"]
        assert set(stp.keys()) == {"scripture_s2", "scripture_s3", "scripture_s5", "scripture_s6", "engine", "app_curated"}

    def test_no_s5_coverage_increase(self):
        # devata × S5 must remain 0 after calling deity_reference
        cells = query("devata", "S5 \u0100gama-Tantra-Nigama")
        assert len(cells) == 0

    def test_s2_coverage_now_one(self):
        # devata × S2 now has 1 cell (Matsya Purana 93.13-15)
        cells = query("devata", "S2 Sm\u1e5bti-\u015a\u0101stra")
        assert len(cells) == 1
        assert len(cells[0]["claims"]) == 10

    def test_all_grahas(self):
        profiles = deity_reference_all()
        assert len(profiles) == 9

    def test_engine_never_labelled_scripture(self):
        # When s2_claim is None, deity_source_type must be "engine", not "scripture_s2"
        for p in deity_reference_all():
            if p["s2_claim"] is None:
                assert p["deity_source_type"] == "engine"


class TestDeityReferenceAPI:
    def test_single_graha(self):
        from vedic_astrology.web.app import app
        c = app.test_client()
        r = c.get("/api/deity-reference?graha_id=MARS")
        assert r.status_code == 200
        d = r.get_json()
        assert d["status"] == "success"
        assert "profile" in d
        assert d["profile"]["graha"] == "MARS"

    def test_all_grahas(self):
        from vedic_astrology.web.app import app
        c = app.test_client()
        r = c.get("/api/deity-reference")
        assert r.status_code == 200
        d = r.get_json()
        assert d["status"] == "success"
        assert len(d["profiles"]) == 9

    def test_unknown_graha(self):
        from vedic_astrology.web.app import app
        c = app.test_client()
        r = c.get("/api/deity-reference?graha_id=PLUTO")
        assert r.status_code == 400

    def test_post_method(self):
        from vedic_astrology.web.app import app
        c = app.test_client()
        r = c.post("/api/deity-reference", json={"graha_id": "SATURN"})
        assert r.status_code == 200
        d = r.get_json()
        assert d["profile"]["graha"] == "SATURN"
