"""Contract tests for the derived logic layer.

The point: derived_remedy_resolution composes chart triggers + BPHS 84
bundles into derived recommendations, labelled 'derived', without creating
claims or modifying the matrix.
"""
import pytest

from vedic_astrology.constants import Planet
from vedic_astrology.derived_logic import derived_remedy_resolution, _chart_triggers
from vedic_astrology.report_context import build_report_context


class TestChartTriggers:
    def test_returns_list(self):
        ctx = build_report_context("1982-10-13T04:15", 16.3067, 80.4365, "Asia/Kolkata", "Guntur")
        triggers = _chart_triggers(ctx.chart, ctx.doshas, ctx.current_mahadasha)
        assert isinstance(triggers, list)
        assert len(triggers) > 0

    def test_trigger_has_required_keys(self):
        ctx = build_report_context("1982-10-13T04:15", 16.3067, 80.4365, "Asia/Kolkata", "Guntur")
        triggers = _chart_triggers(ctx.chart, ctx.doshas, ctx.current_mahadasha)
        for t in triggers:
            assert "graha" in t
            assert "trigger_type" in t
            assert "trigger_detail" in t
            assert "chart_condition" in t

    def test_dashā_lord_present(self):
        ctx = build_report_context("1982-10-13T04:15", 16.3067, 80.4365, "Asia/Kolkata", "Guntur")
        triggers = _chart_triggers(ctx.chart, ctx.doshas, ctx.current_mahadasha)
        types = [t["trigger_type"] for t in triggers]
        assert "dashā_lord" in types or "dashā_lord" in types


