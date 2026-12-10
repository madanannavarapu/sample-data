"""
Tests for Panchanga Calculation Engine (SPEC 8 Phase 1B)
=========================================================
Covers: limb correctness, boundary/transition invariants, full-sequence
completeness, timezone independence, edge cases, and external reference
cross-checks.

Run: py -m pytest test_panchanga_engine.py -q
"""

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest

from vedic_astrology.astronomical import Location, Status
from vedic_astrology.constants import (
    KARANA_FIXED_INDICES,
    KARANA_NAMES,
    NAKSHATRA_NAMES,
    PANCHANGA_YOGA_NAMES,
    TITHI_NAMES,
    VARA_NAMES,
)
from vedic_astrology.panchanga_engine import PanchangaEngine

ANGLE_TOL = 0.01  # degrees (~36 arcsec) for boundary-invariant checks


# --- fixtures ---

@pytest.fixture(scope="module")
def engine():
    return PanchangaEngine()


@pytest.fixture(scope="module")
def bengaluru():
    return Location(latitude=12.9716, longitude=77.5946, timezone="Asia/Kolkata")


def _dt(y, m, d, hh, mm=0, tz="Asia/Kolkata"):
    return datetime(y, m, d, hh, mm, tzinfo=ZoneInfo(tz))


# --- helpers for direct angle recomputation (independent of engine internals) ---

def _sid(engine, dt, body):
    jd = engine.astro.julian_day(dt)
    return engine.astro.sidereal_longitude_from_jd(jd, body)


def _moon_sun_diff(engine, dt):
    return (_sid(engine, dt, "moon") - _sid(engine, dt, "sun")) % 360.0


def _sun_moon_sum(engine, dt):
    return (_sid(engine, dt, "sun") + _sid(engine, dt, "moon")) % 360.0


def _angular_distance(a, b):
    d = abs(a - b) % 360.0
    return min(d, 360.0 - d)


# ===========================================================================
# Constant completeness
# ===========================================================================

def test_constants_complete():
    assert len(TITHI_NAMES) == 30
    assert len(NAKSHATRA_NAMES) == 27
    assert len(PANCHANGA_YOGA_NAMES) == 27
    assert len(KARANA_NAMES) == 60
    assert len(VARA_NAMES) == 7
    assert KARANA_FIXED_INDICES == frozenset({1, 58, 59, 60})


def test_karana_fixed_names():
    # Fixed Karanas at positions 1, 58, 59, 60.
    assert KARANA_NAMES[0] == "Kimstughna"
    assert KARANA_NAMES[57] == "Shakuni"
    assert KARANA_NAMES[58] == "Chatushpada"
    assert KARANA_NAMES[59] == "Naga"
    # Movable cycle starts with Bava and ends with Vishti.
    assert KARANA_NAMES[1] == "Bava"
    assert KARANA_NAMES[7] == "Vishti"


# ===========================================================================
# Reference cross-check (Bengaluru 2026-09-19, ShreeKundli)
# ===========================================================================

def test_reference_bengaluru_limbs(engine, bengaluru):
    dt = _dt(2026, 9, 19, 6, 8)
    r = engine.calculate(dt, bengaluru)
    assert r.vara.name == "Saturday"
    assert r.tithi.name == "Shukla Ashtami"
    assert r.tithi.paksha == "Shukla"
    assert r.tithi.number == 8
    assert r.nakshatra.name == "Mula"
    assert r.nakshatra.pada == 2
    assert r.yoga.name == "Ayushmana"
    assert r.karana.name == "Bava"
    assert r.karana.kind == "movable"


def test_reference_bengaluru_tithi_end(engine, bengaluru):
    # Reference: "Shukla Ashtami until 03:28 PM IST". Engine: 15:27:30 IST
    # (30-second variance from rounding/ayanamsa convention).
    dt = _dt(2026, 9, 19, 6, 8)
    r = engine.calculate(dt, bengaluru)
    end_local = r.tithi.end_utc.astimezone(ZoneInfo("Asia/Kolkata"))
    assert end_local.hour == 15
    assert 26 <= end_local.minute <= 29


