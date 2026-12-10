"""
Remedy Intelligence / Priority Engine (SPEC 6)
==============================================
Deterministic intelligence + prioritisation layer.

Takes: FilteredCandidates from SPEC 5
Returns: List[IntelligentCandidate] with priority, life-area relevance, conflict status

SPEC 5 = SAFE + FEASIBLE + CONTEXTUALLY POSSIBLE
SPEC 6 = INTELLIGENT PRIORITY + LIFE-AREA CONTEXT + CONFLICT RESOLUTION
SPEC 7 = PROCEDURE (not yet implemented)
"""

from typing import Dict, List, Optional, Set, Any, Tuple
from dataclasses import dataclass, field

from .constants import (
    Planet, House, Rashi,
    HOUSE_SIGNIFICATIONS, PLANET_DEITIES, PLANET_MANTRAS,
    EXALTATION, DEBILITATION, OWN_SIGNS,
)
from .context_filter import FilteredCandidate, FilteringContext
from .doshas import DoshaResult


# --- Life Area Constants ---

# PROVISIONAL_RULE_DATA: These mappings are inferred by SPEC 6 from general Jyotish
# karakatva principles, not sourced from pre-existing project data. They are contextual
# relevance mappings ONLY — not safety rules, not hard-stops, not absolute exclusions,
# not authoritative traditional claims. Do not expand without audit.

LIFE_AREAS = [
    "career", "marriage", "children", "finance",
    "education", "property", "spirituality", "health",
]

# PROVISIONAL_RULE_DATA: House → Life area mapping
LIFE_AREA_HOUSES: Dict[str, List[House]] = {
    "career": [House.TENTH, House.SIXTH],
    "marriage": [House.SEVENTH, House.SECOND],
    "children": [House.FIFTH],
    "finance": [House.SECOND, House.ELEVENTH],
    "education": [House.FIFTH, House.NINTH],
    "property": [House.FOURTH],
    "spirituality": [House.NINTH, House.TWELFTH],
    "health": [House.FIRST, House.SIXTH],
}

# PROVISIONAL_RULE_DATA: Planet → natural karakatva (life-area ruler)
PLANET_LIFE_AREAS: Dict[Planet, List[str]] = {
    Planet.SUN: ["career", "spirituality"],
    Planet.MOON: ["marriage", "health"],
    Planet.MARS: ["career", "property"],
    Planet.MERCURY: ["education", "finance"],
    Planet.JUPITER: ["children", "education", "spirituality"],
    Planet.VENUS: ["marriage", "finance"],
    Planet.SATURN: ["career", "property"],
    Planet.RAHU: ["career", "finance"],
    Planet.KETU: ["spirituality"],
}

# PROVISIONAL_RULE_DATA: Dosha → life area impact
DOSHA_LIFE_AREAS: Dict[str, List[str]] = {
    "Mangal Dosh": ["marriage"],
    "Kala Sarpa": ["career", "finance"],
    "Pitra Dosh": ["children", "spirituality"],
    "Guru Chandal": ["education", "spirituality"],
    "Kemadruma": ["marriage", "health"],
    "Rahu Dosh": ["career", "finance"],
    "Shani Dosh": ["career", "property"],
    "Sade Sati": ["career", "finance", "health"],
}

# Priority tiers (rule-based, not arbitrary weights)
_PRIORITY_TIERS = {
    "primary": 0,
    "supporting": 1,
    "contextual": 2,
}


# --- Data Models ---

@dataclass
class LifeAreaRelevance:
    area: str
    relevance: str  # "primary" | "supporting" | "contextual" | "none"
    reasons: List[str] = field(default_factory=list)


@dataclass
class LalKitabContext:
    # Stub — TODO: implement when authoritative Lal Kitab data available
    pakka_ghar: Optional[str] = None
    blind_planet: Optional[Planet] = None
    rin_house: Optional[int] = None
    signals: List[str] = field(default_factory=list)
    rule_ids: List[str] = field(default_factory=list)


@dataclass
class DeityContext:
    ishta: Optional[str] = None
    deity_alignment: str = "neutral"  # "aligned" | "neutral" | "misaligned"
    reasons: List[str] = field(default_factory=list)
    rule_ids: List[str] = field(default_factory=list)


