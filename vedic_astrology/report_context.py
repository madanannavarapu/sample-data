"""
Shared report context (SPEC 8 Phase 3 P1).
==========================================
Additive foundation for the future ``/api/report``: calculates the shared
birth-derived inputs ONCE using the existing engines, so later layers can
reuse them instead of recomputing per endpoint.

Timezone semantics (deliberate, not an oversight): the natal engines
(BirthChart and everything downstream of it) treat ``birth_datetime`` as a
naive wall-clock value, exactly as ``POST /api/generate-chart`` does today.
``ReportInput.timezone`` is validated eagerly but does NOT alter chart math;
it is carried for the SPEC 8 consumers (birth facts, panchanga, procedures)
that require an explicit IANA zone. Unifying the two conventions is out of
scope for P1.

Nothing here duplicates engine logic: every shared value comes from the
authoritative engine call, and engine failures propagate instead of
becoming silent empty results.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .charts import BirthChart, BirthChartData
from .constants import Planet
from .dasha import AntardashaPeriod, DashaPeriod, VimshottariDasha
from .doshas import DoshaDetector, DoshaResult
from .nakshatras import NakshatraCalculator, NakshatraData
from .yogas import YogaDetector, YogaResult

_DATETIME_FORMAT = "%Y-%m-%dT%H:%M"


@dataclass(frozen=True)
class ReportInput:
    """Normalized birth input. Datetime stays naive on purpose (see module
    docstring); timezone is required and validated for SPEC 8 consumers."""

    birth_datetime: datetime
    latitude: float
    longitude: float
    timezone: str
    place_name: str = "Unknown"

    def __post_init__(self) -> None:
        if not -90.0 <= self.latitude <= 90.0:
            raise ValueError(f"latitude out of range [-90, 90]: {self.latitude}")
        if not -180.0 <= self.longitude <= 180.0:
            raise ValueError(f"longitude out of range [-180, 180]: {self.longitude}")
        try:
            ZoneInfo(self.timezone)
        except (ZoneInfoNotFoundError, TypeError, ValueError) as exc:
            raise ValueError(f"unknown IANA timezone: {self.timezone}") from exc


@dataclass(frozen=True)
class ReportContext:
    """Shared calculation results. Every field holds the authoritative engine
    output object (no copies, no re-derivation); current dasha entries are
    members of ``mahadashas``."""

    input: ReportInput
    chart: BirthChartData
    mahadashas: List[DashaPeriod]
    current_mahadasha: Optional[DashaPeriod]
    current_antardasha: Optional[AntardashaPeriod]
    moon_nakshatra: NakshatraData
    yogas: List[YogaResult]
    doshas: List[DoshaResult]
    meta: Dict[str, str] = field(default_factory=lambda: {"ayanamsa": "lahiri"})


def build_report_context(
    birth_datetime: str,
    latitude: float,
    longitude: float,
    timezone: str,
    place_name: str = "Unknown",
) -> ReportContext:
    """Build the shared context. Raises ValueError on invalid input;
    engine failures propagate unchanged (never coerced to empty results)."""
    try:
        birth_dt = datetime.strptime(birth_datetime, _DATETIME_FORMAT)
    except (ValueError, TypeError) as exc:
        raise ValueError("birth_datetime must be formatted as YYYY-MM-DDTHH:MM") from exc
    try:
        lat = float(latitude)
        lon = float(longitude)
    except (TypeError, ValueError) as exc:
        raise ValueError("latitude/longitude must be numbers") from exc
    if not timezone or not str(timezone).strip():
        raise ValueError("timezone is required (IANA name, e.g. Asia/Kolkata)")

    norm = ReportInput(
        birth_datetime=birth_dt,
        latitude=lat,
        longitude=lon,
        timezone=str(timezone),
        place_name=place_name or "Unknown",
    )

    # Convert local birth time to UTC for astronomical calculations.
    # BirthChart uses Swiss Ephemeris which expects UT.
    _local_dt = norm.birth_datetime.replace(tzinfo=ZoneInfo(norm.timezone))
    _utc_dt = _local_dt.astimezone(ZoneInfo("UTC")).replace(tzinfo=None)
    chart = BirthChart().generate_chart(
        _utc_dt, norm.latitude, norm.longitude, norm.place_name
    )
    moon_pos = chart.planet_positions.get(Planet.MOON)
    if moon_pos is None:
        raise RuntimeError("BirthChart produced no Moon position; cannot derive dasha/nakshatra")

    dasha_calc = VimshottariDasha()
    mahadashas = dasha_calc.calculate_mahadashas(
        norm.birth_datetime, moon_pos.longitude, moon_pos.nakshatra
    )
    moon_nakshatra = NakshatraCalculator().get_nakshatra_from_longitude(moon_pos.longitude)
    current_md = dasha_calc.get_current_dasha(mahadashas)
    current_ad = dasha_calc.get_current_antardasha(current_md) if current_md else None
    yogas = YogaDetector().detect_all_yogas(chart)
    saturn_pos = chart.planet_positions.get(Planet.SATURN)
    doshas = DoshaDetector().detect_all_doshas(
        chart,
        saturn_sign=saturn_pos.sign if saturn_pos else None,
        saturn_retrograde=saturn_pos.retrograde if saturn_pos else False,
    )

    return ReportContext(
        input=norm,
        chart=chart,
        mahadashas=mahadashas,
        current_mahadasha=current_md,
        current_antardasha=current_ad,
        moon_nakshatra=moon_nakshatra,
        yogas=yogas,
        doshas=doshas,
    )
