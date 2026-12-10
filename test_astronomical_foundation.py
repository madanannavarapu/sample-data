"""
Tests for Astronomical Foundation (SPEC 8 Phase 1A)
====================================================
Covers: longitude (Sun/Moon), Julian Day / timezone / DST, location dependence,
rise/set/noon events, reference validation, and failure handling.

Run: py -m pytest test_astronomical_foundation.py -q
"""

from datetime import date, datetime, time, timezone, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import pytest

from vedic_astrology.astronomical import (
    AstronomicalEngine,
    AstronomicalPosition,
    AstronomicalEvent,
    Location,
    EventType,
    Status,
    LONGITUDE_TOLERANCE_DEG,
    AYANAMSA_RELATIONSHIP_TOLERANCE_DEG,
    EVENT_TIME_TOLERANCE_SEC,
)


# --- Fixtures ---

@pytest.fixture(scope="module")
def engine():
    return AstronomicalEngine()


@pytest.fixture(scope="module")
def bengaluru():
    return Location(latitude=12.9716, longitude=77.5946, timezone="Asia/Kolkata")


# ===========================================================================
# Longitude
# ===========================================================================

def test_sun_longitude_exists(engine):
    dt = datetime(2026, 9, 19, 0, 0, tzinfo=timezone.utc)
    pos = engine.sun_longitude(dt)
    assert isinstance(pos, AstronomicalPosition)
    assert pos.body == "sun"
    assert 0.0 <= pos.longitude_tropical < 360.0
    assert 0.0 <= pos.longitude_sidereal < 360.0


def test_moon_longitude_exists(engine):
    dt = datetime(2026, 9, 19, 0, 0, tzinfo=timezone.utc)
    pos = engine.moon_longitude(dt)
    assert isinstance(pos, AstronomicalPosition)
    assert pos.body == "moon"
    assert 0.0 <= pos.longitude_tropical < 360.0
    assert 0.0 <= pos.longitude_sidereal < 360.0


def test_longitudes_normalized(engine):
    dt = datetime(2026, 3, 21, 6, 0, tzinfo=timezone.utc)
    for pos in (engine.sun_longitude(dt), engine.moon_longitude(dt)):
        assert 0.0 <= pos.longitude_tropical < 360.0
        assert 0.0 <= pos.longitude_sidereal < 360.0


def test_sidereal_equals_tropical_minus_ayanamsa(engine):
    """Prove the sidereal result is derived from the configured ayanamsa.

    Tolerance (0.01 deg) covers nutation: get_ayanamsa_ut() is the *mean*
    ayanamsa while FLG_SIDEREAL applies the *true* ayanamsa (~17 arcsec apart).
    """
    dt = datetime(2026, 9, 19, 0, 0, tzinfo=timezone.utc)
    pos = engine.sun_longitude(dt)
    expected = (pos.longitude_tropical - pos.ayanamsha) % 360.0
    assert abs(pos.longitude_sidereal - expected) < AYANAMSA_RELATIONSHIP_TOLERANCE_DEG


def test_longitude_deterministic(engine):
    dt = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)
    a = engine.sun_longitude(dt)
    b = engine.sun_longitude(dt)
    assert a.longitude_tropical == b.longitude_tropical
    assert a.longitude_sidereal == b.longitude_sidereal
    assert a.julian_day == b.julian_day


def test_sun_moon_differ(engine):
    dt = datetime(2026, 9, 19, 0, 0, tzinfo=timezone.utc)
    sun = engine.sun_longitude(dt)
    moon = engine.moon_longitude(dt)
    assert sun.longitude_tropical != moon.longitude_tropical


# ===========================================================================
# Time — Julian Day / UTC / timezone equivalence / DST
# ===========================================================================

