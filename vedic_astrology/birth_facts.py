"""
Birth Facts Projection Layer (SPEC 8 Phase 1M)
===============================================
A thin, deterministic projection over the frozen engines. It exposes additional
birth-time facts required by future source-explicit rules, without rewriting any
calculation.

It answers: "What deterministic birth-time facts can the existing engines
establish?" It does NOT answer "what should this person do" — no
recommendation, no source claim, no auspiciousness interpretation.

Facts exposed:
- birth tithi / karana / yoga   -> PanchangaEngine (direct reuse)
- birth nakshatra / pada        -> PanchangaEngine Moon nakshatra (same sidereal
                                   Lahiri value as the chart)
- gandanta status               -> sidereal Moon longitude + explicit junction
                                   definition (3 water-to-fire junctions)
- abhukta mula status           -> conservative: "unknown" (the Phase 1L-flagged
                                   "Abhukta Mula == Mula Pada 1" equivalence is
                                   NOT silently assumed)
- sankranti status              -> sidereal Sun longitude + deterministic
                                   30-degree ingress calculation

Deferred: eclipse (a separate astronomical feature; not smuggled in here).

Conventions: sidereal (Lahiri) longitudes, normalized [0, 360).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional

from .astronomical import AstronomicalEngine, Location
from .constants import Nakshatra, Rashi
from .panchanga_engine import PanchangaEngine, KaranaInfo, TithiInfo, YogaInfo


# ---------------------------------------------------------------------------
# Gandanta junction definition (explicit boundaries)
# ---------------------------------------------------------------------------
# Three classical water-sign -> fire-sign junctions (sidereal, Lahiri):
#   Cancer(ends 120°) -> Leo(starts 120°)
#   Scorpio(ends 240°) -> Sagittarius(starts 240°)
#   Pisces(ends 360°) -> Aries(starts 0°)
# Each Gandanta interval spans one pada (3°20' = 10/3°) on each side of the
# junction.
_GANDANTA_JUNCTIONS = (
    ("cancer_leo", 120.0),
    ("scorpio_sagittarius", 240.0),
    ("pisces_aries", 360.0),
)
_GANDANTA_HALF_WIDTH_DEG = 10.0 / 3.0

# Sankranti tolerance: Sun within this many degrees of a sign ingress is
# "at" the ingress (~half a day of mean solar motion).
_SANKRANTI_TOLERANCE_DEG = 0.5


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class GandantaStatus:
    is_gandanta: bool
    junction: Optional[str]  # "cancer_leo" | "scorpio_sagittarius" | "pisces_aries"
    longitude: float
    boundary_start: Optional[float]
    boundary_end: Optional[float]
    source: str = "sidereal Moon longitude + explicit Gandanta junction definition (Lahiri)"


@dataclass(frozen=True)
class AbhuktaMulaStatus:
    status: str  # "unknown" — no verified definition in the repository
    reason: str
    nakshatra_is_mula: bool
    pada: int
    source: str = "Moon sidereal nakshatra/pada; 'Abhukta Mula' definition not established"


@dataclass(frozen=True)
class SankrantiStatus:
    is_sankranti: bool
    ingress_longitude: float
    ingress_sign: Rashi
    sun_longitude: float
    distance_to_ingress: float
    source: str = "sidereal Sun longitude + deterministic 30-degree ingress (Lahiri)"


@dataclass(frozen=True)
class BirthFacts:
    datetime_utc: datetime
    location: Location
    tithi: TithiInfo
    tithi_part: int
    karana: KaranaInfo
    yoga: YogaInfo
    nakshatra: Nakshatra
    pada: int
    gandanta: GandantaStatus
    abhukta_mula: AbhuktaMulaStatus
    sankranti: SankrantiStatus


# ---------------------------------------------------------------------------
# Derived facts (pure functions, testable with exact longitudes)
# ---------------------------------------------------------------------------

def compute_gandanta(moon_longitude: float) -> GandantaStatus:
    lon = moon_longitude % 360.0
    for name, junction in _GANDANTA_JUNCTIONS:
        diff = abs(lon - junction)
        diff = min(diff, 360.0 - diff)
        if diff <= _GANDANTA_HALF_WIDTH_DEG:
            start = (junction - _GANDANTA_HALF_WIDTH_DEG) % 360.0
            end = (junction + _GANDANTA_HALF_WIDTH_DEG) % 360.0
            return GandantaStatus(
                is_gandanta=True,
                junction=name,
                longitude=lon,
                boundary_start=start,
                boundary_end=end,
            )
    return GandantaStatus(
        is_gandanta=False,
        junction=None,
        longitude=lon,
        boundary_start=None,
        boundary_end=None,
    )


def compute_abhukta_mula(nakshatra: Nakshatra, pada: int) -> AbhuktaMulaStatus:
    return AbhuktaMulaStatus(
        status="unknown",
        reason=(
            "'Abhukta Mula' has no verified deterministic definition in this "
            "repository; the underlying facts (Mula nakshatra, pada) are exposed "
            "but are NOT equated to 'Abhukta Mula'."
        ),
        nakshatra_is_mula=(nakshatra is Nakshatra.MULA),
        pada=pada,
    )


def compute_sankranti(sun_longitude: float) -> SankrantiStatus:
    lon = sun_longitude % 360.0
    nearest = round(lon / 30.0)
    ingress = (nearest * 30.0) % 360.0
    diff = abs(lon - ingress)
    diff = min(diff, 360.0 - diff)
    sign_index = int(nearest) % 12
    return SankrantiStatus(
        is_sankranti=(diff <= _SANKRANTI_TOLERANCE_DEG),
        ingress_longitude=ingress,
        ingress_sign=Rashi(sign_index),
        sun_longitude=lon,
        distance_to_ingress=diff,
    )


def compute_tithi_part(
    birth_utc: datetime, tithi_start_utc: datetime, tithi_end_utc: datetime
) -> int:
    """Position of the birth instant within the active Tithi, in six equal parts.

    ``fraction = (birth - start) / (end - start)``; ``part = floor(fraction*6)+1``
    clamped to [1, 6]. At the exact start, part == 1; at the exact end, part == 6
    (never 7 — the next tithi becomes active at the transition per the
    PanchangaEngine convention).
    """
    duration = (tithi_end_utc - tithi_start_utc).total_seconds()
    if duration <= 0:
        return 1
    elapsed = (birth_utc - tithi_start_utc).total_seconds()
    fraction = max(0.0, min(1.0, elapsed / duration))
    # epsilon absorbs floating-point noise at exact 1/6 boundaries
    part = int(fraction * 6.0 + 1e-9) + 1
    return max(1, min(6, part))


# ---------------------------------------------------------------------------
# Factory
# ---------------------------------------------------------------------------

def build_birth_facts(dt: datetime, location: Location) -> BirthFacts:
    """Project birth-time facts from the frozen engines (no recalculation)."""
    panchanga = PanchangaEngine().calculate(dt, location)
    astro = AstronomicalEngine()
    jd = astro.julian_day(dt)
    moon_long = astro.sidereal_longitude_from_jd(jd, "moon")
    sun_long = astro.sidereal_longitude_from_jd(jd, "sun")

    nakshatra = Nakshatra(panchanga.nakshatra.number - 1)
    pada = panchanga.nakshatra.pada
    tithi_part = compute_tithi_part(
        panchanga.datetime_utc,
        panchanga.tithi.start_utc,
        panchanga.tithi.end_utc,
    )

    return BirthFacts(
        datetime_utc=dt.astimezone(timezone.utc),
        location=location,
        tithi=panchanga.tithi,
        tithi_part=tithi_part,
        karana=panchanga.karana,
        yoga=panchanga.yoga,
        nakshatra=nakshatra,
        pada=pada,
        gandanta=compute_gandanta(moon_long),
        abhukta_mula=compute_abhukta_mula(nakshatra, pada),
        sankranti=compute_sankranti(sun_long),
    )
