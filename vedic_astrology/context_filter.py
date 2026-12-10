"""
Context Filtering Layer (SPEC 5)
================================
Filters and re-ranks remedy candidates based on current astrological context.

Takes: RemedyCandidates from SPEC 4 + current context (dasha, transits, doshas, etc.)
Returns: List[FilteredCandidate] with feasibility, relevance, exclusion reasons.

Deterministic only. No LLM/agent logic.
"""

from typing import Dict, List, Optional, Set, Any, Tuple
from dataclasses import dataclass, field

from .constants import (
    Planet, Rashi, House,
    EXALTATION, DEBILITATION, MOOLATRIKONA,
    OWN_SIGNS, FRIENDLY_SIGNS, ENEMY_SIGNS,
)
from .remedy_router import RemedyCandidate
from .doshas import DoshaResult


# --- Constants ---

_KENDRA_HOUSES = {1, 4, 7, 10}
TriKONA_HOUSES = {1, 5, 9}
_DUSTHANA_HOUSES = {6, 8, 12}

_SEVERITY_ORDER = {"Severe": 3, "Moderate": 2, "Mild": 1}


# --- Data ---

@dataclass
class FilteringContext:
    """Current astrological context for filtering."""
    chart: Any  # BirthChartData
    current_md_planet: Optional[Planet] = None
    current_ad_planet: Optional[Planet] = None
    current_transits: Dict[Planet, Rashi] = field(default_factory=dict)
    doshas: List[DoshaResult] = field(default_factory=list)
    functional_benefics: Set[Planet] = field(default_factory=set)
    functional_malefics: Set[Planet] = field(default_factory=set)
    age: Optional[int] = None
    health_conditions: List[str] = field(default_factory=list)
    dietary_restrictions: List[str] = field(default_factory=list)
    financial_capacity: Optional[str] = None  # "low", "medium", "high"
    time_availability: Optional[str] = None  # "limited", "moderate", "ample"
    geographic_location: Optional[str] = None
    tantric_readiness: bool = False


@dataclass
class FilteredCandidate:
    """A filtered remedy candidate with feasibility and relevance metadata."""
    candidate: RemedyCandidate
    feasibility: str  # "feasible" | "adjusted" | "not_feasible" | "hard_stop"
    relevance: str  # "primary" | "supporting" | "contextual" | "skip"
    applicable: bool
    filter_reasons: List[str] = field(default_factory=list)
    exclusion_reason: Optional[str] = None  # e.g. "AGE_HARD_STOP", "MEDICAL_HARD_STOP"
    adjusted_params: Optional[Dict[str, Any]] = None  # e.g. {"repetitions": 21}


@dataclass
class FilteringSummary:
    """Summary of filtering results."""
    total_candidates: int = 0
    primary_count: int = 0
    supporting_count: int = 0
    contextual_count: int = 0
    skipped_count: int = 0
    hard_stopped_count: int = 0

    @classmethod
    def from_filtered(cls, filtered: List[FilteredCandidate]) -> "FilteringSummary":
        summary = cls()
        summary.total_candidates = len(filtered)
        for fc in filtered:
            if fc.feasibility == "hard_stop":
                summary.hard_stopped_count += 1
            elif fc.relevance == "primary":
                summary.primary_count += 1
            elif fc.relevance == "supporting":
                summary.supporting_count += 1
            elif fc.relevance == "contextual":
                summary.contextual_count += 1
            elif fc.relevance == "skip":
                summary.skipped_count += 1
        return summary


# --- Filter ---

