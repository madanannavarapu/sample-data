"""
Tests for Panchanga Context Projection + Vara Rule Boundary (SPEC 8 Phase 1E)
==============================================================================
Covers: context construction, projection fidelity (no recalculation), Vara
association-vs-instruction semantics, NO_VALIDATED_RULE behaviour, provenance
integrity, and the SPEC 5 safety boundary.

Run: py -m pytest test_panchanga_context.py -q
"""

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from vedic_astrology.astronomical import Location, Status
from vedic_astrology.panchanga_engine import PanchangaEngine
from vedic_astrology.muhurta_engine import MuhurtaEngine
from vedic_astrology.panchanga_context import (
    PanchangaContext,
    TemporalRuleResult,
    VaraRuleAdapter,
    EvidenceStatus,
    build_panchanga_context,
)


@pytest.fixture(scope="module")
def bengaluru():
    return Location(latitude=12.9716, longitude=77.5946, timezone="Asia/Kolkata")


@pytest.fixture(scope="module")
def ctx(bengaluru):
    dt = datetime(2026, 9, 19, 6, 8, tzinfo=ZoneInfo("Asia/Kolkata"))
    return build_panchanga_context(dt, bengaluru)


# ===========================================================================
# Context construction
# ===========================================================================

def test_context_builds_from_aware_datetime(ctx, bengaluru):
    assert isinstance(ctx, PanchangaContext)
    assert ctx.location == bengaluru
    assert ctx.datetime_utc.tzinfo is not None


def test_limbs_populated(ctx):
    assert ctx.vara.name == "Saturday"
    assert ctx.tithi.name == "Shukla Ashtami"
    assert ctx.nakshatra.name == "Mula"
    assert ctx.yoga.name == "Ayushmana"
    assert ctx.karana.name == "Bava"


def test_events_populated(ctx):
    assert ctx.sunrise.status is Status.AVAILABLE
    assert ctx.sunset.status is Status.AVAILABLE
    assert ctx.solar_transit.status is Status.AVAILABLE


def test_muhurta_windows_populated(ctx):
    assert ctx.rahu_kalam.status is Status.AVAILABLE
    assert ctx.yamaganda.status is Status.AVAILABLE
    assert ctx.gulika.status is Status.AVAILABLE
    assert ctx.abhijit.status is Status.AVAILABLE
    assert ctx.brahma_muhurta.status is Status.AVAILABLE


def test_naive_datetime_raises(bengaluru):
    with pytest.raises(ValueError):
        build_panchanga_context(datetime(2026, 9, 19, 6, 8), bengaluru)


def test_polar_events_stay_unavailable():
    svalbard = Location(latitude=78.22, longitude=15.63, timezone="Arctic/Longyearbyen")
    dt = datetime(2026, 12, 21, 12, 0, tzinfo=ZoneInfo("Arctic/Longyearbyen"))
    c = build_panchanga_context(dt, svalbard)
    assert c.sunrise.status is Status.UNAVAILABLE
    assert c.sunset.status is Status.UNAVAILABLE
    assert c.rahu_kalam.status is Status.UNAVAILABLE
    assert c.brahma_muhurta.status is Status.UNAVAILABLE
    # Limbs still compute (astronomical longitudes are location-independent).
    assert 1 <= c.tithi.number <= 30


# ===========================================================================
# Projection fidelity — context must exactly mirror the engines (no recalc)
# ===========================================================================

def test_projection_matches_panchanga_engine(ctx, bengaluru):
    dt = datetime(2026, 9, 19, 6, 8, tzinfo=ZoneInfo("Asia/Kolkata"))
    p = PanchangaEngine().calculate(dt, bengaluru)
    assert ctx.vara == p.vara
    assert ctx.tithi == p.tithi
    assert ctx.nakshatra == p.nakshatra
    assert ctx.yoga == p.yoga
    assert ctx.karana == p.karana
    assert ctx.sunrise == p.sunrise
    assert ctx.sunset == p.sunset
    assert ctx.solar_transit == p.solar_transit


def test_projection_matches_muhurta_engine(ctx, bengaluru):
    dt = datetime(2026, 9, 19, 6, 8, tzinfo=ZoneInfo("Asia/Kolkata"))
    m = MuhurtaEngine().calculate(dt, bengaluru)
    assert ctx.rahu_kalam == m.rahu_kalam
    assert ctx.yamaganda == m.yamaganda
    assert ctx.gulika == m.gulika
    assert ctx.abhijit == m.abhijit
    assert ctx.brahma_muhurta == m.brahma_muhurta


# ===========================================================================
# Vara semantics — association must NOT become an instruction
# ===========================================================================

def test_no_validated_vara_rule(ctx):
    result = VaraRuleAdapter().resolve_vara(ctx)
    assert isinstance(result, TemporalRuleResult)
    assert result.status == "NO_VALIDATED_RULE"


def test_association_not_converted_to_instruction(ctx):
    # Even though remedies.py has days=["Sunday"] (Sun <-> Sunday association),
    # the adapter must NOT emit "perform on Sunday" as a procedure instruction.
    result = VaraRuleAdapter().resolve_vara(ctx)
    assert result.instruction is None


def test_source_locator_not_fabricated(ctx):
    result = VaraRuleAdapter().resolve_vara(ctx)
    assert result.source_locator is None
    assert result.source is None


def test_evidence_status_explicit(ctx):
    result = VaraRuleAdapter().resolve_vara(ctx)
    assert result.evidence_status is EvidenceStatus.NONE


def test_fact_is_reported(ctx):
    result = VaraRuleAdapter().resolve_vara(ctx)
    assert result.fact == "vara=Saturday"


# ===========================================================================
# Safety boundary — context makes no eligibility decisions
# ===========================================================================

def test_context_has_no_eligibility_fields(ctx):
    # PanchangaContext must be pure calculation/provenance — no safety or
    # eligibility decisions (those belong to SPEC 5).
    for banned in ("feasibility", "applicable", "exclusion_reason", "priority",
                   "hard_stop", "relevance"):
        assert not hasattr(ctx, banned)


def test_adapter_emits_no_bypass_instruction(ctx):
    # The adapter returns no procedure instruction, so it cannot bypass any
    # SPEC 5 hard stop (there is nothing to override).
    result = VaraRuleAdapter().resolve_vara(ctx)
    assert result.instruction is None
    assert result.status == "NO_VALIDATED_RULE"


def test_deterministic(ctx):
    a = VaraRuleAdapter().resolve_vara(ctx)
    b = VaraRuleAdapter().resolve_vara(ctx)
    assert a == b