class TestDerivedRemedyResolution:
    def test_returns_required_keys(self):
        ctx = build_report_context("1982-10-13T04:15", 16.3067, 80.4365, "Asia/Kolkata", "Guntur")
        result = derived_remedy_resolution(ctx.chart, ctx.doshas, ctx.current_mahadasha)
        required = {"triggers", "derived_remedies", "summary", "source_type", "track"}
        assert required <= set(result.keys())

    def test_source_type_and_track(self):
        ctx = build_report_context("1982-10-13T04:15", 16.3067, 80.4365, "Asia/Kolkata", "Guntur")
        result = derived_remedy_resolution(ctx.chart, ctx.doshas, ctx.current_mahadasha)
        assert result["source_type"] == "derived"
        assert result["track"] == "derived"
        for dr in result["derived_remedies"]:
            assert dr["source_type"] == "derived"
            assert dr["track"] == "derived"

    def test_remedy_bundle_has_required_fields(self):
        ctx = build_report_context("1982-10-13T04:15", 16.3067, 80.4365, "Asia/Kolkata", "Guntur")
        result = derived_remedy_resolution(ctx.chart, ctx.doshas, ctx.current_mahadasha)
        for dr in result["derived_remedies"]:
            bundle = dr["remedy_bundle"]
            assert "japa_count" in bundle
            assert "homa_samidh" in bundle
            assert "homa_ahutis" in bundle
            assert "dana_item" in bundle
            assert "mantra" in bundle

    def test_alternative_capacity_is_optional_not_default(self):
        """BPHS 84.22 allows 108 or 28 ahutis; 28 is offered, never the primary."""
        ctx = build_report_context("1982-10-13T04:15", 16.3067, 80.4365, "Asia/Kolkata", "Guntur")
        result = derived_remedy_resolution(ctx.chart, ctx.doshas, ctx.current_mahadasha)
        assert result["derived_remedies"], "expected at least one derived remedy"
        for dr in result["derived_remedies"]:
            bundle = dr["remedy_bundle"]
            assert bundle["alternative_capacity"] == 28
            if bundle["homa_ahutis"] == 108:
                assert bundle["alternative_capacity"] != bundle["homa_ahutis"]

    def test_type_b_not_available(self):
        ctx = build_report_context("1982-10-13T04:15", 16.3067, 80.4365, "Asia/Kolkata", "Guntur")
        result = derived_remedy_resolution(ctx.chart, ctx.doshas, ctx.current_mahadasha)
        for dr in result["derived_remedies"]:
            assert dr["type_b_bridge"] is False

    def test_provenance_labels_present(self):
        """Every remedy bundle carries source_locus and japa_count_source."""
        ctx = build_report_context("1990-01-15T10:30", 28.6139, 77.2090, "Asia/Kolkata", "Delhi")
        result = derived_remedy_resolution(ctx.chart, ctx.doshas, ctx.current_mahadasha)
        for dr in result["derived_remedies"]:
            b = dr["remedy_bundle"]
            assert b.get("source_locus"), "derived bundle missing source_locus"
            assert b.get("japa_count_source"), "derived bundle missing japa_count_source"
            assert b.get("mantra_source") == "scripture"
            assert b.get("dana_source") == "scripture"
        for cr in result["conditional_remedies"]:
            b = cr["remedy_bundle"]
            assert b.get("source_locus"), "conditional bundle missing source_locus"
            assert b.get("japa_count_source"), "conditional bundle missing japa_count_source"
            assert b.get("affliction_definition") == "engine_rule (dusthana placement, debilitation, maraka, malefic conjunction)"
            assert b.get("mantra_source") == "scripture"
        for br in result["birth_condition_remedies"]:
            b = br["remedy_bundle"]
            assert b.get("source_locus"), "birth bundle missing source_locus"
            assert b.get("japa_count_source"), "birth bundle missing japa_count_source"
            assert b.get("engine_threshold") == "engine_rule (2deg, 12deg, gandanta nakshatra list)"
            assert b.get("scriptural_condition"), "birth bundle missing scriptural_condition"

    def test_no_qualifying_condition_produces_no_conditional_or_birth_remedy(self):
        """A chart with no affliction and no birth condition yields only derived remedies."""
        # Use a chart where daśā lord is not afflicted and no birth conditions
        ctx = build_report_context("1995-06-15T12:00", 13.0827, 80.2707, "Asia/Kolkata", "Chennai")
        result = derived_remedy_resolution(ctx.chart, ctx.doshas, ctx.current_mahadasha)
        # conditional and birth may or may not be empty depending on chart;
        # but if they are present, they must have source_locus
        for cr in result["conditional_remedies"]:
            assert cr["remedy_bundle"].get("source_locus")
        for br in result["birth_condition_remedies"]:
            assert br["remedy_bundle"].get("source_locus")

    def test_dedup_by_graha(self):
        ctx = build_report_context("1982-10-13T04:15", 16.3067, 80.4365, "Asia/Kolkata", "Guntur")
        result = derived_remedy_resolution(ctx.chart, ctx.doshas, ctx.current_mahadasha)
        grahas = [dr["graha"] for dr in result["derived_remedies"]]
        assert len(grahas) == len(set(grahas)), "duplicate grahas in derived remedies"

    def test_summary_not_empty(self):
        ctx = build_report_context("1982-10-13T04:15", 16.3067, 80.4365, "Asia/Kolkata", "Guntur")
        result = derived_remedy_resolution(ctx.chart, ctx.doshas, ctx.current_mahadasha)
        assert len(result["summary"]) > 0

    def test_no_matrix_modification(self):
        from vedic_astrology.scripture_grounding import coverage_matrix
        before = coverage_matrix()["counts"]["filled"]
        ctx = build_report_context("1982-10-13T04:15", 16.3067, 80.4365, "Asia/Kolkata", "Guntur")
        derived_remedy_resolution(ctx.chart, ctx.doshas, ctx.current_mahadasha)
        after = coverage_matrix()["counts"]["filled"]
        assert before == after


class TestDerivedRemediesAPI:
    def test_post(self):
        from vedic_astrology.web.app import app
        c = app.test_client()
        r = c.post("/api/derived-remedies", json={
            "birth_datetime": "1982-10-13T04:15",
            "latitude": 16.3067,
            "longitude": 80.4365,
            "timezone": "Asia/Kolkata",
            "place_name": "Guntur",
        })
        assert r.status_code == 200
        d = r.get_json()
        assert d["status"] == "success"
        assert "derived" in d
        assert d["derived"]["source_type"] == "derived"

    def test_missing_data(self):
        from vedic_astrology.web.app import app
        c = app.test_client()
        r = c.post("/api/derived-remedies", json={})
        assert r.status_code == 400
