"""
Tests for the Birth Facts Projection Layer (SPEC 8 Phase 1M)
=============================================================
Covers: tithi/karana/yoga projection, nakshatra/pada normalization, gandanta
(3 junctions + boundaries), abhukta-mula conservatism, sankranti (multiple
ingresses), cross-engine consistency, timezone, and provenance.

Run: py -m pytest test_birth_facts.py -q
"""

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest

from vedic_astrology.astronomical import Location
from vedic_astrology.birth_facts import (
    BirthFacts,
    build_birth_facts,
    compute_abhukta_mula,
    compute_gandanta,
    compute_sankranti,
    compute_tithi_part,
)
from vedic_astrology.constants import Nakshatra, Rashi
from vedic_astrology.panchanga_engine import (
    KaranaInfo,
    PanchangaEngine,
    TithiInfo,
    YogaInfo,
)

IST = ZoneInfo("Asia/Kolkata")
BENGALURU = Location(latitude=12.9716, longitude=77.5946, timezone="Asia/Kolkata")


@pytest.fixture(scope="module")
def birth_facts():
    dt = datetime(2026, 9, 19, 6, 8, tzinfo=IST)
    return build_birth_facts(dt, BENGALURU)


# ===========================================================================
# A. Birth Tithi
# ===========================================================================

def test_birth_tithi(birth_facts):
    assert birth_facts.tithi.number == 8
    assert birth_facts.tithi.paksha == "Shukla"
    assert birth_facts.tithi.name == "Shukla Ashtami"
    assert birth_facts.tithi.start_utc < birth_facts.tithi.end_utc


# ===========================================================================
# B/C. Birth Karana / Yoga
# ===========================================================================

def test_birth_karana(birth_facts):
    assert isinstance(birth_facts.karana, KaranaInfo)
    assert birth_facts.karana.name == "Bava"


def test_birth_yoga(birth_facts):
    assert isinstance(birth_facts.yoga, YogaInfo)
    assert birth_facts.yoga.name == "Ayushmana"


# ===========================================================================
# D. Nakshatra / Pada (normalized)
# ===========================================================================

def test_birth_nakshatra_pada(birth_facts):
    assert birth_facts.nakshatra is Nakshatra.MULA
    assert birth_facts.pada == 2


# ===========================================================================
# E. Gandanta (3 junctions, exact longitudes)
# ===========================================================================

def test_gandanta_cancer_leo():
    s = compute_gandanta(120.0)
    assert s.is_gandanta is True
    assert s.junction == "cancer_leo"


def test_gandanta_scorpio_sagittarius():
    s = compute_gandanta(240.0)
    assert s.is_gandanta is True
    assert s.junction == "scorpio_sagittarius"


def test_gandanta_pisces_aries_wrap():
    # 359° is near the 360° junction (wraps to Aries).
    assert compute_gandanta(359.0).is_gandanta is True
    assert compute_gandanta(359.0).junction == "pisces_aries"
    assert compute_gandanta(1.0).is_gandanta is True
    assert compute_gandanta(1.0).junction == "pisces_aries"


def test_gandanta_outside():
    assert compute_gandanta(45.0).is_gandanta is False
    assert compute_gandanta(45.0).junction is None


def test_gandanta_boundaries():
    half = 10.0 / 3.0
    # At the boundary (inclusive) -> gandanta.
    assert compute_gandanta(120.0 - half).is_gandanta is True
    assert compute_gandanta(120.0 + half).is_gandanta is True
    # Just outside -> not gandanta.
    assert compute_gandanta(120.0 - half - 0.5).is_gandanta is False
    assert compute_gandanta(120.0 + half + 0.5).is_gandanta is False


def test_gandanta_boundaries_are_explicit():
    s = compute_gandanta(120.0)
    assert s.boundary_start == pytest.approx(120.0 - 10.0 / 3.0)
    assert s.boundary_end == pytest.approx(120.0 + 10.0 / 3.0)


# ===========================================================================
# F. Abhukta Mula (conservative — unknown)
# ===========================================================================

def test_abhukta_mula_is_unknown_not_inferred():
    s = compute_abhukta_mula(Nakshatra.MULA, 1)
    assert s.status == "unknown"
    assert s.nakshatra_is_mula is True
    assert s.pada == 1
    # It must NOT be silently promoted to a boolean "true".
    assert s.status != "true"


def test_abhukta_mula_non_mula():
    s = compute_abhukta_mula(Nakshatra.ASHWINI, 1)
    assert s.status == "unknown"
    assert s.nakshatra_is_mula is False


# ===========================================================================
# G. Sankranti (multiple ingresses)
# ===========================================================================

def test_sankranti_zero():
    s = compute_sankranti(0.0)
    assert s.is_sankranti is True
    assert s.ingress_longitude == 0.0
    assert s.ingress_sign is Rashi.ARIES


def test_sankranti_multiple_ingresses():
    assert compute_sankranti(30.0).ingress_longitude == 30.0
    assert compute_sankranti(30.0).ingress_sign is Rashi.TAURUS
    assert compute_sankranti(90.0).ingress_sign is Rashi.CANCER
    assert compute_sankranti(180.0).ingress_sign is Rashi.LIBRA
    assert compute_sankranti(270.0).ingress_sign is Rashi.CAPRICORN