@dataclass
class ConflictResult:
    status: str  # "none" | "duplicate" | "incompatible" | "superseded"
    reason: Optional[str] = None
    conflicting_with: Optional[str] = None
    rule_ids: List[str] = field(default_factory=list)


@dataclass
class RecommendationRecord:
    """Four-way merge per recommendation (audit item: never silently merge).

    Distinguishes: what the chart says / what the person wants /
    what the source prescribes / what the person can safely practise.
    Populated from existing engine data only — no invented fields.
    """
    chart_evidence: List[str] = field(default_factory=list)
    personal_context: List[str] = field(default_factory=list)
    scriptural_basis: List[str] = field(default_factory=list)
    safety_status: List[str] = field(default_factory=list)
    confidence: str = "engine"      # "engine" | "sourced" | "derived" | "unverified"
    status: str = "recommended"     # "recommended" | "optional" | "not_applicable" | "unresolved"


@dataclass
class IntelligentCandidate:
    filtered: FilteredCandidate
    priority: str  # "primary" | "supporting" | "contextual"
    priority_reasons: List[str]
    life_area_relevance: List[LifeAreaRelevance]
    lal_kitab: LalKitabContext
    deity_context: DeityContext
    conflict: ConflictResult
    rule_ids: List[str]
    record: RecommendationRecord = field(default_factory=RecommendationRecord)


# --- Priority Engine ---