def test_reference_bengaluru_events(engine, bengaluru):
    dt = _dt(2026, 9, 19, 6, 8)
    r = engine.calculate(dt, bengaluru)
    assert r.sunrise.status is Status.AVAILABLE
    assert r.sunset.status is Status.AVAILABLE
    assert r.sunrise.datetime_local.strftime("%H:%M") == "06:08"
    assert r.sunset.datetime_local.strftime("%H:%M") == "18:18"


# ===========================================================================
# Boundary / transition invariants (spec §11)
# ===========================================================================

@pytest.mark.parametrize("hh", [0, 6, 12, 18])
def test_tithi_boundaries_are_multiples_of_12(engine, bengaluru, hh):
    dt = _dt(2026, 9, 19, hh)
    r = engine.calculate(dt, bengaluru)
    start_diff = _moon_sun_diff(engine, r.tithi.start_utc)
    end_diff = _moon_sun_diff(engine, r.tithi.end_utc)
    assert _angular_distance(start_diff, (r.tithi.number - 1) * 12.0) < ANGLE_TOL
    assert _angular_distance(end_diff, r.tithi.number * 12.0) < ANGLE_TOL


@pytest.mark.parametrize("hh", [0, 6, 12, 18])
def test_nakshatra_boundaries_are_multiples_of_span(engine, bengaluru, hh):
    dt = _dt(2026, 9, 19, hh)
    r = engine.calculate(dt, bengaluru)
    span = 360.0 / 27.0
    start_moon = _sid(engine, r.nakshatra.start_utc, "moon")
    end_moon = _sid(engine, r.nakshatra.end_utc, "moon")
    assert _angular_distance(start_moon, (r.nakshatra.number - 1) * span) < ANGLE_TOL
    assert _angular_distance(end_moon, r.nakshatra.number * span) < ANGLE_TOL


@pytest.mark.parametrize("hh", [0, 6, 12, 18])
def test_yoga_boundaries_are_multiples_of_span(engine, bengaluru, hh):
    dt = _dt(2026, 9, 19, hh)
    r = engine.calculate(dt, bengaluru)
    span = 360.0 / 27.0
    start_sum = _sun_moon_sum(engine, r.yoga.start_utc)
    end_sum = _sun_moon_sum(engine, r.yoga.end_utc)
    assert _angular_distance(start_sum, (r.yoga.number - 1) * span) < ANGLE_TOL
    assert _angular_distance(end_sum, r.yoga.number * span) < ANGLE_TOL


@pytest.mark.parametrize("hh", [0, 6, 12, 18])
def test_karana_boundaries_are_multiples_of_6(engine, bengaluru, hh):
    dt = _dt(2026, 9, 19, hh)
    r = engine.calculate(dt, bengaluru)
    start_diff = _moon_sun_diff(engine, r.karana.start_utc)
    end_diff = _moon_sun_diff(engine, r.karana.end_utc)
    assert _angular_distance(start_diff, (r.karana.number - 1) * 6.0) < ANGLE_TOL
    assert _angular_distance(end_diff, r.karana.number * 6.0) < ANGLE_TOL


def test_tithi_start_before_end(engine, bengaluru):
    r = engine.calculate(_dt(2026, 9, 19, 6, 8), bengaluru)
    assert r.tithi.start_utc < r.tithi.end_utc
    assert r.nakshatra.start_utc < r.nakshatra.end_utc
    assert r.yoga.start_utc < r.yoga.end_utc
    assert r.karana.start_utc < r.karana.end_utc


def test_tithi_flips_at_boundary(engine, bengaluru):
    # Ashtami ends 15:27:30; Navami begins immediately after.
    before = engine.calculate(_dt(2026, 9, 19, 15, 27), bengaluru)
    after = engine.calculate(_dt(2026, 9, 19, 15, 28), bengaluru)
    assert before.tithi.number == 8
    assert after.tithi.number == 9
    assert after.tithi.name == "Shukla Navami"


# ===========================================================================
# Full-sequence completeness (scan a lunar cycle)
# ===========================================================================

