"""
Tests for Muhurta / Time-Window Engine (SPEC 8 Phase 1C)
=========================================================
Covers: weekday segment selection for all 7 days, Abhijit/Brahma invariants,
timezone/DST handling, polar unavailability, boundary correctness, and
external reference cross-checks.

Run: py -m pytest test_muhurta_engine.py -q
"""

from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest

from vedic_astrology.astronomical import Location, Status
from vedic_astrology.muhurta_engine import MuhurtaEngine, WindowType

# Standard weekday -> segment (1-indexed) tables (Python weekday 0=Monday).
RAHU_SEGMENT = {0: 2, 1: 7, 2: 5, 3: 6, 4: 4, 5: 3, 6: 8}
YAMA_SEGMENT = {0: 4, 1: 3, 2: 2, 3: 1, 4: 7, 5: 6, 6: 5}
GULIKA_SEGMENT = {0: 6, 1: 5, 2: 4, 3: 3, 4: 2, 5: 1, 6: 7}

TOL_SEC = 2.0  # boundary tolerance (bisection ~0.1s, so this is generous)
REF_TOL_SEC = 120.0  # external-reference tolerance (ephemeris/rounding)


@pytest.fixture(scope="module")
def engine():
    return MuhurtaEngine()


@pytest.fixture(scope="module")
def bengaluru():
    return Location(latitude=12.9716, longitude=77.5946, timezone="Asia/Kolkata")


def _dt(y, m, d, hh=12, tz="Asia/Kolkata"):
    return datetime(y, m, d, hh, 0, tzinfo=ZoneInfo(tz))


# ===========================================================================
# Weekday segment selection (all 7 weekdays)
# ===========================================================================

def _check_segment(window, sunrise, sunset, segment):
    assert window.status is Status.AVAILABLE
    day_len = (sunset - sunrise).total_seconds()
    seg_len = day_len / 8
    exp_start = sunrise + timedelta(seconds=seg_len * (segment - 1))
    exp_end = sunrise + timedelta(seconds=seg_len * segment)
    assert abs((window.start_utc - exp_start).total_seconds()) < TOL_SEC
    assert abs((window.end_utc - exp_end).total_seconds()) < TOL_SEC


@pytest.mark.parametrize("day", range(21, 28))  # Mon 21 .. Sun 27 Sep 2026
def test_rahu_kalam_all_weekdays(engine, bengaluru, day):
    r = engine.calculate(_dt(2026, 9, day), bengaluru)
    wd = r.weekday
    _check_segment(r.rahu_kalam, r.sunrise.datetime_utc, r.sunset.datetime_utc,
                   RAHU_SEGMENT[wd])


@pytest.mark.parametrize("day", range(21, 28))
def test_yamaganda_all_weekdays(engine, bengaluru, day):
    r = engine.calculate(_dt(2026, 9, day), bengaluru)
    _check_segment(r.yamaganda, r.sunrise.datetime_utc, r.sunset.datetime_utc,
                   YAMA_SEGMENT[r.weekday])


@pytest.mark.parametrize("day", range(21, 28))
def test_gulika_all_weekdays(engine, bengaluru, day):
    r = engine.calculate(_dt(2026, 9, day), bengaluru)
    _check_segment(r.gulika, r.sunrise.datetime_utc, r.sunset.datetime_utc,
                   GULIKA_SEGMENT[r.weekday])


# ===========================================================================
# Abhijit Muhurta invariant (8th of 15 muhurtas of daylight)
# ===========================================================================

@pytest.mark.parametrize("day", [19, 25])
def test_abhijit_is_8th_of_15(engine, bengaluru, day):
    r = engine.calculate(_dt(2026, 9, day), bengaluru)
    w = r.abhijit
    assert w.status is Status.AVAILABLE
    day_len = (r.sunset.datetime_utc - r.sunrise.datetime_utc).total_seconds()
    muhurta = day_len / 15
    exp_start = r.sunrise.datetime_utc + timedelta(seconds=muhurta * 7)
    exp_end = r.sunrise.datetime_utc + timedelta(seconds=muhurta * 8)
    assert abs((w.start_utc - exp_start).total_seconds()) < TOL_SEC
    assert abs((w.end_utc - exp_end).total_seconds()) < TOL_SEC
    # Centre is the daylight midpoint.
    centre = w.start_utc + (w.end_utc - w.start_utc) / 2
    midpoint = r.sunrise.datetime_utc + (r.sunset.datetime_utc - r.sunrise.datetime_utc) / 2
    assert abs((centre - midpoint).total_seconds()) < TOL_SEC


