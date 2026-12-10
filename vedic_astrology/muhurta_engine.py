"""
Muhurta / Time-Window Calculation Engine (SPEC 8 Phase 1C)
============================================================
Deterministic time-window calculations built on the frozen Phase 1A
astronomical foundation. This is a calculation layer only: it computes the
traditional time windows for a location/date; it does NOT judge auspiciousness
for a person, recommend remedies, or produce personalized advice.

Winds computed: Rahu Kalam, Yamaganda, Gulika, Abhijit Muhurta, Brahma
Muhurta. Hora and Choghadiya are deferred (see report) — they carry their own
convention forks and are not required by the core scope.

Conventions (all documented in provenance):
- Rahu Kalam / Yamaganda / Gulika: the daylight interval (sunrise→sunset) is
  divided into 8 equal segments; the inauspicious period occupies one segment
  chosen by weekday (1-indexed tables below, Drik-Panchang convention).
- Abhijit Muhurta: the 8th of 15 equal muhurtas of the daylight interval
  (sunrise→sunset). Its centre is the daylight midpoint, which equals the
  Phase 1A ``solar_noon`` midpoint and differs from the true solar transit by
  the equation of time (<= ~16 min). True transit is exposed separately.
- Brahma Muhurta: the second muhurta before sunrise (fixed 48-min muhurta),
  i.e. [sunrise - 96 min, sunrise - 48 min]. The final pre-sunrise muhurta is
  Pratah Sandhya, not Brahma Muhurta. (A minority convention uses
  [sunrise - 48 min, sunrise]; this engine does not use it.)
- Weekday: local civil-date weekday (midnight boundary), same as Phase 1B Vara.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from enum import Enum
from typing import Optional, Union

from zoneinfo import ZoneInfo

from .astronomical import AstronomicalEngine, AstronomicalEvent, Location, Status

# Weekday -> segment index (1-indexed) of the 8-part daylight interval.
# Keys are Python datetime.weekday() (0=Monday ... 6=Sunday).
_RAHU_KALAM_SEGMENT = {0: 2, 1: 7, 2: 5, 3: 6, 4: 4, 5: 3, 6: 8}
_YAMAGANDA_SEGMENT = {0: 4, 1: 3, 2: 2, 3: 1, 4: 7, 5: 6, 6: 5}
_GULIKA_SEGMENT = {0: 6, 1: 5, 2: 4, 3: 3, 4: 2, 5: 1, 6: 7}

_MUHURTA_MINUTES = 48.0  # fixed muhurta (1/30 of a day) for Brahma Muhurta


class WindowType(str, Enum):
    RAHU_KALAM = "rahu_kalam"
    YAMAGANDA = "yamaganda"
    GULIKA = "gulika"
    ABHIJIT = "abhijit"
    BRAHMA_MUHURTA = "brahma_muhurta"


@dataclass(frozen=True)
class MuhurtaWindow:
    window_type: WindowType
    status: Status
    start_utc: Optional[datetime]
    end_utc: Optional[datetime]
    start_local: Optional[datetime]
    end_local: Optional[datetime]
    convention: str
    provenance: str
    reason: Optional[str] = None


@dataclass(frozen=True)
class MuhurtaResult:
    location: Location
    local_date: date
    weekday: int  # 0=Monday
    sunrise: AstronomicalEvent
    sunset: AstronomicalEvent
    solar_transit: AstronomicalEvent
    rahu_kalam: MuhurtaWindow
    yamaganda: MuhurtaWindow
    gulika: MuhurtaWindow
    abhijit: MuhurtaWindow
    brahma_muhurta: MuhurtaWindow


class MuhurtaEngine:
    """Deterministic Muhurta time-window calculation."""

    def __init__(self, ayanamsa: str = "lahiri"):
        self.astro = AstronomicalEngine(ayanamsa=ayanamsa)

    # -- helpers -----------------------------------------------------------
    @staticmethod
    def _local(d: Union[date, datetime], location: Location) -> datetime:
        tz = ZoneInfo(location.timezone)
        if isinstance(d, datetime):
            if d.tzinfo is None:
                raise ValueError("datetime must be timezone-aware")
            return d.astimezone(tz)
        return datetime.combine(d, time.min, tzinfo=tz)

    @staticmethod
    def _unavailable(
        window_type: WindowType, convention: str, reason: str
    ) -> MuhurtaWindow:
        return MuhurtaWindow(
            window_type=window_type,
            status=Status.UNAVAILABLE,
            start_utc=None,
            end_utc=None,
            start_local=None,
            end_local=None,
            convention=convention,
            provenance=reason,
            reason=reason,
        )

    @staticmethod
    def _available(
        window_type: WindowType,
        start_utc: datetime,
        end_utc: datetime,
        location: Location,
        convention: str,
        provenance: str,
    ) -> MuhurtaWindow:
        tz = ZoneInfo(location.timezone)
        return MuhurtaWindow(
            window_type=window_type,
            status=Status.AVAILABLE,
            start_utc=start_utc,
            end_utc=end_utc,
            start_local=start_utc.astimezone(tz),
            end_local=end_utc.astimezone(tz),
            convention=convention,
            provenance=provenance,
        )

    def _day_segment_window(
        self,
        window_type: WindowType,
        sunrise: AstronomicalEvent,
        sunset: AstronomicalEvent,
        weekday: int,
        segment: int,
        location: Location,
        weekday_name: str,
    ) -> MuhurtaWindow:
        convention = "daylight divided into 8 equal segments; inauspicious segment by weekday (Drik Panchang)"
        if sunrise.status is not Status.AVAILABLE or sunset.status is not Status.AVAILABLE:
            return self._unavailable(
                window_type, convention, "sunrise or sunset unavailable at this latitude/date"
            )
        day_len = sunset.datetime_utc - sunrise.datetime_utc
        seg_len = day_len / 8
        start_utc = sunrise.datetime_utc + seg_len * (segment - 1)
        end_utc = sunrise.datetime_utc + seg_len * segment
        tz = ZoneInfo(location.timezone)
        provenance = (
            f"daylight[{sunrise.datetime_local.strftime('%H:%M')}-"
            f"{sunset.datetime_local.strftime('%H:%M')} {location.timezone}] /8; "
            f"segment {segment}/8; weekday={weekday_name}"
        )
        return self._available(
            window_type, start_utc, end_utc, location, convention, provenance
        )

    def _abhijit(
        self,
        sunrise: AstronomicalEvent,
        sunset: AstronomicalEvent,
        location: Location,
    ) -> MuhurtaWindow:
        convention = "8th of 15 equal muhurtas of daylight; centre = daylight midpoint (not true transit)"
        if sunrise.status is not Status.AVAILABLE or sunset.status is not Status.AVAILABLE:
            return self._unavailable(
                WindowType.ABHIJIT, convention, "sunrise or sunset unavailable"
            )
        day_len = sunset.datetime_utc - sunrise.datetime_utc
        muhurta = day_len / 15
        start_utc = sunrise.datetime_utc + muhurta * 7
        end_utc = sunrise.datetime_utc + muhurta * 8
        provenance = (
            f"muhurta={day_len.total_seconds() / 15:.0f}s; 8th of 15; "
            f"centre=midpoint(sunrise,sunset)"
        )
        return self._available(
            WindowType.ABHIJIT, start_utc, end_utc, location, convention, provenance
        )

    def _brahma_muhurta(
        self, sunrise: AstronomicalEvent, location: Location
    ) -> MuhurtaWindow:
        convention = (
            "second muhurta before sunrise (fixed muhurta of 48 min): "
            "[sunrise - 96 min, sunrise - 48 min]"
        )
        if sunrise.status is not Status.AVAILABLE:
            return self._unavailable(
                WindowType.BRAHMA_MUHURTA, convention, "sunrise unavailable"
            )
        start_utc = sunrise.datetime_utc - timedelta(minutes=2 * _MUHURTA_MINUTES)
        end_utc = sunrise.datetime_utc - timedelta(minutes=_MUHURTA_MINUTES)
        provenance = (
            "2nd muhurta before sunrise (the final pre-sunrise muhurta is Pratah "
            "Sandhya); [sunrise-96min, sunrise-48min]"
        )
        return self._available(
            WindowType.BRAHMA_MUHURTA, start_utc, end_utc, location, convention, provenance
        )

    # -- main entry --------------------------------------------------------
    def calculate(self, d: Union[date, datetime], location: Location) -> MuhurtaResult:
        local = self._local(d, location)
        local_date = local.date()
        weekday = local_date.weekday()

        sunrise = self.astro.sunrise(local_date, location)
        sunset = self.astro.sunset(local_date, location)
        solar_transit = self.astro.solar_transit(local_date, location)

        weekday_name = [
            "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday",
        ][weekday]

        rahu_kalam = self._day_segment_window(
            WindowType.RAHU_KALAM, sunrise, sunset, weekday,
            _RAHU_KALAM_SEGMENT[weekday], location, weekday_name,
        )
        yamaganda = self._day_segment_window(
            WindowType.YAMAGANDA, sunrise, sunset, weekday,
            _YAMAGANDA_SEGMENT[weekday], location, weekday_name,
        )
        gulika = self._day_segment_window(
            WindowType.GULIKA, sunrise, sunset, weekday,
            _GULIKA_SEGMENT[weekday], location, weekday_name,
        )
        abhijit = self._abhijit(sunrise, sunset, location)
        brahma_muhurta = self._brahma_muhurta(sunrise, location)

        return MuhurtaResult(
            location=location,
            local_date=local_date,
            weekday=weekday,
            sunrise=sunrise,
            sunset=sunset,
            solar_transit=solar_transit,
            rahu_kalam=rahu_kalam,
            yamaganda=yamaganda,
            gulika=gulika,
            abhijit=abhijit,
            brahma_muhurta=brahma_muhurta,
        )