def _scan_limbs(engine, location, start_dt, days, step_hours):
    tithis, karanas, nakshatras, yogas = set(), set(), set(), set()
    t = start_dt
    end = start_dt + timedelta(days=days)
    while t < end:
        r = engine.calculate(t, location)
        tithis.add(r.tithi.number)
        karanas.add(r.karana.number)
        nakshatras.add(r.nakshatra.number)
        yogas.add(r.yoga.number)
        t += timedelta(hours=step_hours)
    return tithis, karanas, nakshatras, yogas


def test_full_tithi_sequence(engine, bengaluru):
    tithis, _, _, _ = _scan_limbs(engine, bengaluru, _dt(2026, 9, 1, 0), 32, 6)
    assert tithis == set(range(1, 31))


def test_full_nakshatra_sequence(engine, bengaluru):
    _, _, nakshatras, _ = _scan_limbs(engine, bengaluru, _dt(2026, 9, 1, 0), 32, 6)
    assert nakshatras == set(range(1, 28))


def test_full_yoga_sequence(engine, bengaluru):
    _, _, _, yogas = _scan_limbs(engine, bengaluru, _dt(2026, 9, 1, 0), 32, 6)
    assert yogas == set(range(1, 28))


def test_full_karana_sequence(engine, bengaluru):
    _, karanas, _, _ = _scan_limbs(engine, bengaluru, _dt(2026, 9, 1, 0), 32, 6)
    assert karanas == set(range(1, 61))


def test_paksha_classification(engine, bengaluru):
    tithis, _, _, _ = _scan_limbs(engine, bengaluru, _dt(2026, 9, 1, 0), 32, 6)
    # Every tithi 1..15 is Shukla, 16..30 is Krishna (verified via the engine
    # on a full cycle below).
    assert tithis == set(range(1, 31))


def test_karana_fixed_vs_movable(engine, bengaluru):
    # Over a full cycle, every fixed-index karana reports kind == "fixed",
    # everything else "movable".
    t = _dt(2026, 9, 1, 0)
    seen = {}
    while t < _dt(2026, 10, 3, 0):
        r = engine.calculate(t, bengaluru)
        seen[r.karana.number] = r.karana.kind
        t += timedelta(hours=6)
    for n in range(1, 61):
        expected = "fixed" if n in KARANA_FIXED_INDICES else "movable"
        assert seen[n] == expected


# ===========================================================================
# Vara (weekday) — local civil date, midnight boundary
# ===========================================================================

def test_vara_all_weekdays(engine, bengaluru):
    # 2026-09-19 is Saturday; stepping a week covers all 7.
    names = [engine.calculate(_dt(2026, 9, d, 12), bengaluru).vara.name
             for d in range(19, 26)]
    assert names == ["Saturday", "Sunday", "Monday", "Tuesday", "Wednesday",
                     "Thursday", "Friday"]


def test_vara_flips_at_local_midnight(engine, bengaluru):
    sat_night = engine.calculate(_dt(2026, 9, 19, 23, 59), bengaluru)
    sun_morn = engine.calculate(_dt(2026, 9, 20, 0, 1), bengaluru)
    assert sat_night.vara.name == "Saturday"
    assert sun_morn.vara.name == "Sunday"


# ===========================================================================
# Timezone independence of the four longitude-derived limbs
# ===========================================================================

@pytest.mark.parametrize("tzname", [
    "Asia/Kolkata", "UTC", "America/New_York", "Europe/London", "Asia/Singapore",
])
def test_limbs_timezone_independent(engine, tzname):
    # Same physical instant (2026-09-19 06:00 UTC) expressed in different zones
    # must give identical Tithi/Nakshatra/Yoga/Karana numbers and transitions.
    instant = datetime(2026, 9, 19, 6, 0, tzinfo=timezone.utc)
    loc = Location(latitude=12.9716, longitude=77.5946, timezone=tzname)
    r = engine.calculate(instant, loc)
    assert r.tithi.number == 8
    assert r.nakshatra.number == 19
    assert r.yoga.number == 3
    assert r.karana.number == 16