# ===========================================================================
# Brahma Muhurta invariant (sunrise - 96 min .. sunrise - 48 min)
# ===========================================================================

@pytest.mark.parametrize("day", [19, 25])
def test_brahma_muhurta_convention(engine, bengaluru, day):
    r = engine.calculate(_dt(2026, 9, day), bengaluru)
    w = r.brahma_muhurta
    assert w.status is Status.AVAILABLE
    assert abs((w.end_utc - (r.sunrise.datetime_utc - timedelta(minutes=48))).total_seconds()) < TOL_SEC
    assert abs((w.start_utc - (r.sunrise.datetime_utc - timedelta(minutes=96))).total_seconds()) < TOL_SEC


# ===========================================================================
# Timezone invariance
# ===========================================================================

@pytest.mark.parametrize("lat,lon,tz", [
    (12.9716, 77.5946, "Asia/Kolkata"),
    (51.5074, -0.1278, "Europe/London"),
    (40.7128, -74.0060, "America/New_York"),
    (1.3521, 103.8198, "Asia/Singapore"),
    (0.0, 0.0, "UTC"),
])
def test_engine_all_timezones(engine, lat, lon, tz):
    r = engine.calculate(_dt(2026, 9, 19, 12, tz), Location(lat, lon, tz))
    for w in (r.rahu_kalam, r.yamaganda, r.gulika, r.abhijit, r.brahma_muhurta):
        assert w.status is Status.AVAILABLE
        assert w.start_utc < w.end_utc
        assert w.start_local.tzinfo is not None
        assert w.end_local.tzinfo is not None


def test_windows_are_location_dependent(engine):
    # Different longitude -> different physical sunrise -> different UTC instants
    # AND different local wall-clock labels.
    kol = engine.calculate(_dt(2026, 9, 19, 12, "Asia/Kolkata"),
                           Location(12.9716, 77.5946, "Asia/Kolkata"))
    ny = engine.calculate(_dt(2026, 9, 19, 12, "America/New_York"),
                          Location(40.7128, -74.0060, "America/New_York"))
    assert kol.rahu_kalam.start_local != ny.rahu_kalam.start_local
    assert kol.rahu_kalam.start_utc != ny.rahu_kalam.start_utc


# ===========================================================================
# DST handling (New York spring-forward 2026-03-08)
# ===========================================================================

def test_dst_offsets_around_transition(engine):
    ny = Location(latitude=40.7128, longitude=-74.0060, timezone="America/New_York")
    before = engine.calculate(_dt(2026, 3, 7, 12, "America/New_York"), ny)
    after = engine.calculate(_dt(2026, 3, 9, 12, "America/New_York"), ny)
    assert before.sunrise.datetime_local.utcoffset().total_seconds() == -5 * 3600  # EST
    assert after.sunrise.datetime_local.utcoffset().total_seconds() == -4 * 3600  # EDT


# ===========================================================================
# Polar / unavailable events
# ===========================================================================

def test_polar_winter_all_windows_unavailable(engine):
    svalbard = Location(latitude=78.22, longitude=15.63, timezone="Arctic/Longyearbyen")
    r = engine.calculate(_dt(2026, 12, 21, 12, "Arctic/Longyearbyen"), svalbard)
    assert r.sunrise.status is Status.UNAVAILABLE
    for w in (r.rahu_kalam, r.yamaganda, r.gulika, r.abhijit, r.brahma_muhurta):
        assert w.status is Status.UNAVAILABLE
        assert w.reason is not None
        assert w.start_utc is None and w.end_utc is None


# ===========================================================================
# Boundary correctness
# ===========================================================================

def test_start_before_end(engine, bengaluru):
    r = engine.calculate(_dt(2026, 9, 19), bengaluru)
    for w in (r.rahu_kalam, r.yamaganda, r.gulika, r.abhijit, r.brahma_muhurta):
        assert w.status is Status.AVAILABLE
        assert w.start_utc < w.end_utc