def test_julian_day_known_value(engine):
    """J2000.0 epoch: 2000-01-01 12:00 UTC = JD 2451545.0."""
    dt = datetime(2000, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    assert engine.julian_day(dt) == pytest.approx(2451545.0, abs=1e-9)


def test_julian_day_requires_aware_datetime(engine):
    with pytest.raises(ValueError):
        engine.julian_day(datetime(2026, 1, 1, 12, 0, 0))  # naive


def test_timezone_equivalence_same_instant(engine):
    """2026-01-01 12:00 UTC and its local-time equivalents are the same instant."""
    utc = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    kolkata = utc.astimezone(ZoneInfo("Asia/Kolkata"))      # 17:30 IST
    new_york = utc.astimezone(ZoneInfo("America/New_York"))  # 07:00 EST
    london = utc.astimezone(ZoneInfo("Europe/London"))       # 12:00 GMT
    jd_ref = engine.julian_day(utc)
    assert engine.julian_day(kolkata) == pytest.approx(jd_ref, abs=1e-9)
    assert engine.julian_day(new_york) == pytest.approx(jd_ref, abs=1e-9)
    assert engine.julian_day(london) == pytest.approx(jd_ref, abs=1e-9)


def test_dst_transition(engine):
    """US spring-forward 2026-03-08: 01:30 EST and 03:30 EDT are 60 min apart
    in UTC even though their wall clocks differ by 2 hours."""
    tz = ZoneInfo("America/New_York")
    before = datetime(2026, 3, 8, 1, 30, tzinfo=tz)  # 01:30 EST = 06:30 UTC
    after = datetime(2026, 3, 8, 3, 30, tzinfo=tz)   # 03:30 EDT = 07:30 UTC
    diff_seconds = (engine.julian_day(after) - engine.julian_day(before)) * 86400.0
    assert abs(diff_seconds - 3600.0) < 1.0


def test_dst_offset_respected(engine):
    """Local midnight maps to a UTC hour that reflects the DST offset in force."""
    tz = ZoneInfo("America/New_York")
    summer = datetime(2026, 7, 1, 0, 0, tzinfo=tz)   # 00:00 EDT = 04:00 UTC
    winter = datetime(2026, 12, 1, 0, 0, tzinfo=tz)  # 00:00 EST = 05:00 UTC
    assert summer.utcoffset().total_seconds() == -4 * 3600
    assert winter.utcoffset().total_seconds() == -5 * 3600
    assert engine._as_utc(summer).hour == 4
    assert engine._as_utc(winter).hour == 5


def test_julian_day_roundtrip(engine):
    dt = datetime(2026, 6, 15, 8, 30, 45, tzinfo=timezone.utc)
    jd = engine.julian_day(dt)
    back = engine.julian_day_to_datetime(jd)
    assert abs((back - dt).total_seconds()) < 1.0


# ===========================================================================
# Location dependence
# ===========================================================================

def test_longitude_changes_solar_time(engine):
    # Same instant, two longitudes 15° apart → 1 hour difference in local solar
    # noon (via sunrise/sunset midpoint), but the underlying instant is unchanged.
    east = Location(latitude=0.0, longitude=0.0, timezone="UTC")
    west = Location(latitude=0.0, longitude=-15.0, timezone="UTC")
    d = date(2026, 3, 20)
    noon_east = engine.solar_noon(d, east)
    noon_west = engine.solar_noon(d, west)
    assert noon_east.status is Status.AVAILABLE
    assert noon_west.status is Status.AVAILABLE
    diff_min = abs((noon_east.datetime_utc - noon_west.datetime_utc).total_seconds()) / 60
    assert 55.0 < diff_min < 65.0  # ~1 hour


def test_latitude_changes_day_length(engine):
    # Higher latitude on an equinox-adjacent date: similar noon but the
    # day-length differs from equator. Use a summer solstice date to force a
    # clear day-length contrast between equator and a northern latitude.
    d = date(2026, 6, 21)
    equator = Location(latitude=0.0, longitude=0.0, timezone="UTC")
    north = Location(latitude=60.0, longitude=0.0, timezone="UTC")
    eq_rise = engine.sunrise(d, equator)
    eq_set = engine.sunset(d, equator)
    no_rise = engine.sunrise(d, north)
    no_set = engine.sunset(d, north)
    eq_len = (eq_set.datetime_utc - eq_rise.datetime_utc).total_seconds()
    north_len = (no_set.datetime_utc - no_rise.datetime_utc).total_seconds()
    assert north_len > eq_len  # summer: longer day at 60N than equator


def test_timezone_does_not_alter_instant(engine):
    # Same physical sunrise, expressed in two timezones, is the same UTC instant.
    d = date(2026, 9, 19)
    kolkata = Location(latitude=12.9716, longitude=77.5946, timezone="Asia/Kolkata")
    utc_loc = Location(latitude=12.9716, longitude=77.5946, timezone="UTC")
    sr_kol = engine.sunrise(d, kolkata)
    sr_utc = engine.sunrise(d, utc_loc)
    assert sr_kol.status is Status.AVAILABLE
    assert sr_utc.status is Status.AVAILABLE
    # Both describe the same instant (allow sub-second rounding):
    assert abs((sr_kol.datetime_utc - sr_utc.datetime_utc).total_seconds()) < 2.0


# ===========================================================================
# Events — sunrise / sunset / moonrise / moonset / solar noon
# ===========================================================================

def test_sunrise_sunset_exist(engine, bengaluru):
    d = date(2026, 9, 19)
    sr = engine.sunrise(d, bengaluru)
    ss = engine.sunset(d, bengaluru)
    assert sr.status is Status.AVAILABLE
    assert ss.status is Status.AVAILABLE
    assert sr.datetime_local is not None
    assert ss.datetime_local is not None
    # Sunrise before sunset.
    assert sr.datetime_utc < ss.datetime_utc


def test_moonrise_moonset_independent_of_sun(engine, bengaluru):
    """Moonrise/moonset must not be a fixed offset from sunrise/sunset."""
    d = date(2026, 9, 19)
    sr = engine.sunrise(d, bengaluru)
    mr = engine.moonrise(d, bengaluru)
    assert mr.status is Status.AVAILABLE
    # Moonrise on 19 Sep (13:00 IST) is hours after sunrise (06:08 IST),
    # NOT a fixed 1.5h offset.
    gap = (mr.datetime_utc - sr.datetime_utc).total_seconds() / 3600.0
    assert abs(gap - 1.5) > 0.5  # explicitly NOT the old naive offset


def test_solar_noon_between_sunrise_sunset(engine, bengaluru):
    d = date(2026, 9, 19)
    noon = engine.solar_noon(d, bengaluru)
    sr = engine.sunrise(d, bengaluru)
    ss = engine.sunset(d, bengaluru)
    assert noon.status is Status.AVAILABLE
    assert sr.datetime_utc < noon.datetime_utc < ss.datetime_utc
    # Noon is the exact midpoint.
    expected = sr.datetime_utc + (ss.datetime_utc - sr.datetime_utc) / 2
    assert abs((noon.datetime_utc - expected).total_seconds()) < 1.0


def test_chronological_consistency(engine, bengaluru):
    d = date(2026, 9, 19)
    sr = engine.sunrise(d, bengaluru)
    ss = engine.sunset(d, bengaluru)
    mr = engine.moonrise(d, bengaluru)
    assert sr.datetime_utc < ss.datetime_utc
    if mr.status is Status.AVAILABLE:
        # Moonrise on the same date must be after sunrise.
        assert sr.datetime_utc < mr.datetime_utc


def test_event_types_correct(engine, bengaluru):
    d = date(2026, 9, 19)
    assert engine.sunrise(d, bengaluru).event_type is EventType.SUNRISE
    assert engine.sunset(d, bengaluru).event_type is EventType.SUNSET
    assert engine.moonrise(d, bengaluru).event_type is EventType.MOONRISE
    assert engine.moonset(d, bengaluru).event_type is EventType.MOONSET
    assert engine.solar_noon(d, bengaluru).event_type is EventType.SOLAR_NOON


# ===========================================================================
# Reference validation (external sources)
# ===========================================================================

def test_reference_sunrise_bengaluru(engine, bengaluru):
    """timeanddate.com / ShreeKundli: Bengaluru 2026-09-19 sunrise 06:08 IST."""
    sr = engine.sunrise(date(2026, 9, 19), bengaluru)
    assert sr.status is Status.AVAILABLE
    assert sr.datetime_local.strftime("%H:%M") == "06:08"


def test_reference_sunset_bengaluru(engine, bengaluru):
    """timeanddate.com / ShreeKundli: Bengaluru 2026-09-19 sunset 18:18 IST."""
    ss = engine.sunset(date(2026, 9, 19), bengaluru)
    assert ss.status is Status.AVAILABLE
    assert ss.datetime_local.strftime("%H:%M") == "18:18"


def test_reference_sun_longitude(engine):
    """Sun tropical longitude ~176.09° on 2026-09-19 00:00 UTC (sidereal ~151.85°)."""
    pos = engine.sun_longitude(datetime(2026, 9, 19, 0, 0, tzinfo=timezone.utc))
    assert pos.longitude_tropical == pytest.approx(176.09, abs=0.05)
    assert pos.longitude_sidereal == pytest.approx(151.85, abs=0.05)


def test_reference_moon_longitude(engine):
    """Moon tropical longitude ~267.57° on 2026-09-19 00:00 UTC (sidereal ~243.34°)."""
    pos = engine.moon_longitude(datetime(2026, 9, 19, 0, 0, tzinfo=timezone.utc))
    assert pos.longitude_tropical == pytest.approx(267.57, abs=0.05)
    assert pos.longitude_sidereal == pytest.approx(243.34, abs=0.05)


# ===========================================================================
# Failure handling / extreme locations
# ===========================================================================

def test_invalid_timezone():
    with pytest.raises(ValueError):
        Location(latitude=0.0, longitude=0.0, timezone="Not/AZone")


def test_invalid_latitude():
    with pytest.raises(ValueError):
        Location(latitude=91.0, longitude=0.0, timezone="UTC")
    with pytest.raises(ValueError):
        Location(latitude=-91.0, longitude=0.0, timezone="UTC")


def test_invalid_longitude():
    with pytest.raises(ValueError):
        Location(latitude=0.0, longitude=181.0, timezone="UTC")
    with pytest.raises(ValueError):
        Location(latitude=0.0, longitude=-181.0, timezone="UTC")


def test_unknown_ayanamsa():
    with pytest.raises(ValueError):
        AstronomicalEngine(ayanamsa="not_real")


def test_extreme_location_no_sunrise(engine):
    """Svalbard (78°N) in mid-winter: no sunrise. Must return UNAVAILABLE, not crash."""
    svalbard = Location(latitude=78.22, longitude=15.63, timezone="Arctic/Longyearbyen")
    d = date(2026, 12, 21)  # winter solstice — polar night
    sr = engine.sunrise(d, svalbard)
    assert sr.status is Status.UNAVAILABLE
    assert sr.datetime_local is None
    assert sr.reason is not None


def test_extreme_location_no_sunset(engine):
    """Svalbard (78°N) near summer solstice: no sunset (midnight sun)."""
    svalbard = Location(latitude=78.22, longitude=15.63, timezone="Arctic/Longyearbyen")
    d = date(2026, 6, 21)  # summer solstice — midnight sun
    ss = engine.sunset(d, svalbard)
    assert ss.status is Status.UNAVAILABLE
    assert ss.datetime_local is None
    assert ss.reason is not None


def test_solar_noon_unavailable_without_sunrise(engine):
    svalbard = Location(latitude=78.22, longitude=15.63, timezone="Arctic/Longyearbyen")
    d = date(2026, 12, 21)
    noon = engine.solar_noon(d, svalbard)
    assert noon.status is Status.UNAVAILABLE
    assert noon.reason is not None
