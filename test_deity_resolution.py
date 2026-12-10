"""Contract tests for the deity resolution route/module.

The point: deity_resolution composes chart trigger + S2 deity + S3 remedy
+ S5 worship check into a derived_deity_reference without creating claims
or modifying the matrix.
"""
import pytest

from vedic_astrology.constants import Planet
from vedic_astrology.deity_resolution import deity_resolution


class TestDeityResolution:
    def test_returns_required_keys(self):
        result = deity_resolution("Mars mahadasha active", "MARS")
        required = {
            "chart_trigger", "active_graha", "active_graha_sanskrit",
            "resolution_type", "deity", "graha_remedy",
            "deity_specific_worship", "type_b_bridge", "temple_options",
            "temple_source_type", "summary", "source_types_present",
        }
        assert required <= set(result.keys())

    def test_resolution_type(self):
        result = deity_resolution("test trigger", "MARS")
        assert result["resolution_type"] == "derived_deity_reference"

    def test_deity_source_type(self):
        result = deity_resolution("test", "MARS")
        assert result["deity"]["source_type"] == "scripture_s2"

    def test_deity_name(self):
        result = deity_resolution("test", "MARS")
        assert result["deity"]["name"] == "Skanda (K\\u0101rttikeya)" or result["deity"]["name"] == "Skanda (Kārttikeya)"

    def test_graha_remedy_has_claims(self):
        result = deity_resolution("test", "MARS")
        claims = result["graha_remedy"]["claims"]
        assert len(claims) == 9
        assert result["graha_remedy"]["source_type"] == "scripture_s3"

    def test_japa_claim_split_is_visible_in_output(self):
        """A decoded japa count must not be presented at the witnessed claim's confidence."""
        result = deity_resolution("test", "MARS")
        japa = {
            c["claim_id"]: c["confidence"]
            for c in result["graha_remedy"]["claims"]
            if c["claim_id"].startswith("BPHS_84_JAPA")
        }
        assert japa["BPHS_84_JAPA_WITNESSED"] == "claim_verified"
        assert japa["BPHS_84_JAPA_CIPHER_DECODED"] == "locator_verified"
        assert japa["BPHS_84_JAPA_UNRESOLVED_DECODE"] == "locator_verified"

    def test_s5_not_available(self):
        result = deity_resolution("test", "MARS")
        assert result["deity_specific_worship"]["available"] is False
        assert result["deity_specific_worship"]["source_type"] == "none"

    def test_type_b_not_available(self):
        result = deity_resolution("test", "MARS")
        assert result["type_b_bridge"]["available"] is False
        assert result["type_b_bridge"]["claim_id"] is None

    def test_summary_contains_key_info(self):
        result = deity_resolution("Mars mahadasha active", "MARS")
        assert "Mars mahadasha active" in result["summary"]
        assert "Skanda" in result["summary"]
        assert "No verified deity-specific worship procedure" in result["summary"]

    def test_all_grahas(self):
        for g in ["SUN", "MOON", "MARS", "MERCURY", "JUPITER", "VENUS", "SATURN", "RAHU", "KETU"]:
            result = deity_resolution("test", g)
            assert result["deity"]["source_type"] == "scripture_s2"
            assert result["resolution_type"] == "derived_deity_reference"

    def test_chart_trigger_preserved(self):
        result = deity_resolution("Mars in 12th house", "MARS")
        assert result["chart_trigger"] == "Mars in 12th house"

    def test_source_types_present(self):
        result = deity_resolution("test", "MARS")
        stp = result["source_types_present"]
        assert stp["scripture_s2"] is True
        assert stp["scripture_s3"] is True
        assert stp["scripture_s5"] is False
        assert stp["scripture_s6"] is True


class TestDeityResolutionAPI:
    def test_get_single(self):
        from vedic_astrology.web.app import app
        c = app.test_client()
        r = c.get("/api/deity-resolution?graha_id=MARS&chart_trigger=Mars+mahadasha")
        assert r.status_code == 200
        d = r.get_json()
        assert d["status"] == "success"
        assert d["resolution"]["active_graha"] == "MARS"
        assert d["resolution"]["deity"]["source_type"] == "scripture_s2"

    def test_post(self):
        from vedic_astrology.web.app import app
        c = app.test_client()
        r = c.post("/api/deity-resolution", json={"graha_id": "SATURN", "chart_trigger": "Saturn in 10th"})
        assert r.status_code == 200
        d = r.get_json()
        assert d["resolution"]["deity"]["name"] == "Yama"

    def test_missing_graha(self):
        from vedic_astrology.web.app import app
        c = app.test_client()
        r = c.get("/api/deity-resolution")
        assert r.status_code == 400

    def test_unknown_graha(self):
        from vedic_astrology.web.app import app
        c = app.test_client()
        r = c.get("/api/deity-resolution?graha_id=PLUTO")
        assert r.status_code == 400