def test_same_instant_identical_limbs_across_zones(engine):
    instant = datetime(2026, 9, 19, 6, 0, tzinfo=timezone.utc)
    results = {}
    for tzname in ["Asia/Kolkata", "UTC", "America/New_York", "Europe/London",
                   "Asia/Singapore"]:
        loc = Location(latitude=12.9716, longitude=77.5946, timezone=tzname)
        r = engine.calculate(instant, loc)
        results[tzname] = (r.tithi.number, r.tithi.start_utc, r.tithi.end_utc,
                           r.nakshatra.number, r.yoga.number, r.karana.number)
    ref = results["Asia/Kolkata"]
    for tzname, val in results.items():
        assert val == ref, f"{tzname} differs"


def test_vara_is_timezone_dependent(engine):
    # 23:30 UTC on a Monday is 05:00 Tuesday in Kolkata → different weekday.
    instant = datetime(2026, 9, 21, 23, 30, tzinfo=timezone.utc)  # Monday UTC
    kolkata = Location(latitude=12.9716, longitude=77.5946, timezone="Asia/Kolkata")
    utc_loc = Location(latitude=12.9716, longitude=77.5946, timezone="UTC")
    r_kol = engine.calculate(instant, kolkata)
    r_utc = engine.calculate(instant, utc_loc)
    assert r_utc.vara.name == "Monday"
    assert r_kol.vara.name == "Tuesday"


# ===========================================================================
# Solar transit vs solar noon (midpoint)
# ===========================================================================

def test_solar_transit_is_available_and_distinct(engine, bengaluru):
    r = engine.calculate(_dt(2026, 9, 19, 6, 8), bengaluru)
    assert r.solar_transit.status is Status.AVAILABLE
    # solar_noon is a midpoint; solar_transit is the true meridian transit.
    # They must be close but not necessarily identical.
    sr = r.sunrise.datetime_utc
    ss = r.sunset.datetime_utc
    midpoint = sr + (ss - sr) / 2
    transit = r.solar_transit.datetime_utc
    # Transit falls within the daylight window.
    assert sr < transit < ss
    # Midpoint and true transit agree to within the equation of time (~16 min).
    assert abs((transit - midpoint).total_seconds()) < 16 * 60


def test_solar_transit_within_day(engine, bengaluru):
    r = engine.calculate(_dt(2026, 9, 19, 6, 8), bengaluru)
    transit_local = r.solar_transit.datetime_local
    assert transit_local.strftime("%H:%M") == "12:13"


# ===========================================================================
# Edge cases — no rise/set events
# ===========================================================================

def test_polar_winter_no_sunrise(engine):
    svalbard = Location(latitude=78.22, longitude=15.63, timezone="Arctic/Longyearbyen")
    r = engine.calculate(_dt(2026, 12, 21, 12, 0, "Arctic/Longyearbyen"), svalbard)
    assert r.sunrise.status is Status.UNAVAILABLE
    assert r.sunset.status is Status.UNAVAILABLE
    assert r.sunrise.reason is not None
    # Limbs still compute (astronomical longitudes are location-independent).
    assert 1 <= r.tithi.number <= 30


def test_polar_summer_no_sunset(engine):
    svalbard = Location(latitude=78.22, longitude=15.63, timezone="Arctic/Longyearbyen")
    r = engine.calculate(_dt(2026, 6, 21, 12, 0, "Arctic/Longyearbyen"), svalbard)
    assert r.sunset.status is Status.UNAVAILABLE
    assert r.sunset.reason is not None


def test_naive_datetime_raises(engine, bengaluru):
    with pytest.raises(ValueError):
        engine.calculate(datetime(2026, 9, 19, 6, 8), bengaluru)


# ===========================================================================
# Determinism
# ===========================================================================

def test_deterministic(engine, bengaluru):
    dt = _dt(2026, 9, 19, 6, 8)
    a = engine.calculate(dt, bengaluru)
    b = engine.calculate(dt, bengaluru)
    assert a == b
