"""
Astronomical Foundation (SPEC 8 Phase 1A)
==========================================
Deterministic Sun/Moon longitude and rise/set calculations using Swiss Ephemeris.

This module is the verified astronomical foundation for the new Panchanga
engine. It does NOT perform Panchanga limb calculation (Tithi / Nakshatra /
Yoga / Karana), Muhurta windows, or any traditional interpretation — those
come in later phases.

Conventions (consistent with the existing project):
- Ephemeris:  Swiss Ephemeris (pyswisseph). Required — no approximate fallback.
- Ayanamsa:   Lahiri (Chitrapaksha) by default; explicit and configurable.
- Longitudes: normalized to [0, 360). Sidereal and tropical both exposed.
- Time:       UTC internally for astronomy; local timezone only for calendar
              boundaries and presentation.
- Precision:  float (double); tolerances documented in module constants.

Tolerances:
- LONGITUDE_TOLERANCE_DEG = 1e-3 (~3.6 arcsec) — pure longitude agreement
  (normalization / deterministic repeat).
- AYANAMSA_RELATIONSHIP_TOLERANCE_DEG = 0.01 (~36 arcsec) — sidereal vs
  (tropical - ayanamsa). `get_ayanamsa_ut()` returns the *mean* ayanamsa,
  while the `FLG_SIDEREAL` flag applies the *true* (nutation-included)
  ayanamsa; the two differ by up to ~17 arcsec of nutation, so 0.01 deg is a
  documented upper bound for that relationship.
- EVENT_TIME_TOLERANCE_SEC = 120 (2 min) — refraction-model variance between
  independent sunrise/sunset references.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from enum import Enum
from typing import Optional, Union

from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import swisseph as swe

# ---------------------------------------------------------------------------
# Tolerances
# ---------------------------------------------------------------------------
LONGITUDE_TOLERANCE_DEG = 1e-3
AYANAMSA_RELATIONSHIP_TOLERANCE_DEG = 0.01
EVENT_TIME_TOLERANCE_SEC = 120.0

# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------
_SIDEREAL_MODES = {
    "lahiri": swe.SIDM_LAHIRI,
    "raman": swe.SIDM_RAMAN,
    "kp": swe.SIDM_KRISHNAMURTI,
}


class EventType(str, Enum):
    SUNRISE = "SUNRISE"
    SUNSET = "SUNSET"
    MOONRISE = "MOONRISE"
    MOONSET = "MOONSET"
    SOLAR_NOON = "SOLAR_NOON"
    SOLAR_TRANSIT = "SOLAR_TRANSIT"  # true meridian transit (upper culmination)


class Status(str, Enum):
    AVAILABLE = "available"
    UNAVAILABLE = "unavailable"


@dataclass(frozen=True)
class Location:
    """Observer location. Latitude/longitude are explicit inputs; nothing is
    hard-coded (no IST, no reference meridian)."""

    latitude: float
    longitude: float
    timezone: str
    elevation: float = 0.0

    def __post_init__(self) -> None:
        if not -90.0 <= self.latitude <= 90.0:
            raise ValueError(f"latitude out of range [-90, 90]: {self.latitude}")
        if not -180.0 <= self.longitude <= 180.0:
            raise ValueError(f"longitude out of range [-180, 180]: {self.longitude}")
        # Validate IANA timezone name eagerly.
        try:
            ZoneInfo(self.timezone)
        except ZoneInfoNotFoundError as exc:
            raise ValueError(f"unknown IANA timezone: {self.timezone}") from exc


@dataclass(frozen=True)
class AstronomicalPosition:
    """A computed body longitude (tropical and sidereal) plus provenance."""

    body: str
    longitude_tropical: float
    longitude_sidereal: float
    latitude: float
    distance: float
    julian_day: float
    datetime_utc: datetime
    ayanamsha: float
    source: str


@dataclass(frozen=True)
class AstronomicalEvent:
    """A rise/set/noon event. ``status`` is UNAVAILABLE when no event occurs
    (e.g. polar day/night, or Moonrise outside the requested local date)."""

    event_type: EventType
    status: Status = Status.UNAVAILABLE
    datetime_utc: Optional[datetime] = None
    datetime_local: Optional[datetime] = None
    location: Optional[Location] = None
    source: str = "swisseph"
    reason: Optional[str] = None


# ---------------------------------------------------------------------------
# Engine
# ---------------------------------------------------------------------------
class AstronomicalEngine:
    """Deterministic astronomical calculations on top of Swiss Ephemeris.

    Raises on construction if the ephemeris is unavailable, per the hard rule
    "fail explicitly, do not silently fall back to approximation".
    """

    def __init__(self, ayanamsa: str = "lahiri"):
        mode = _SIDEREAL_MODES.get(ayanamsa)
        if mode is None:
            raise ValueError(
                f"unknown ayanamsa {ayanamsa!r}; expected one of {sorted(_SIDEREAL_MODES)}"
            )
        self.ayanamsa = ayanamsa
        swe.set_sid_mode(mode)

    # -- time helpers ------------------------------------------------------
    @staticmethod
    def _as_utc(dt: datetime) -> datetime:
        if dt.tzinfo is None:
            raise ValueError("datetime must be timezone-aware")
        return dt.astimezone(timezone.utc)

    def julian_day(self, dt: datetime) -> float:
        """Julian Day (UT) for a timezone-aware datetime."""
        utc = self._as_utc(dt)
        hour = (
            utc.hour
            + utc.minute / 60.0
            + utc.second / 3600.0
            + utc.microsecond / 3_600_000_000.0
        )
        return swe.julday(utc.year, utc.month, utc.day, hour)

    @staticmethod
    def julian_day_to_datetime(jd: float) -> datetime:
        """Convert a Julian Day (UT) to an aware UTC datetime."""
        y, m, d, hour = swe.revjul(jd)
        base = datetime(y, m, d, tzinfo=timezone.utc)
        return base + timedelta(hours=hour)

    def ayanamsa_at(self, jd: float) -> float:
        return swe.get_ayanamsa_ut(jd)

    # -- longitudes --------------------------------------------------------
    def sun_longitude(self, dt: datetime) -> AstronomicalPosition:
        return self._longitude(swe.SUN, "sun", dt)

    def moon_longitude(self, dt: datetime) -> AstronomicalPosition:
        return self._longitude(swe.MOON, "moon", dt)

    def _longitude(self, body_id: int, body: str, dt: datetime) -> AstronomicalPosition:
        utc = self._as_utc(dt)
        jd = self.julian_day(utc)
        ayan = self.ayanamsa_at(jd)
        # Tropical: ephemeris position without sidereal flag.
        trop = swe.calc_ut(jd, body_id, swe.FLG_SWIEPH)
        # Sidereal: same ephemeris, sidereal flag applies the configured ayanamsa.
        sid = swe.calc_ut(jd, body_id, swe.FLG_SWIEPH | swe.FLG_SIDEREAL)
        return AstronomicalPosition(
            body=body,
            longitude_tropical=self._norm(trop[0][0]),
            longitude_sidereal=self._norm(sid[0][0]),
            latitude=trop[0][1],
            distance=trop[0][2],
            julian_day=jd,
            datetime_utc=utc,
            ayanamsha=ayan,
            source="swisseph",
        )

    # -- rise / set --------------------------------------------------------
    def sunrise(self, d: Union[date, datetime], location: Location) -> AstronomicalEvent:
        return self._rise_set(d, location, swe.SUN, swe.CALC_RISE, EventType.SUNRISE)

    def sunset(self, d: Union[date, datetime], location: Location) -> AstronomicalEvent:
        return self._rise_set(d, location, swe.SUN, swe.CALC_SET, EventType.SUNSET)

    def moonrise(self, d: Union[date, datetime], location: Location) -> AstronomicalEvent:
        return self._rise_set(d, location, swe.MOON, swe.CALC_RISE, EventType.MOONRISE)

    def moonset(self, d: Union[date, datetime], location: Location) -> AstronomicalEvent:
        return self._rise_set(d, location, swe.MOON, swe.CALC_SET, EventType.MOONSET)

    def _rise_set(
        self,
        d: Union[date, datetime],
        location: Location,
        body_id: int,
        rsmi: int,
        event_type: EventType,
    ) -> AstronomicalEvent:
        tz = ZoneInfo(location.timezone)
        midnight = self._local_midnight(d, tz)
        jd_start = self.julian_day(midnight)

        try:
            res, tret = swe.rise_trans(
                jd_start,
                body_id,
                rsmi,
                (location.longitude, location.latitude, location.elevation),
                0.0,  # standard atmospheric pressure
                0.0,  # standard temperature
                swe.FLG_SWIEPH,
            )
        except swe.Error as exc:
            return AstronomicalEvent(
                event_type=event_type,
                location=location,
                status=Status.UNAVAILABLE,
                reason=f"swisseph error: {exc}",
            )

        if res != 0:
            # res == -2 => object circumpolar (never rises/sets at this location).
            return AstronomicalEvent(
                event_type=event_type,
                location=location,
                status=Status.UNAVAILABLE,
                reason="no rise/set event for requested date/location (circumpolar)",
            )

        event_utc = self.julian_day_to_datetime(tret[0])
        event_local = event_utc.astimezone(tz)
        if event_local.date() != midnight.date():
            return AstronomicalEvent(
                event_type=event_type,
                location=location,
                status=Status.UNAVAILABLE,
                reason=f"{event_type.value} does not occur within requested local date",
            )
        return AstronomicalEvent(
            event_type=event_type,
            status=Status.AVAILABLE,
            datetime_utc=event_utc,
            datetime_local=event_local,
            location=location,
            source="swisseph",
        )

    # -- solar noon --------------------------------------------------------
    def solar_noon(self, d: Union[date, datetime], location: Location) -> AstronomicalEvent:
        rise = self.sunrise(d, location)
        sett = self.sunset(d, location)
        if rise.status is not Status.AVAILABLE or sett.status is not Status.AVAILABLE:
            return AstronomicalEvent(
                event_type=EventType.SOLAR_NOON,
                location=location,
                status=Status.UNAVAILABLE,
                reason="solar noon requires both sunrise and sunset",
            )
        tz = ZoneInfo(location.timezone)
        mid_utc = rise.datetime_utc + (sett.datetime_utc - rise.datetime_utc) / 2
        return AstronomicalEvent(
            event_type=EventType.SOLAR_NOON,
            status=Status.AVAILABLE,
            datetime_utc=mid_utc,
            datetime_local=mid_utc.astimezone(tz),
            location=location,
            source="swisseph",
        )

    # -- solar transit -----------------------------------------------------
    def solar_transit(self, d: Union[date, datetime], location: Location) -> AstronomicalEvent:
        """True solar transit (upper meridian transit) via ``rise_trans``.

        Distinct from :meth:`solar_noon`, which is the midpoint of sunrise and
        sunset. The two differ by up to ~16 minutes (equation of time). This is
        the quantity Abhijit and future Muhurta windows should use.
        """
        tz = ZoneInfo(location.timezone)
        midnight = self._local_midnight(d, tz)
        jd_start = self.julian_day(midnight)

        try:
            res, tret = swe.rise_trans(
                jd_start,
                swe.SUN,
                swe.CALC_MTRANSIT,
                (location.longitude, location.latitude, location.elevation),
                0.0,
                0.0,
                swe.FLG_SWIEPH,
            )
        except swe.Error as exc:
            return AstronomicalEvent(
                event_type=EventType.SOLAR_TRANSIT,
                location=location,
                status=Status.UNAVAILABLE,
                reason=f"swisseph error: {exc}",
            )

        if res != 0:
            return AstronomicalEvent(
                event_type=EventType.SOLAR_TRANSIT,
                location=location,
                status=Status.UNAVAILABLE,
                reason="no solar transit for requested date/location",
            )

        event_utc = self.julian_day_to_datetime(tret[0])
        event_local = event_utc.astimezone(tz)
        if event_local.date() != midnight.date():
            return AstronomicalEvent(
                event_type=EventType.SOLAR_TRANSIT,
                location=location,
                status=Status.UNAVAILABLE,
                reason="solar transit does not occur within requested local date",
            )
        return AstronomicalEvent(
            event_type=EventType.SOLAR_TRANSIT,
            status=Status.AVAILABLE,
            datetime_utc=event_utc,
            datetime_local=event_local,
            location=location,
            source="swisseph",
        )

    # -- raw sidereal longitude from a Julian Day --------------------------
    def sidereal_longitude_from_jd(self, jd_ut: float, body: str) -> float:
        """Sidereal longitude (deg, [0, 360)) for ``body`` at a UT Julian Day.

        Additive helper for Panchanga transition bisection (Phase 1B): the
        limb boundaries are found by iterating Julian Day, so this bypasses the
        datetime round-trip. Uses the same sidereal flag + ayanamsa as every
        other longitude in this engine. Does not change any Phase 1A behavior.

        ``body`` is ``"sun"`` or ``"moon"``.
        """
        body_id = {"sun": swe.SUN, "moon": swe.MOON}[body]
        res = swe.calc_ut(jd_ut, body_id, swe.FLG_SWIEPH | swe.FLG_SIDEREAL)
        return res[0][0] % 360.0

    # -- helpers -----------------------------------------------------------
    @staticmethod
    def _norm(longitude: float) -> float:
        return longitude % 360.0

    @staticmethod
    def _local_midnight(d: Union[date, datetime], tz: ZoneInfo) -> datetime:
        if isinstance(d, datetime):
            local = d.astimezone(tz) if d.tzinfo is not None else d.replace(tzinfo=tz)
        else:
            local = datetime.combine(d, time.min, tzinfo=tz)
        return local.replace(hour=0, minute=0, second=0, microsecond=0)