class ContextFilter:
    """
    Filters remedy candidates by feasibility and relevance.

    SPEC 5 scope: "Can this remedy safely and practically be performed?"
    Final priority/ranking belongs to SPEC 6.
    """

    def filter(
        self,
        candidates: List[RemedyCandidate],
        context: FilteringContext,
    ) -> List[FilteredCandidate]:
        filtered = []

        for c in candidates:
            # Hard-stop checks first (exclusion, not ranking). A candidate that
            # bundles several practices loses only the unsafe fields; it is
            # hard-stopped only when nothing safe remains.
            removed: List[str] = []
            stop = self._check_hard_stops(c, context)
            while stop:
                exclusion_reason, reasons, fields = stop
                remaining = {k: v for k, v in c.remedy_fields.items() if k not in fields}
                if not remaining:
                    filtered.append(FilteredCandidate(
                        candidate=c,
                        feasibility="hard_stop",
                        relevance="skip",
                        applicable=False,
                        filter_reasons=reasons,
                        exclusion_reason=exclusion_reason,
                    ))
                    break
                c.remedy_fields = remaining
                removed.extend(fields)
                stop = self._check_hard_stops(c, context)
            if stop:
                continue

            # Feasibility check
            feasibility, adj_params, feas_reasons = self._check_feasibility(c, context)
            if removed:
                feasibility = "adjusted"
                adj_params = dict(adj_params or {}, removed=removed)

            # Relevance assessment (astrological priority — SPEC 6 will refine)
            relevance, rel_reasons = self._assess_relevance(c, context)

            all_reasons = (reasons if removed else []) + feas_reasons + rel_reasons
            filtered.append(FilteredCandidate(
                candidate=c,
                feasibility=feasibility,
                relevance=relevance,
                applicable=(feasibility != "not_feasible"),
                filter_reasons=all_reasons,
                adjusted_params=adj_params,
            ))

        # Sort: hard_stop first (for audit), then relevance, then planet order
        relevance_order = {"primary": 0, "supporting": 1, "contextual": 2, "skip": 3}
        feasibility_order = {"hard_stop": -1, "not_feasible": 0, "adjusted": 1, "feasible": 2}
        filtered.sort(key=lambda fc: (
            feasibility_order.get(fc.feasibility, 2),
            relevance_order.get(fc.relevance, 3),
            fc.candidate.planet.value,
        ))

        return filtered

    # --- Hard Stops ---

    def _check_hard_stops(
        self,
        candidate: RemedyCandidate,
        context: FilteringContext,
    ) -> Optional[Tuple[str, List[str], List[str]]]:
        """Return (exclusion_reason, reasons, fields_to_remove) if hard-stop.

        The third element names the fields the stop is about, so a bundle that
        also carries safe practices can drop just those fields instead of the
        whole candidate.
        """
        planet = candidate.planet
        reasons = []

        # Child safety: age < 13 → no gemstones, no tantra
        if context.age is not None and context.age < 13:
            if candidate.remedy_fields.get("gemstone"):
                reasons.append("Gemstone not recommended for children under 13")
                return ("AGE_HARD_STOP", reasons, ["gemstone"])
            rituals = candidate.remedy_fields.get("rituals", [])
            if isinstance(rituals, list):
                for r in rituals:
                    if isinstance(r, str) and "tantr" in r.lower():
                        reasons.append("Tantric practice not recommended for children under 13")
                        return ("AGE_HARD_STOP", reasons, ["rituals"])

        # Medical contraindication: fasting + health condition
        if context.health_conditions:
            fasting_days = candidate.remedy_fields.get("fasting_days", [])
            if fasting_days:
                reasons.append("Fasting may conflict with health conditions: {}".format(
                    ", ".join(context.health_conditions)))
                return ("MEDICAL_HARD_STOP", reasons, ["fasting_days"])

        # Tantric readiness
        rituals = candidate.remedy_fields.get("rituals", [])
        if isinstance(rituals, list):
            for r in rituals:
                if isinstance(r, str) and "tantr" in r.lower():
                    if not context.tantric_readiness:
                        reasons.append("Tantric practice requires prior initiation/readiness")
                        return ("TANTRA_NOT_AUTHORIZED", reasons, ["rituals"])

        # Gemstone for functional malefic
        if planet in context.functional_malefics:
            if candidate.remedy_fields.get("gemstone"):
                reasons.append("Gemstone not recommended for functional malefic {}".format(planet.name))
                return ("GEMSTONE_CONFLICT", reasons, ["gemstone"])

        return None

    # --- Feasibility ---

    def _check_feasibility(
        self,
        candidate: RemedyCandidate,
        context: FilteringContext,
    ) -> Tuple[str, Optional[Dict], List[str]]:
        """Check feasibility. Returns (feasibility, adjusted_params, reasons)."""
        planet = candidate.planet
        reasons = []
        adjusted = None

        # Financial: gemstone cost
        if context.financial_capacity == "low":
            gemstone = candidate.remedy_fields.get("gemstone")
            if gemstone:
                adjusted = {"substitute": "upratna", "note": "Budget-friendly alternative to gemstone"}
                reasons.append("Gemstone cost may be prohibitive; upratna suggested")

        # Time: long rituals
        if context.time_availability == "limited":
            rituals = candidate.remedy_fields.get("rituals", [])
            if isinstance(rituals, list) and len(rituals) > 2:
                adjusted = {"rituals": rituals[:1], "note": "Simplified for time constraint"}
                reasons.append("Multiple rituals simplified for limited time")

        # Dietary restrictions
        if context.dietary_restrictions:
            charities = candidate.remedy_fields.get("charities", [])
            if isinstance(charities, list):
                _CONFLICT_KEYWORDS = {
                    "vegetarian": ["meat", "fish", "chicken", "mutton", "egg", "eggs"],
                    "non-vegetarian": [],
                    "vegan": ["milk", "ghee", "honey", "butter", "yogurt", "curd"],
                    "gluten-free": ["wheat", "flour", "atta", "maida"],
                }
                for restriction in context.dietary_restrictions:
                    keywords = _CONFLICT_KEYWORDS.get(restriction.lower(), [])
                    for ch in charities:
                        if isinstance(ch, str):
                            ch_lower = ch.lower()
                            if any(kw in ch_lower for kw in keywords):
                                reasons.append("Charity offering may conflict with dietary restriction: {}".format(restriction))
                                adjusted = {"charities_filtered": True}

        feasibility = "adjusted" if adjusted else "feasible"
        return feasibility, adjusted, reasons

    # --- Relevance (astrological) ---

    def _assess_relevance(
        self,
        candidate: RemedyCandidate,
        context: FilteringContext,
    ) -> Tuple[str, List[str]]:
        planet = candidate.planet
        reasons = []
        relevance = "contextual"

        # 1. Current MD/AD lord
        if planet == context.current_md_planet:
            relevance = "primary"
            reasons.append("{} is current Mahadasha lord".format(planet.name))
        elif planet == context.current_ad_planet:
            relevance = "primary"
            reasons.append("{} is current Antardasha lord".format(planet.name))

        # 2. Dosha severity (use max across all doshas)
        dosha_sev = self._check_dosha_severity(planet, context.doshas)
        if dosha_sev:
            sev_map = {"Severe": "primary", "Moderate": "supporting", "Mild": "contextual"}
            relevance = self._upgrade_relevance(relevance, sev_map[dosha_sev])
            reasons.append("{} dosha detected involving {}".format(dosha_sev, planet.name))

        # 3. Planetary dignity
        dignity = self._check_dignity(planet, context.chart)
        if dignity == "debilitated":
            relevance = self._upgrade_relevance(relevance, "primary")
            reasons.append("{} is debilitated".format(planet.name))
        elif dignity in ("exalted", "own", "moolatrikona"):
            if relevance == "contextual":
                relevance = "supporting"
            reasons.append("{} is {}".format(planet.name, dignity))

        # 4. Functional malefic status
        if planet in context.functional_malefics:
            relevance = self._upgrade_relevance(relevance, "supporting")
            reasons.append("{} is a functional malefic".format(planet.name))

        # 5. House significance
        house_relevance = self._check_house_significance(planet, context.chart)
        if house_relevance:
            relevance = self._upgrade_relevance(relevance, house_relevance)
            reasons.append(house_relevance)

        # 6. Current transit effects
        transit_relevance = self._check_transit_effects(planet, context)
        if transit_relevance:
            relevance = self._upgrade_relevance(relevance, transit_relevance)
            reasons.append(transit_relevance)

        if not reasons:
            reasons.append("No significant conditions detected")

        return relevance, reasons

    # --- Helpers ---

    def _check_dosha_severity(self, planet: Planet, doshas: List[DoshaResult]) -> Optional[str]:
        """Return max severity across all doshas involving this planet."""
        max_severity = None
        max_val = -1
        for dosha in doshas:
            if dosha.is_present and planet in dosha.planets_involved:
                sev_val = _SEVERITY_ORDER.get(dosha.severity, 0)
                if sev_val > max_val:
                    max_val = sev_val
                    max_severity = dosha.severity
        return max_severity

    def _check_dignity(self, planet: Planet, chart) -> Optional[str]:
        if not chart:
            return None
        pos = chart.planet_positions.get(planet)
        if not pos:
            return None
        sign = pos.sign

        if planet in EXALTATION and sign == EXALTATION[planet]:
            return "exalted"
        elif planet in DEBILITATION and sign == DEBILITATION[planet]:
            return "debilitated"
        elif planet in MOOLATRIKONA:
            mt_sign, mt_start, mt_end = MOOLATRIKONA[planet]
            if sign == mt_sign and mt_start <= pos.sign_longitude < mt_end:
                return "moolatrikona"

        if planet in OWN_SIGNS and sign in OWN_SIGNS[planet]:
            return "own"
        elif planet in FRIENDLY_SIGNS and sign in FRIENDLY_SIGNS[planet]:
            return "friendly"
        elif planet in ENEMY_SIGNS and sign in ENEMY_SIGNS[planet]:
            return "enemy"
        return None

    def _check_house_significance(self, planet: Planet, chart) -> Optional[str]:
        if not chart:
            return None
        pos = chart.planet_positions.get(planet)
        if not pos or not pos.house:
            return None
        house = pos.house.value if hasattr(pos.house, 'value') else pos.house

        if house in _KENDRA_HOUSES:
            return "placed in Kendra (house {})".format(house)
        elif house in TriKONA_HOUSES:
            return "placed in Trikona (house {})".format(house)
        elif house in _DUSTHANA_HOUSES:
            return "placed in Dusthana (house {})".format(house)
        return None

    def _check_transit_effects(self, planet: Planet, context: FilteringContext) -> Optional[str]:
        if not context.current_transits:
            return None
        transit_sign = context.current_transits.get(planet)
        if not transit_sign:
            return None
        if not context.chart:
            return None
        return "{} transiting {}".format(planet.name, transit_sign.name)

    def _upgrade_relevance(self, current: str, target: str) -> str:
        order = {"skip": 0, "contextual": 1, "supporting": 2, "primary": 3}
        if order.get(target, 1) > order.get(current, 1):
            return target
        return current