def test_sankranti_before_at_after():
    # Just before 30° ingress.
    assert compute_sankranti(29.0).is_sankranti is False
    # Exactly at 30°.
    assert compute_sankranti(30.0).is_sankranti is True
    # Just after (within tolerance).
    assert compute_sankranti(30.3).is_sankranti is True
    # Far after.
    assert compute_sankranti(31.0).is_sankranti is False


# ===========================================================================
# Cross-engine consistency (mandatory)
# ===========================================================================

def test_birth_facts_equal_panchanga_engine(birth_facts):
    dt = datetime(2026, 9, 19, 6, 8, tzinfo=IST)
    p = PanchangaEngine().calculate(dt, BENGALURU)
    assert birth_facts.tithi == p.tithi
    assert birth_facts.karana == p.karana
    assert birth_facts.yoga == p.yoga


# ===========================================================================
# Timezone invariance
# ===========================================================================

def test_timezone_invariance():
    instant = datetime(2026, 9, 19, 0, 38, tzinfo=timezone.utc)  # 06:08 IST
    results = {}
    for tz in ["Asia/Kolkata", "UTC", "America/New_York", "Europe/London", "Asia/Singapore"]:
        loc = Location(12.9716, 77.5946, tz)
        bf = build_birth_facts(instant, loc)
        results[tz] = (bf.tithi.number, bf.karana.number, bf.yoga.number,
                       bf.nakshatra, bf.pada)
    ref = results["Asia/Kolkata"]
    for tz, val in results.items():
        assert val == ref, f"{tz} differs"


def test_naive_datetime_raises():
    with pytest.raises(ValueError):
        build_birth_facts(datetime(2026, 9, 19, 6, 8), BENGALURU)


# ===========================================================================
# Provenance
# ===========================================================================

def test_provenance_sources(birth_facts):
    assert "Moon" in birth_facts.gandanta.source and "junction" in birth_facts.gandanta.source
    assert "Sun" in birth_facts.sankranti.source and "ingress" in birth_facts.sankranti.source
    assert "not established" in birth_facts.abhukta_mula.source


def test_tithi_karana_yoga_are_panchanga_dataclasses(birth_facts):
    assert isinstance(birth_facts.tithi, TithiInfo)
    assert isinstance(birth_facts.karana, KaranaInfo)
    assert isinstance(birth_facts.yoga, YogaInfo)


# ===========================================================================
# Structure / regression
# ===========================================================================

def test_birth_facts_structure(birth_facts):
    assert isinstance(birth_facts, BirthFacts)
    assert birth_facts.datetime_utc.tzinfo is not None
    assert birth_facts.location is BENGALURU
    # Eclipse is deferred: no eclipse field exists.
    assert not hasattr(birth_facts, "eclipse")
    assert not hasattr(birth_facts, "birth_eclipse")


# ===========================================================================
# Tithi part (Phase 1M2)
# ===========================================================================

def test_tithi_part_six_parts():
    start = datetime(2026, 1, 1, 0, 0, tzinfo=timezone.utc)
    end = start + timedelta(seconds=600)  # 6 parts of 100s
    assert compute_tithi_part(start, start, end) == 1                       # 0%
    assert compute_tithi_part(start + timedelta(seconds=100), start, end) == 2  # 16.67%
    assert compute_tithi_part(start + timedelta(seconds=200), start, end) == 3  # 33.33%
    assert compute_tithi_part(start + timedelta(seconds=300), start, end) == 4  # 50%
    assert compute_tithi_part(start + timedelta(seconds=400), start, end) == 5  # 66.67%
    assert compute_tithi_part(start + timedelta(seconds=500), start, end) == 6  # 83.33%


def test_tithi_part_boundaries():
    start = datetime(2026, 1, 1, 0, 0, tzinfo=timezone.utc)
    end = start + timedelta(seconds=600)
    assert compute_tithi_part(start, start, end) == 1  # exact start
    assert compute_tithi_part(end, start, end) == 6    # exact end -> 6, not 7
    assert compute_tithi_part(end - timedelta(seconds=1), start, end) == 6


def test_tithi_part_variable_duration():
    start = datetime(2026, 1, 1, 0, 0, tzinfo=timezone.utc)
    short = start + timedelta(seconds=600)
    assert compute_tithi_part(start + timedelta(seconds=150), start, short) == 2
    long = start + timedelta(seconds=86400)  # a full day
    assert compute_tithi_part(start + timedelta(seconds=86400 // 6), start, long) == 2
    assert compute_tithi_part(start + timedelta(seconds=86400 // 2), start, long) == 4


def test_tithi_part_is_generic_across_tithis():
    # Shukla Ashtami (tithi 8)
    bf1 = build_birth_facts(datetime(2026, 9, 19, 6, 8, tzinfo=IST), BENGALURU)
    assert bf1.tithi.number == 8
    assert 1 <= bf1.tithi_part <= 6
    # Krishna Chaturdashi (tithi 29)
    bf2 = build_birth_facts(datetime(2026, 12, 7, 6, 0, tzinfo=IST), BENGALURU)
    assert bf2.tithi.number == 29
    assert 1 <= bf2.tithi_part <= 6


def test_tithi_part_timezone_invariant():
    instant = datetime(2026, 9, 19, 0, 38, tzinfo=timezone.utc)
    parts = {
        tz: build_birth_facts(instant, Location(12.9716, 77.5946, tz)).tithi_part
        for tz in ["Asia/Kolkata", "UTC", "America/New_York", "Europe/London", "Asia/Singapore"]
    }
    assert len(set(parts.values())) == 1
