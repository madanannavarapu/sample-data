"""
Panchanga Calculation Engine (SPEC 8 Phase 1B)
================================================
Deterministic calculation of the five Panchanga limbs (Vara, Tithi, Nakshatra,
Yoga, Karana) plus their exact start/end transitions, built on top of the
Phase 1A astronomical foundation.

This module calculates Panchanga facts and time boundaries only. It does NOT
interpret them: no remedies, no recommendations, no Muhurta selection, no
Dasha/SPEC 5-7 integration.

Conventions
-----------
- All angular quantities are sidereal (Lahiri ayanamsa), normalized to [0, 360).
- Tithi / Karana: geocentric Moon-Sun separation ``(Moon - Sun) mod 360``.
  Tithi spans 12 deg; Karana spans 6 deg (half-Tithi).
- Nakshatra: Moon sidereal longitude; 13 deg 20' (360/27) each, 4 padas each.
- Yoga: ``(Sun + Moon) mod 360``; 13 deg 20' (360/27) each.
- Vara: local civil weekday at the requested datetime, using the location's
  IANA timezone and a **midnight-to-midnight** civil-day boundary. (Some
  traditions use a sunrise boundary; this engine documents midnight and does
  not silently switch.)
- Transitions: exact crossing times found by bisection on the (monotonic)
  limb angle over a bracketed window. Precision ~0.1 s.

Ayanamsa note: Tithi and Karana are ayanamsa-independent (the Moon-Sun
difference cancels the ayanamsa); Nakshatra and Yoga are ayanamsa-dependent.
All four are computed sidereal for consistency.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timezone
from typing import Callable, Optional, Union

from zoneinfo import ZoneInfo

from .astronomical import AstronomicalEngine, AstronomicalEvent, Location
from .constants import (
    Nakshatra,
    Tithi,
    KARANA_FIXED_INDICES,
    KARANA_NAMES,
    NAKSHATRA_NAMES,
    PANCHANGA_YOGA_NAMES,
    TITHI_NAMES,
    VARA_NAMES,
)

# ---------------------------------------------------------------------------
# Span constants (degrees)
# ---------------------------------------------------------------------------
SPAN_TITHI = 12.0
SPAN_KARANA = 6.0
SPAN_NAKSHATRA = 360.0 / 27.0  # 13 deg 20'
SPAN_PADA = SPAN_NAKSHATRA / 4.0  # 3 deg 20'
SPAN_YOGA = 360.0 / 27.0  # 13 deg 20'

# Transition search window (days before/after the requested instant) and
# bisection tolerance (days; ~0.086 s at 1e-6).
_WINDOW_DAYS = 2.0
_TOL_JD = 1e-6


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class TithiInfo:
    number: int  # 1-30
    name: str
    paksha: str  # "Shukla" | "Krishna"
    start_utc: datetime
    end_utc: datetime


@dataclass(frozen=True)
class NakshatraInfo:
    number: int  # 1-27
    name: str
    pada: int  # 1-4
    start_utc: datetime
    end_utc: datetime


@dataclass(frozen=True)
class YogaInfo:
    number: int  # 1-27
    name: str
    start_utc: datetime
    end_utc: datetime


@dataclass(frozen=True)
class KaranaInfo:
    number: int  # 1-60
    name: str
    kind: str  # "fixed" | "movable"
    start_utc: datetime
    end_utc: datetime


@dataclass(frozen=True)
class VaraInfo:
    weekday: int  # 0=Monday (Python convention)
    name: str


@dataclass(frozen=True)
class PanchangaResult:
    datetime_utc: datetime
    location: Location
    vara: VaraInfo
    tithi: TithiInfo
    nakshatra: NakshatraInfo
    yoga: YogaInfo
    karana: KaranaInfo
    sunrise: Optional[AstronomicalEvent]
    sunset: Optional[AstronomicalEvent]
    moonrise: Optional[AstronomicalEvent]
    moonset: Optional[AstronomicalEvent]
    solar_transit: Optional[AstronomicalEvent]


# ---------------------------------------------------------------------------
# Engine
# ---------------------------------------------------------------------------

class PanchangaEngine:
    """Deterministic Panchanga limb + transition calculation."""

    def __init__(self, ayanamsa: str = "lahiri"):
        self.astro = AstronomicalEngine(ayanamsa=ayanamsa)

    # -- sidereal longitudes ----------------------------------------------
    def _moon_sun(self, jd: float) -> tuple[float, float]:
        moon = self.astro.sidereal_longitude_from_jd(jd, "moon")
        sun = self.astro.sidereal_longitude_from_jd(jd, "sun")
        return moon, sun

    def _tithi_angle(self, jd: float) -> float:
        moon, sun = self._moon_sun(jd)
        return (moon - sun) % 360.0

    def _nakshatra_angle(self, jd: float) -> float:
        return self.astro.sidereal_longitude_from_jd(jd, "moon")

    def _yoga_angle(self, jd: float) -> float:
        moon, sun = self._moon_sun(jd)
        return (sun + moon) % 360.0

    # -- transition bisection ---------------------------------------------
    @staticmethod
    def _lift(target_abs: float, a0: float) -> float:
        t = target_abs % 360.0
        while t < a0:
            t += 360.0
        while t >= a0 + 360.0:
            t -= 360.0
        return t

    def _crossing(
        self,
        angle_fn: Callable[[float], float],
        target_abs: float,
        a0: float,
        jd_lo: float,
        jd_hi: float,
    ) -> float:
        target_u = self._lift(target_abs, a0)

        def f(jd: float) -> float:
            a = angle_fn(jd)
            while a - a0 > 180.0:
                a -= 360.0
            while a - a0 < -180.0:
                a += 360.0
            return a - target_u

        f_lo = f(jd_lo)
        f_hi = f(jd_hi)
        if f_lo > 0.0 or f_hi < 0.0:
            raise ValueError(
                f"transition target {target_abs} not bracketed in search window"
            )
        lo, hi = jd_lo, jd_hi
        while hi - lo > _TOL_JD:
            mid = (lo + hi) / 2.0
            if f(mid) < 0.0:
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2.0

    def _segment_bounds(
        self, angle_fn: Callable[[float], float], span: float, jd_req: float
    ) -> tuple[float, float, int]:
        jd_lo = jd_req - _WINDOW_DAYS
        jd_hi = jd_req + _WINDOW_DAYS
        raw = angle_fn(jd_req)
        seg_idx = int(raw / span)
        a0 = angle_fn(jd_lo)
        start_jd = self._crossing(angle_fn, seg_idx * span, a0, jd_lo, jd_hi)
        end_jd = self._crossing(angle_fn, (seg_idx + 1) * span, a0, jd_lo, jd_hi)
        return start_jd, end_jd, seg_idx

    # -- limb calculations ------------------------------------------------
    def calculate(self, dt: datetime, location: Location) -> PanchangaResult:
        if dt.tzinfo is None:
            raise ValueError("datetime must be timezone-aware")
        utc = dt.astimezone(timezone.utc)
        jd = self.astro.julian_day(utc)
        tz = ZoneInfo(location.timezone)
        local = dt.astimezone(tz)
        local_date = local.date()

        # Vara (local civil weekday, midnight boundary)
        vara = VaraInfo(weekday=local.weekday(), name=VARA_NAMES[local.weekday()])

        # Tithi
        moon, sun = self._moon_sun(jd)
        diff = (moon - sun) % 360.0
        tithi_number = int(diff / SPAN_TITHI) + 1
        paksha = "Shukla" if tithi_number <= 15 else "Krishna"
        t_start, t_end, _ = self._segment_bounds(self._tithi_angle, SPAN_TITHI, jd)
        tithi = TithiInfo(
            number=tithi_number,
            name=TITHI_NAMES[Tithi(tithi_number)],
            paksha=paksha,
            start_utc=self.astro.julian_day_to_datetime(t_start),
            end_utc=self.astro.julian_day_to_datetime(t_end),
        )

        # Nakshatra
        n_idx = int(moon / SPAN_NAKSHATRA)
        pada = int((moon % SPAN_NAKSHATRA) / SPAN_PADA) + 1
        n_start, n_end, _ = self._segment_bounds(self._nakshatra_angle, SPAN_NAKSHATRA, jd)
        nakshatra = NakshatraInfo(
            number=n_idx + 1,
            name=NAKSHATRA_NAMES[Nakshatra(n_idx)],
            pada=pada,
            start_utc=self.astro.julian_day_to_datetime(n_start),
            end_utc=self.astro.julian_day_to_datetime(n_end),
        )

        # Yoga
        y_idx = int((sun + moon) % 360.0 / SPAN_YOGA)
        y_start, y_end, _ = self._segment_bounds(self._yoga_angle, SPAN_YOGA, jd)
        yoga = YogaInfo(
            number=y_idx + 1,
            name=PANCHANGA_YOGA_NAMES[y_idx],
            start_utc=self.astro.julian_day_to_datetime(y_start),
            end_utc=self.astro.julian_day_to_datetime(y_end),
        )

        # Karana
        k_number = int(diff / SPAN_KARANA) + 1
        k_start, k_end, _ = self._segment_bounds(self._tithi_angle, SPAN_KARANA, jd)
        karana = KaranaInfo(
            number=k_number,
            name=KARANA_NAMES[k_number - 1],
            kind="fixed" if k_number in KARANA_FIXED_INDICES else "movable",
            start_utc=self.astro.julian_day_to_datetime(k_start),
            end_utc=self.astro.julian_day_to_datetime(k_end),
        )

        # Astronomical events for the same local civil date
        sunrise = self.astro.sunrise(local_date, location)
        sunset = self.astro.sunset(local_date, location)
        moonrise = self.astro.moonrise(local_date, location)
        moonset = self.astro.moonset(local_date, location)
        solar_transit = self.astro.solar_transit(local_date, location)

        return PanchangaResult(
            datetime_utc=utc,
            location=location,
            vara=vara,
            tithi=tithi,
            nakshatra=nakshatra,
            yoga=yoga,
            karana=karana,
            sunrise=sunrise,
            sunset=sunset,
            moonrise=moonrise,
            moonset=moonset,
            solar_transit=solar_transit,
        )