class RemedyIntelligence:
    """
    Deterministic intelligence + prioritisation layer.

    Usage:
        ri = RemedyIntelligence(chart, doshas, md_planet, ad_planet)
        intelligent = ri.analyze(filtered_candidates, requested_life_area="career")
    """

    def __init__(
        self,
        chart,
        doshas: List[DoshaResult],
        current_md_planet: Optional[Planet] = None,
        current_ad_planet: Optional[Planet] = None,
        functional_benefics: Optional[Set[Planet]] = None,
        functional_malefics: Optional[Set[Planet]] = None,
    ):
        self.chart = chart
        self.doshas = doshas
        self.current_md_planet = current_md_planet
        self.current_ad_planet = current_ad_planet
        self.functional_benefics = functional_benefics or set()
        self.functional_malefics = functional_malefics or set()
        self._active_doshas = [d for d in doshas if d.is_present]

    def analyze(
        self,
        filtered_candidates: List[FilteredCandidate],
        requested_life_area: Optional[str] = None,
    ) -> List[IntelligentCandidate]:
        # Phase 1: Skip hard-stopped (SPEC 5 rule)
        eligible = [fc for fc in filtered_candidates if fc.feasibility != "hard_stop"]

        # Phase 2: Life-area relevance
        life_area_map = self._compute_life_area_relevance(eligible, requested_life_area)

        # Phase 3: Priority determination
        priority_map = self._determine_priorities(eligible, life_area_map, requested_life_area)

        # Phase 4: Conflict resolution
        conflict_map = self._resolve_conflicts(eligible, priority_map)

        # Phase 5: Lal Kitab context (stub)
        lal_kitab_map = self._lal_kitab_context(eligible)

        # Phase 6: Deity context
        deity_map = self._deity_context(eligible)

        # Assemble intelligent candidates
        result = []
        for fc in eligible:
            planet = fc.candidate.planet
            life_areas = life_area_map.get(planet, [])
            priority, priority_reasons = priority_map.get(planet, ("contextual", []))
            conflict = conflict_map.get(planet, ConflictResult(status="none"))
            lal_kitab = lal_kitab_map.get(planet, LalKitabContext())
            deity = deity_map.get(planet, DeityContext())

            # Collect rule IDs
            rule_ids = []
            rule_ids.extend(["PRIORITY_{}".format(priority.upper())])
            if requested_life_area:
                rule_ids.append("LIFE_AREA_{}".format(requested_life_area.upper()))
            rule_ids.extend(lal_kitab.rule_ids)
            rule_ids.extend(deity.rule_ids)
            rule_ids.extend(conflict.rule_ids)

            result.append(IntelligentCandidate(
                filtered=fc,
                priority=priority,
                priority_reasons=priority_reasons,
                life_area_relevance=life_areas,
                lal_kitab=lal_kitab,
                deity_context=deity,
                conflict=conflict,
                rule_ids=rule_ids,
                record=self._build_record(fc, life_areas, requested_life_area),
            ))

        # Sort by priority, then conflict-free first, then planet order
        result.sort(key=lambda ic: (
            _PRIORITY_TIERS.get(ic.priority, 2),
            0 if ic.conflict.status == "none" else 1,
            ic.filtered.candidate.planet.value,
        ))

        return result

    # --- Life Area Relevance ---

    def _compute_life_area_relevance(
        self,
        candidates: List[FilteredCandidate],
        requested_area: Optional[str],
    ) -> Dict[Planet, List[LifeAreaRelevance]]:
        result = {}
        for fc in candidates:
            planet = fc.candidate.planet
            areas = []

            # Natural karakatva
            natural_areas = PLANET_LIFE_AREAS.get(planet, [])

            # House-based relevance from chart
            chart_areas = self._chart_life_areas(planet)

            # Dosha-based relevance
            dosha_areas = self._dosha_life_areas(planet)

            # Merge and deduplicate
            all_areas = set(natural_areas + chart_areas + dosha_areas)

            for area in LIFE_AREAS:
                if area == requested_area:
                    if area in all_areas:
                        areas.append(LifeAreaRelevance(
                            area=area, relevance="primary",
                            reasons=["Planet {} is naturally associated with {}".format(planet.name, area)],
                        ))
                    elif area in self._indirect_life_areas(planet):
                        areas.append(LifeAreaRelevance(
                            area=area, relevance="supporting",
                            reasons=["Planet {} has indirect influence on {}".format(planet.name, area)],
                        ))
                    else:
                        areas.append(LifeAreaRelevance(
                            area=area, relevance="none",
                        ))
                else:
                    if area in natural_areas:
                        areas.append(LifeAreaRelevance(
                            area=area, relevance="primary",
                            reasons=["Natural karakatva for {}".format(area)],
                        ))
                    elif area in chart_areas:
                        areas.append(LifeAreaRelevance(
                            area=area, relevance="supporting",
                            reasons=["Chart placement influences {}".format(area)],
                        ))
                    elif area in dosha_areas:
                        areas.append(LifeAreaRelevance(
                            area=area, relevance="contextual",
                            reasons=["Dosha affects {}".format(area)],
                        ))
                    else:
                        areas.append(LifeAreaRelevance(
                            area=area, relevance="none",
                        ))

            result[planet] = areas
        return result

    def _chart_life_areas(self, planet: Planet) -> List[str]:
        """Determine life areas from chart house placement."""
        if not self.chart:
            return []
        pos = self.chart.planet_positions.get(planet)
        if not pos or not pos.house:
            return []
        house = pos.house
        areas = []
        for area, houses in LIFE_AREA_HOUSES.items():
            if house in houses:
                areas.append(area)
        return areas

    def _dosha_life_areas(self, planet: Planet) -> List[str]:
        """Determine life areas from dosha involvement."""
        areas = []
        for dosha in self._active_doshas:
            if planet in dosha.planets_involved:
                dosha_areas = DOSHA_LIFE_AREAS.get(dosha.name, [])
                areas.extend(dosha_areas)
        return list(set(areas))

    def _indirect_life_areas(self, planet: Planet) -> List[str]:
        """Indirect associations (house ownership)."""
        if not self.chart:
            return []
        pos = self.chart.planet_positions.get(planet)
        if not pos:
            return []
        # Planet owns houses based on sign lordship
        from .constants import SIGN_LORDS
        sign = pos.sign
        owned_houses = []
        for owned_sign, owner in SIGN_LORDS.items():
            if owner == planet:
                for h in range(1, 13):
                    h_pos = self.chart.planet_positions.get(planet)
                    if h_pos and h_pos.house and h_pos.house.value == h:
                        owned_houses.append(House(h))
        areas = []
        for owned_house in owned_houses:
            for area, houses in LIFE_AREA_HOUSES.items():
                if owned_house in houses:
                    areas.append(area)
        return list(set(areas))

    # --- Priority Determination ---

    def _determine_priorities(
        self,
        candidates: List[FilteredCandidate],
        life_area_map: Dict[Planet, List[LifeAreaRelevance]],
        requested_area: Optional[str],
    ) -> Dict[Planet, Tuple[str, List[str]]]:
        result = {}
        for fc in candidates:
            planet = fc.candidate.planet
            reasons = []
            priority = "contextual"

            # Rule 1: Current MD lord → primary
            if planet == self.current_md_planet:
                priority = "primary"
                reasons.append("Current Mahadasha lord")

            # Rule 2: Current AD lord → supporting (or primary if no MD rule fired)
            if planet == self.current_ad_planet:
                if priority == "contextual":
                    priority = "supporting"
                reasons.append("Current Antardasha lord")

            # Rule 3: Severe dosha → primary
            for dosha in self._active_doshas:
                if planet in dosha.planets_involved and dosha.severity == "Severe":
                    if priority == "contextual":
                        priority = "primary"
                    reasons.append("Severe {} detected".format(dosha.name))

            # Rule 4: Debilitated planet → primary
            if self.chart:
                pos = self.chart.planet_positions.get(planet)
                if pos:
                    if planet in DEBILITATION and pos.sign == DEBILITATION[planet]:
                        if priority == "contextual":
                            priority = "primary"
                        reasons.append("Planet is debilitated")

            # Rule 5: Moderate dosha → supporting
            for dosha in self._active_doshas:
                if planet in dosha.planets_involved and dosha.severity == "Moderate":
                    if priority == "contextual":
                        priority = "supporting"
                    reasons.append("Moderate {} detected".format(dosha.name))

            # Rule 6: Functional malefic → supporting
            if planet in self.functional_malefics:
                if priority == "contextual":
                    priority = "supporting"
                reasons.append("Functional malefic")

            # Rule 7: Life-area match → boost
            if requested_area:
                areas = life_area_map.get(planet, [])
                for la in areas:
                    if la.area == requested_area and la.relevance == "primary":
                        if priority == "contextual":
                            priority = "supporting"
                        reasons.append("Directly relevant to requested life area: {}".format(requested_area))
                        break

            # Rule 8: Transit effects → contextual
            if fc.filter_reasons:
                for r in fc.filter_reasons:
                    if "transit" in r.lower():
                        if priority == "contextual":
                            reasons.append("Transit effects detected")
                        break

            # Rule 9: Mild dosha → contextual
            for dosha in self._active_doshas:
                if planet in dosha.planets_involved and dosha.severity == "Mild":
                    reasons.append("Mild {} detected".format(dosha.name))

            # Rule 10: SPEC 5 feasibility adjustment
            if fc.feasibility == "adjusted":
                reasons.append("Adjusted per SPEC 5 context")

            if not reasons:
                reasons.append("No significant conditions detected")

            result[planet] = (priority, reasons)
        return result

    # --- Conflict Resolution ---

    def _resolve_conflicts(
        self,
        candidates: List[FilteredCandidate],
        priority_map: Dict[Planet, Tuple[str, List[str]]],
    ) -> Dict[Planet, ConflictResult]:
        result = {}
        seen_remedy_keys: Dict[str, str] = {}

        for fc in candidates:
            planet = fc.candidate.planet
            candidate = fc.candidate
            key = candidate._key

            # Check duplicate remedy
            if key in seen_remedy_keys:
                result[planet] = ConflictResult(
                    status="duplicate",
                    reason="Duplicate remedy for {}".format(planet.name),
                    conflicting_with=seen_remedy_keys[key],
                    rule_ids=["CONFLICT_DUPLICATE"],
                )
                seen_remedy_keys[key] = planet.name
                continue

            seen_remedy_keys[key] = planet.name
            result[planet] = ConflictResult(status="none")

        return result

    # --- Lal Kitab Context (Stub) ---

    def _lal_kitab_context(
        self,
        candidates: List[FilteredCandidate],
    ) -> Dict[Planet, LalKitabContext]:
        result = {}
        for fc in candidates:
            planet = fc.candidate.planet
            # TODO: Implement when authoritative Lal Kitab data available
            # Markers: Pakka Ghar, blind planet, Rin/debt
            result[planet] = LalKitabContext(
                rule_ids=["LAL_KITAB_STUB"],
            )
        return result

    # --- Deity Context ---

    def _deity_context(
        self,
        candidates: List[FilteredCandidate],
    ) -> Dict[Planet, DeityContext]:
        result = {}
        for fc in candidates:
            planet = fc.candidate.planet
            deity_name = PLANET_DEITIES.get(planet, "")
            remedy_deity = fc.candidate.remedy_fields.get("deity", "")

            alignment = "neutral"
            reasons = []

            if remedy_deity and deity_name:
                if remedy_deity.lower() in deity_name.lower() or deity_name.lower() in remedy_deity.lower():
                    alignment = "aligned"
                    reasons.append("Remedy deity matches planetary deity: {}".format(deity_name))
                else:
                    alignment = "neutral"
                    reasons.append("Remedy deity differs from planetary deity")

            result[planet] = DeityContext(
                ishta=deity_name if deity_name else None,
                deity_alignment=alignment,
                reasons=reasons,
                rule_ids=["DEITY_{}".format(alignment.upper())],
            )
        return result

    # --- Recommendation Record (four-way merge) ---

    def _build_record(
        self,
        fc: FilteredCandidate,
        life_areas: List[LifeAreaRelevance],
        requested_area: Optional[str],
    ) -> RecommendationRecord:
        """Merge the four data sources per recommendation.

        Chart says / person wants / source prescribes / person can safely practise.
        Populated from existing engine data — no invented scripture references.
        """
        planet = fc.candidate.planet

        # 1. Chart evidence
        chart_ev: List[str] = []
        if self.chart:
            pos = self.chart.planet_positions.get(planet)
            if pos:
                from .constants import RASHI_NAMES
                chart_ev.append(
                    "{} in {} house, {}".format(
                        planet.name,
                        pos.house.value if pos.house else "?",
                        RASHI_NAMES[pos.sign][1] if pos.sign in RASHI_NAMES else pos.sign.name,
                    )
                )
                if planet in EXALTATION and pos.sign == EXALTATION[planet]:
                    chart_ev.append("Exalted")
                elif planet in DEBILITATION and pos.sign == DEBILITATION[planet]:
                    chart_ev.append("Debilitated")
                elif pos.sign in OWN_SIGNS.get(planet, []):
                    chart_ev.append("Own sign")
            if self.current_md_planet == planet:
                chart_ev.append("Current Mahadasha lord")
            if self.current_ad_planet == planet:
                chart_ev.append("Current Antardasha lord")
        for dosha in self._active_doshas:
            if planet in dosha.planets_involved:
                chart_ev.append("{} ({})".format(dosha.name, dosha.severity))

        # 2. Personal context
        personal: List[str] = []
        if requested_area:
            personal.append("Requested life area: {}".format(requested_area))
        for la in life_areas:
            if la.relevance != "none":
                personal.extend(la.reasons)

        # 3. Scriptural / source basis
        scriptural: List[str] = []
        c = fc.candidate
        scriptural.append("Source: {}".format(c.source))
        if c.sources and len(c.sources) > 1:
            scriptural.append("Contributing sources: {}".format(", ".join(c.sources)))
        for r in c.reasons:
            scriptural.append("Trigger: {}".format(r))

        # 4. Safety status
        safety: List[str] = []
        safety.append("Feasibility: {}".format(fc.feasibility))
        if fc.exclusion_reason:
            safety.append("Exclusion: {}".format(fc.exclusion_reason))
        for r in fc.filter_reasons:
            safety.append(r)

        # Confidence: engine remedies have no scripture; derived/sourced tracked elsewhere
        confidence = "engine"

        # Status
        if fc.feasibility == "hard_stop":
            status = "not_applicable"
        elif fc.feasibility == "not_feasible":
            status = "unresolved"
        elif fc.feasibility == "adjusted":
            status = "optional"
        else:
            status = "recommended"

        return RecommendationRecord(
            chart_evidence=chart_ev,
            personal_context=personal,
            scriptural_basis=scriptural,
            safety_status=safety,
            confidence=confidence,
            status=status,
        )
