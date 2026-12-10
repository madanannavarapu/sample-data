"""
Panchanga Context Projection (SPEC 8 Phase 1E)
================================================
A thin, immutable projection over the frozen SPEC 8 engines. It does NOT
recalculate anything — it repackages the already-computed results of
PanchangaEngine and MuhurtaEngine so downstream layers can read a single,
provenance-bearing context object.

It also establishes the temporal-rule boundary: the point where calculated
Panchanga facts may (or may not) become source-grounded procedure rules.

Architectural separation (must never collapse):
  1. calculated Panchanga fact   (e.g. vara = "Friday")
  2. source-grounded temporal rule  (a chapter/verse-locatable instruction)
  3. planetary association       (planet <-> weekday, NOT an instruction)
  4. procedure instruction       (an explicit "do X on day Y" instruction)
  5. LLM explanation             (post-hoc natural-language of a fired rule)

Phase 1E finding (see VaraRuleAdapter): remedies.py `days` is a planetary
association and `fasting_days` carries no chapter/verse locator, so NO
validated Vara procedure rule exists. The adapter therefore returns
NO_VALIDATED_RULE — a valid result, preferred over invented semantics.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Optional

from .astronomical import AstronomicalEvent, Location
from .muhurta_engine import MuhurtaEngine, MuhurtaWindow
from .panchanga_engine import (
    PanchangaEngine,
    KaranaInfo,
    NakshatraInfo,
    TithiInfo,
    VaraInfo,
    YogaInfo,
)


class EvidenceStatus(str, Enum):
    SOURCED = "sourced"
    PROVISIONAL = "provisional"
    NONE = "none"


@dataclass(frozen=True)
class PanchangaContext:
    """Immutable projection of the frozen Panchanga + Muhurta engine outputs."""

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
    rahu_kalam: Optional[MuhurtaWindow]
    yamaganda: Optional[MuhurtaWindow]
    gulika: Optional[MuhurtaWindow]
    abhijit: Optional[MuhurtaWindow]
    brahma_muhurta: Optional[MuhurtaWindow]


@dataclass(frozen=True)
class TemporalRuleResult:
    """Outcome of consulting the temporal-rule boundary for a calculated fact.

    ``status`` is ``"NO_VALIDATED_RULE"`` when no source-grounded rule exists.
    ``evidence_status`` is explicit (sourced / provisional / none). A missing
    ``source_locator`` is left None — never fabricated.
    """

    rule_id: Optional[str]
    status: str
    evidence_status: EvidenceStatus
    fact: str
    instruction: Optional[str]
    source: Optional[str]
    source_locator: Optional[str]
    convention: Optional[str]
    reason: str


def build_panchanga_context(dt: datetime, location: Location) -> PanchangaContext:
    """Assemble a PanchangaContext from the frozen engines (no recalculation).

    PanchangaEngine supplies the five limbs + astronomical events (sunrise,
    sunset, moonrise, moonset, solar transit). MuhurtaEngine supplies the
    time windows (Rahu Kalam, Yamaganda, Gulika, Abhijit, Brahma Muhurta).
    The two engines are invoked independently because each already computes
    the events it needs; sunrise/sunset/transit are taken once from the
    PanchangaEngine result.
    """
    panchanga = PanchangaEngine().calculate(dt, location)
    muhurta = MuhurtaEngine().calculate(dt, location)

    return PanchangaContext(
        datetime_utc=panchanga.datetime_utc,
        location=location,
        vara=panchanga.vara,
        tithi=panchanga.tithi,
        nakshatra=panchanga.nakshatra,
        yoga=panchanga.yoga,
        karana=panchanga.karana,
        sunrise=panchanga.sunrise,
        sunset=panchanga.sunset,
        moonrise=panchanga.moonrise,
        moonset=panchanga.moonset,
        solar_transit=panchanga.solar_transit,
        rahu_kalam=muhurta.rahu_kalam,
        yamaganda=muhurta.yamaganda,
        gulika=muhurta.gulika,
        abhijit=muhurta.abhijit,
        brahma_muhurta=muhurta.brahma_muhurta,
    )


class VaraRuleAdapter:
    """Temporal-rule boundary for Vara (weekday).

    Consults a (currently empty) registry of validated, source-grounded Vara
    rules. Phase 1E audit finding: ``remedies.py`` ``days`` is a planetary
    association (planet <-> weekday), not a procedure instruction, and
    ``fasting_days`` has no chapter/verse locator. Therefore no validated rule
    exists and this adapter returns NO_VALIDATED_RULE with evidence_status
    NONE — it never converts an association into an instruction.
    """

    def __init__(self):
        self._validated_rules = []  # Phase 1E: none exist

    def resolve_vara(self, ctx: PanchangaContext) -> TemporalRuleResult:
        fact = "vara={}".format(ctx.vara.name)
        if not self._validated_rules:
            return TemporalRuleResult(
                rule_id=None,
                status="NO_VALIDATED_RULE",
                evidence_status=EvidenceStatus.NONE,
                fact=fact,
                instruction=None,
                source=None,
                source_locator=None,
                convention=None,
                reason=(
                    "remedies.py `days` is a planetary association, not a "
                    "procedure instruction; `fasting_days` has no chapter/verse "
                    "locator. No source-grounded Vara rule exists."
                ),
            )

        # Future: match ctx.vara against self._validated_rules and return a
        # RULE_FIRED result with full provenance.
        raise NotImplementedError