def test_all_datetimes_aware(engine, bengaluru):
    r = engine.calculate(_dt(2026, 9, 19), bengaluru)
    for w in (r.rahu_kalam, r.yamaganda, r.gulika, r.abhijit, r.brahma_muhurta):
        assert w.start_utc.tzinfo is not None
        assert w.end_utc.tzinfo is not None
        assert w.start_local.tzinfo is not None
        assert w.end_local.tzinfo is not None


def test_naive_datetime_raises(engine, bengaluru):
    with pytest.raises(ValueError):
        engine.calculate(datetime(2026, 9, 19, 12, 0), bengaluru)


def test_window_types_and_provenance(engine, bengaluru):
    r = engine.calculate(_dt(2026, 9, 19), bengaluru)
    assert r.rahu_kalam.window_type is WindowType.RAHU_KALAM
    assert r.yamaganda.window_type is WindowType.YAMAGANDA
    assert r.gulika.window_type is WindowType.GULIKA
    assert r.abhijit.window_type is WindowType.ABHIJIT
    assert r.brahma_muhurta.window_type is WindowType.BRAHMA_MUHURTA
    assert "segment" in r.rahu_kalam.provenance
    assert r.rahu_kalam.convention != ""


# ===========================================================================
# External reference cross-checks (Bengaluru 2026-09-19, newsfolo)
# ===========================================================================

def _within(w_start, w_end, ref_start, ref_end, tz, tol):
    a = w_start.astimezone(tz).strftime("%H:%M:%S")
    b = w_end.astimezone(tz).strftime("%H:%M:%S")
    def secs(s):
        h, m, sec = map(int, s.split(":"))
        return h * 3600 + m * 60 + sec
    return abs(secs(a) - secs(ref_start)) < tol and abs(secs(b) - secs(ref_end)) < tol


def test_reference_bengaluru_rahu_kalam(engine, bengaluru):
    r = engine.calculate(_dt(2026, 9, 19), bengaluru)
    tz = ZoneInfo("Asia/Kolkata")
    assert _within(r.rahu_kalam.start_local, r.rahu_kalam.end_local,
                   "09:11:24", "10:42:43", tz, REF_TOL_SEC)


def test_reference_bengaluru_yamaganda(engine, bengaluru):
    r = engine.calculate(_dt(2026, 9, 19), bengaluru)
    tz = ZoneInfo("Asia/Kolkata")
    assert _within(r.yamaganda.start_local, r.yamaganda.end_local,
                   "13:45:21", "15:16:40", tz, REF_TOL_SEC)


def test_reference_bengaluru_gulika(engine, bengaluru):
    r = engine.calculate(_dt(2026, 9, 19), bengaluru)
    tz = ZoneInfo("Asia/Kolkata")
    assert _within(r.gulika.start_local, r.gulika.end_local,
                   "06:08:46", "07:40:02", tz, REF_TOL_SEC)


def test_reference_bengaluru_abhijit(engine, bengaluru):
    r = engine.calculate(_dt(2026, 9, 19), bengaluru)
    tz = ZoneInfo("Asia/Kolkata")
    assert _within(r.abhijit.start_local, r.abhijit.end_local,
                   "11:49:40", "12:38:23", tz, REF_TOL_SEC)


def test_reference_bengaluru_brahma(engine, bengaluru):
    r = engine.calculate(_dt(2026, 9, 19), bengaluru)
    tz = ZoneInfo("Asia/Kolkata")
    assert _within(r.brahma_muhurta.start_local, r.brahma_muhurta.end_local,
                   "04:32:46", "05:20:46", tz, REF_TOL_SEC)


def test_reference_new_york_rahu_kalam(engine):
    ny = Location(latitude=40.7128, longitude=-74.0060, timezone="America/New_York")
    r = engine.calculate(_dt(2026, 11, 25, 12, "America/New_York"), ny)
    tz = ZoneInfo("America/New_York")
    assert _within(r.rahu_kalam.start_local, r.rahu_kalam.end_local,
                   "11:42:00", "12:56:00", tz, REF_TOL_SEC)


# ===========================================================================
# Determinism
# ===========================================================================

def test_deterministic(engine, bengaluru):
    a = engine.calculate(_dt(2026, 9, 19), bengaluru)
    b = engine.calculate(_dt(2026, 9, 19), bengaluru)
    assert a == b
