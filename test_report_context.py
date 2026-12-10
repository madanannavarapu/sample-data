"""
SPEC 8 Phase 3 P1 tests: shared ReportContext builder
======================================================
Verifies deterministic construction for 15-Jan-1990 10:30 Delhi, proves
each shared engine is constructed exactly once (wrapped-class call
counts), proves current dasha/yoga/dosha values are reused engine
outputs, and proves invalid input plus engine failure stay explicit.

Run: py -m pytest test_report_context.py -q
"""

from unittest.mock import patch

import pytest

from vedic_astrology.charts import BirthChart
from vedic_astrology.constants import Planet
from vedic_astrology.dasha import AntardashaPeriod, DashaPeriod, VimshottariDasha
from vedic_astrology.doshas import DoshaDetector, DoshaResult
from vedic_astrology.nakshatras import NakshatraCalculator
from vedic_astrology.report_context import build_report_context
from vedic_astrology.yogas import YogaDetector, YogaResult

_BIRTH = {
    "birth_datetime": "1990-01-15T10:30",
    "latitude": 28.6139,
    "longitude": 77.2090,
    "timezone": "Asia/Kolkata",
}

_ENGINE_CLASSES = (
    "vedic_astrology.report_context.BirthChart",
    "vedic_astrology.report_context.VimshottariDasha",
    "vedic_astrology.report_context.NakshatraCalculator",
    "vedic_astrology.report_context.YogaDetector",
    "vedic_astrology.report_context.DoshaDetector",
)


def test_01_valid_construction_holds_shared_components():
    """Deterministic Delhi input yields every shared component."""
    ctx = build_report_context(**_BIRTH)
    assert ctx.input.latitude == 28.6139
    assert ctx.input.timezone == "Asia/Kolkata"
    assert ctx.input.place_name == "Unknown"
    assert len(ctx.mahadashas) == 9
    assert all(isinstance(md, DashaPeriod) for md in ctx.mahadashas)
    assert ctx.moon_nakshatra.name is not None
    assert all(isinstance(y, YogaResult) and y.name for y in ctx.yogas)
    assert all(isinstance(d, DoshaResult) and d.name for d in ctx.doshas)
    assert ctx.meta["ayanamsa"] == "lahiri"


def test_02_each_engine_constructed_once():
    """Wrapped-class call counts prove the builder instantiates every
    shared engine exactly once (no duplicate calculation inside P1)."""
    classes = [BirthChart, VimshottariDasha, NakshatraCalculator, YogaDetector, DoshaDetector]
    with (
        patch(_ENGINE_CLASSES[0], wraps=classes[0]) as m_chart,
        patch(_ENGINE_CLASSES[1], wraps=classes[1]) as m_dasha,
        patch(_ENGINE_CLASSES[2], wraps=classes[2]) as m_nak,
        patch(_ENGINE_CLASSES[3], wraps=classes[3]) as m_yoga,
        patch(_ENGINE_CLASSES[4], wraps=classes[4]) as m_dosha,
    ):
        build_report_context(**_BIRTH)
    assert m_chart.call_count == 1
    assert m_dasha.call_count == 1
    assert m_nak.call_count == 1
    assert m_yoga.call_count == 1
    assert m_dosha.call_count == 1


def test_03_current_dasha_reuses_engine_output():
    """Current MD is a member of the engine's mahadasha list (not a second
    implementation); the AD window sits inside the MD window."""
    ctx = build_report_context(**_BIRTH)
    assert ctx.current_mahadasha is not None
    assert any(ctx.current_mahadasha is md for md in ctx.mahadashas)
    if ctx.current_antardasha is not None:
        ad = ctx.current_antardasha
        assert isinstance(ad, AntardashaPeriod)
        assert ctx.current_mahadasha.start_date <= ad.start_date <= ad.end_date <= ctx.current_mahadasha.end_date


def test_04_yoga_and_dosha_reuse_detectors():
    """Context yogas/doshas match fresh detector runs on the same chart."""
    ctx = build_report_context(**_BIRTH)
    assert [y.name for y in ctx.yogas] == [
        y.name for y in YogaDetector().detect_all_yogas(ctx.chart)
    ]
    assert [d.name for d in ctx.doshas] == [
        d.name for d in DoshaDetector().detect_all_doshas(
            ctx.chart,
            saturn_sign=ctx.chart.planet_positions[Planet.SATURN].sign,
        )
    ]


def test_05_invalid_input_rejected_clearly():
    """Bad datetime, zone, and coordinates raise ValueError (input errors,
    distinct from engine failures)."""
    with pytest.raises(ValueError):
        build_report_context("15-01-1990", 28.6139, 77.2090, "Asia/Kolkata")
    with pytest.raises(ValueError):
        build_report_context("1990-01-15T10:30", 28.6139, 77.2090, "Mars/Olympus")
    with pytest.raises(ValueError):
        build_report_context("1990-01-15T10:30", 28.6139, 77.2090, "")
    with pytest.raises(ValueError):
        build_report_context("1990-01-15T10:30", 999.0, 77.2090, "Asia/Kolkata")
    with pytest.raises(ValueError):
        build_report_context("1990-01-15T10:30", 28.6139, "east", "Asia/Kolkata")


def test_06_engine_failure_stays_explicit():
    """A downstream engine raising must propagate, never become a valid
    empty context."""
    with patch(
        "vedic_astrology.report_context.YogaDetector", side_effect=RuntimeError("boom")
    ):
        with pytest.raises(RuntimeError):
            build_report_context(**_BIRTH)
