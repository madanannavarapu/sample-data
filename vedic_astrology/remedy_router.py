"""
Remedy Routing Layer
===================
Routes detection results to prioritized, deduplicated remedy output.

Takes: chart conditions, doshas, dasha, transits, remedy database.
Returns: List[RemedyCandidate] sorted by priority with merged sources.

No state mutations. Pure function over inputs.
"""

from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field

from .constants import (
    Planet, Rashi, House,
    PLANET_NAMES, RASHI_NAMES,
    EXALTATION, DEBILITATION, MOOLATRIKONA,
    OWN_SIGNS, FRIENDLY_SIGNS, ENEMY_SIGNS,
    PLANET_MANTRAS,
)
from .remedies import RemediesDatabase, PlanetaryRemedy
from .doshas import DoshaResult
from .scripture_grounding import adhikara_display, adhikara_of, most_restrictive


# --- Constants ---

_MALEFICS = {Planet.SATURN, Planet.MARS, Planet.RAHU, Planet.KETU}
_DUSTHANA_HOUSES = {6, 8, 12}

# Priority ordering for sort
_PRIORITY_ORDER = {"high": 0, "medium": 1, "low": 2}

# Classical planet order for secondary sort
_PLANET_ORDER = [
    Planet.SUN, Planet.MOON, Planet.MARS, Planet.MERCURY,
    Planet.JUPITER, Planet.VENUS, Planet.SATURN, Planet.RAHU, Planet.KETU,
]

# Both haṭha mudrā claims are GURU_REQUIRED (scripture_grounding.CLAIM_ADHIKARA).
# Surfaced as metadata; never presented as a self-serve instruction.
_MUDRA_ADHIKARA = most_restrictive(
    [adhikara_of("HYP_3_6_9_MUDRAS"), adhikara_of("GHERANDA_3_MUDRAS")]
)


def mudra_adhikara() -> Optional[str]:
    """Rendered adhikāra for mudrā output (both haṭha claims are GURU_REQUIRED)."""
    return adhikara_display(_MUDRA_ADHIKARA)


# --- Helpers ---

def _planet_name(planet):
    return PLANET_NAMES.get(planet, ("", "Unknown"))[1]


def _rashi_name(rashi):
    return RASHI_NAMES.get(rashi, ("", "Unknown"))[1]


# --- Data ---

@dataclass
class RemedyCandidate:
    """A single remedy suggestion from any detection source."""
    planet: Planet
    priority: str  # "high", "medium", "low"
    source: str  # "planetary", "dosha", "dasha", "transit"
    condition_note: str
    remedy_fields: Dict[str, Any]  # The actual remedy data
    pacification: Optional[Dict[str, Any]] = None
    is_current_dasha: bool = False
    sources: List[str] = field(default_factory=list)  # All contributing sources
    reasons: List[str] = field(default_factory=list)  # Machine-readable trigger reasons
    # For deduplication: hash of (planet, remedy content)
    _key: str = ""

    def __post_init__(self):
        if not self.sources:
            self.sources = [self.source]
        if not self._key:
            # Dedup key: planet + sorted remedy field keys + first mantra
            remedy_keys = sorted(self.remedy_fields.keys())
            first_mantra = ""
            mantras = self.remedy_fields.get("mantras", [])
            if mantras and isinstance(mantras, list):
                first_mantra = mantras[0] if mantras else ""
            self._key = "{}:{}:{}".format(self.planet, remedy_keys, first_mantra[:50])


# --- Router ---

class RemedyRouter:
    """
    Routes detection results to prioritized remedy output.

    Usage:
        router = RemedyRouter(chart, doshas, current_md_planet, remedies_db)
        candidates = router.route()
        # candidates is List[RemedyCandidate], sorted by priority
    """

    def __init__(
        self,
        chart,
        doshas: List[DoshaResult],
        current_md_planet: Optional[Planet],
        remedies_db: RemediesDatabase,
    ):
        self.chart = chart
        self.doshas = doshas
        self.current_md_planet = current_md_planet
        self.db = remedies_db

    def route(self, planets: Optional[List[Planet]] = None) -> List[RemedyCandidate]:
        """
        Main routing entry point.

        Returns candidates sorted by priority, deduplicated, with merged sources.
        """
        if planets is None:
            planets = list(_PLANET_ORDER)

        candidates = []

        # Layer 1: Planetary conditions (dignity, affliction, dusthana)
        candidates.extend(self._planetary_conditions(planets))

        # Layer 2: Dosha-derived remedies
        candidates.extend(self._dosha_remedies())

        # Layer 3: Dasha relevance (boost current MD/AD lord)
        candidates.extend(self._dasha_relevance(planets))

        # Layer 4: Transit effects (Sade Sati, etc.)
        candidates.extend(self._transit_effects())

        return self._deduplicate_and_prioritize(candidates)

    # --- Layer 1: Planetary Conditions ---

    def _planetary_conditions(self, planets: List[Planet]) -> List[RemedyCandidate]:
        """Detect dignity, affliction, dusthana for each planet."""
        candidates = []

        for p in planets:
            remedy = self.db.get_remedy(p)
            if not remedy:
                continue

            pos = self.chart.planet_positions.get(p) if self.chart else None

            if pos:
                conditions = self._detect_conditions(pos, p)
                priority = self._conditions_priority(conditions, p)
                condition_note = self._build_condition_note(p, pos, conditions)
                pacification = self._build_pacification(conditions)
                reasons = self._build_reasons(p, pos, conditions)
            else:
                conditions = None
                is_current = p == self.current_md_planet
                priority = "high" if is_current else "low"
                condition_note = "No major qualifying afflictions detected from the available chart data."
                pacification = None
                reasons = ["No chart position available"] if not is_current else ["Current Mahadasha lord"]

            remedy_fields = self._planetary_remedy_to_dict(remedy, conditions)

            candidates.append(RemedyCandidate(
                planet=p,
                priority=priority,
                source="planetary",
                condition_note=condition_note,
                remedy_fields=remedy_fields,
                pacification=pacification,
                is_current_dasha=(p == self.current_md_planet),
                reasons=reasons,
            ))

        return candidates

    def _detect_conditions(self, pos, planet: Planet) -> Dict[str, Any]:
        """Detect factual conditions for a planet (from SPEC 2 Tier 1 logic)."""
        sign = pos.sign

        # Dignity
        dignity = "neutral"
        if planet in EXALTATION and sign == EXALTATION[planet]:
            dignity = "exalted"
        elif planet in DEBILITATION and sign == DEBILITATION[planet]:
            dignity = "debilitated"
        elif planet in MOOLATRIKONA:
            mt_sign, mt_start, mt_end = MOOLATRIKONA[planet]
            if sign == mt_sign and mt_start <= pos.sign_longitude < mt_end:
                dignity = "moolatrikona"
        if dignity == "neutral":
            if planet in OWN_SIGNS and sign in OWN_SIGNS[planet]:
                dignity = "own"
            elif planet in FRIENDLY_SIGNS and sign in FRIENDLY_SIGNS[planet]:
                dignity = "friendly"
            elif planet in ENEMY_SIGNS and sign in ENEMY_SIGNS[planet]:
                dignity = "enemy"

        # Retrograde
        retrograde = pos.retrograde

        # Dusthana
        dusthana = pos.house in _DUSTHANA_HOUSES if pos.house else False

        # Strength
        if pos.strength is not None:
            if pos.strength < 0.33:
                strength_level = "low"
            elif pos.strength < 0.66:
                strength_level = "medium"
            else:
                strength_level = "high"
        else:
            strength_level = "medium"

        # Afflicted by malefics
        afflicted_by = []
        for a, b, _strength in (self.chart.conjunctions or []):
            if a == planet and b in _MALEFICS:
                afflicted_by.append(b)
            elif b == planet and a in _MALEFICS:
                afflicted_by.append(a)
        for a, b, _strength in (self.chart.oppositions or []):
            if a == planet and b in _MALEFICS:
                afflicted_by.append(b)
            elif b == planet and a in _MALEFICS:
                afflicted_by.append(a)

        return {
            "dignity": dignity,
            "retrograde": retrograde,
            "dusthana": dusthana,
            "strength_level": strength_level,
            "afflicted_by": afflicted_by,
        }

    def _conditions_priority(self, conditions: Dict, planet: Planet) -> str:
        """Calculate priority from planetary conditions."""
        d = conditions["dignity"]
        afflicted = conditions["afflicted_by"]
        is_current = planet == self.current_md_planet

        if d == "debilitated" or afflicted:
            return "high"
        elif d in ("exalted", "own", "moolatrikona"):
            return "medium"
        else:
            return "high" if is_current else "low"

    def _build_condition_note(self, planet: Planet, pos, conditions: Dict) -> str:
        """Concise factual note about detected condition."""
        p_name = _planet_name(planet)
        parts = []
        d = conditions["dignity"]

        if d == "exalted":
            parts.append("{} is exalted in {}".format(p_name, _rashi_name(pos.sign)))
        elif d == "debilitated":
            parts.append("{} is debilitated in {}".format(p_name, _rashi_name(pos.sign)))
        elif d == "own":
            parts.append("{} is in its own sign ({})".format(p_name, _rashi_name(pos.sign)))
        elif d == "moolatrikona":
            parts.append("{} is in its Moolatrikona sign ({})".format(p_name, _rashi_name(pos.sign)))
        elif d == "friendly":
            parts.append("{} is in a friendly sign ({})".format(p_name, _rashi_name(pos.sign)))
        elif d == "enemy":
            parts.append("{} is in an enemy sign ({})".format(p_name, _rashi_name(pos.sign)))
        else:
            parts.append("{} is in {} ({})".format(p_name, _rashi_name(pos.sign),
                                                     "no major qualifying afflictions detected"))

        if conditions["retrograde"]:
            parts.append("retrograde")
        if conditions["dusthana"]:
            parts.append("placed in dusthana (house {})".format(pos.house))

        afflicted = conditions["afflicted_by"]
        if afflicted:
            names = ", ".join(_planet_name(p) for p in afflicted)
            parts.append("with qualifying {} contact".format(names))
        elif d in ("neutral", "friendly"):
            parts.append("No major qualifying afflictions detected")
        else:
            parts.append("with no detected qualifying malefic contact")

        return " ".join(parts) + "."

    def _build_reasons(self, planet: Planet, pos, conditions: Dict) -> List[str]:
        """Build machine-readable trigger reasons for a planet."""
        p_name = _planet_name(planet)
        reasons = []
        d = conditions["dignity"]

        # Dignity-based reasons
        if d == "exalted":
            reasons.append("{} is exalted".format(p_name))
        elif d == "debilitated":
            reasons.append("{} is debilitated".format(p_name))
        elif d == "own":
            reasons.append("{} is in its own sign".format(p_name))
        elif d == "moolatrikona":
            reasons.append("{} is in its Moolatrikona sign".format(p_name))
        elif d == "friendly":
            reasons.append("{} is in a friendly sign".format(p_name))
        elif d == "enemy":
            reasons.append("{} is in an enemy sign".format(p_name))

        # Affliction reasons
        if conditions["afflicted_by"]:
            names = ", ".join(_planet_name(p) for p in conditions["afflicted_by"])
            reasons.append("{} has {} association".format(p_name, names))

        # Dusthana reason
        if conditions["dusthana"]:
            reasons.append("{} is placed in dusthana".format(p_name))

        # Retrograde reason
        if conditions["retrograde"]:
            reasons.append("{} is retrograde".format(p_name))

        # Current dasha reason
        if planet == self.current_md_planet:
            reasons.append("{} Mahadasha is active".format(p_name))

        return reasons

    def _build_pacification(self, conditions: Dict) -> Optional[Dict[str, Any]]:
        """Build pacification payload from afflicting planets."""
        afflicted = conditions["afflicted_by"]
        if not afflicted:
            return None

        items = []
        for ap in afflicted:
            mantra = PLANET_MANTRAS.get(ap, "")
            if mantra:
                items.append("Mantra for {}: {}".format(_planet_name(ap), mantra))
            a_remedy = self.db.get_remedy(ap)
            if a_remedy and a_remedy.havan:
                havan_text = a_remedy.havan.get("items", "") if isinstance(a_remedy.havan, dict) else str(a_remedy.havan)
                items.append("Havan for {}: {}".format(_planet_name(ap), havan_text))

        if not items:
            return None
        return {"items": items, "source": "BPHS — pacification via afflicting planet remedies"}

    # --- Layer 2: Dosha Remedies ---

    def _dosha_remedies(self) -> List[RemedyCandidate]:
        """Map doshas to planetary remedies (structured only, no flat strings)."""
        candidates = []

        for dosha in self.doshas:
            if not dosha.is_present:
                continue

            # Map dosha to involved planets' structured remedies only
            for planet in dosha.planets_involved:
                remedy = self.db.get_remedy(planet)
                if not remedy:
                    continue

                # Priority from dosha severity
                severity_map = {"Severe": "high", "Moderate": "medium", "Mild": "low"}
                priority = severity_map.get(dosha.severity, "medium")

                p_name = _planet_name(planet)
                condition_note = "{}: {} (planets: {})".format(
                    dosha.name,
                    dosha.description,
                    ", ".join(_planet_name(p) for p in dosha.planets_involved),
                )

                remedy_fields = self._planetary_remedy_to_dict(remedy, None)

                reasons = ["{} detected".format(dosha.name)]

                candidates.append(RemedyCandidate(
                    planet=planet,
                    priority=priority,
                    source="dosha",
                    condition_note=condition_note,
                    remedy_fields=remedy_fields,
                    is_current_dasha=(planet == self.current_md_planet),
                    reasons=reasons,
                ))

        return candidates

    # --- Layer 3: Dasha Relevance ---

    def _dasha_relevance(self, planets: List[Planet]) -> List[RemedyCandidate]:
        """Boost priority for current MD/AD lord planets."""
        candidates = []

        if not self.current_md_planet:
            return candidates

        # MD lord gets high priority if not already high
        remedy = self.db.get_remedy(self.current_md_planet)
        if remedy:
            p_name = _planet_name(self.current_md_planet)
            candidates.append(RemedyCandidate(
                planet=self.current_md_planet,
                priority="high",
                source="dasha",
                condition_note="Current Mahadasha lord — prioritize these remedies.",
                remedy_fields=self._planetary_remedy_to_dict(remedy, None),
                is_current_dasha=True,
                reasons=["{} Mahadasha is active".format(p_name)],
            ))

        return candidates

    # --- Layer 4: Transit Effects ---

    def _transit_effects(self) -> List[RemedyCandidate]:
        """Add transit-based remedies (Sade Sati, etc.)."""
        candidates = []

        if not self.chart:
            return candidates

        moon_pos = self.chart.planet_positions.get(Planet.MOON)
        saturn_pos = self.chart.planet_positions.get(Planet.SATURN)

        # Sade Sati detection
        if moon_pos and saturn_pos:
            moon_idx = moon_pos.sign.value
            saturn_idx = saturn_pos.sign.value
            relative_pos = (saturn_idx - moon_idx) % 12

            if relative_pos in [11, 0, 1]:
                phase_names = {11: "Rising", 0: "Peak", 1: "Setting"}
                phase = phase_names[relative_pos]
                severity = "Severe" if relative_pos == 0 else "Moderate"

                saturn_remedy = self.db.get_remedy(Planet.SATURN)
                if saturn_remedy:
                    candidates.append(RemedyCandidate(
                        planet=Planet.SATURN,
                        priority="high" if severity == "Severe" else "medium",
                        source="transit",
                        condition_note="Sade Sati {} Phase active — Saturn transit effects.".format(phase),
                        remedy_fields=self._planetary_remedy_to_dict(saturn_remedy, None),
                        reasons=["Sade Sati is active"],
                    ))

        return candidates

    # --- Dedup and Prioritize ---

    def _deduplicate_and_prioritize(self, candidates: List[RemedyCandidate]) -> List[RemedyCandidate]:
        """Merge duplicates, keep highest priority, sort."""
        # Group by dedup key
        grouped: Dict[str, RemedyCandidate] = {}

        for c in candidates:
            key = c._key
            if key in grouped:
                existing = grouped[key]
                # Keep higher priority (lower number = higher priority)
                if _PRIORITY_ORDER.get(c.priority, 2) < _PRIORITY_ORDER.get(existing.priority, 2):
                    grouped[key] = c
                # Merge sources
                for s in c.sources:
                    if s not in grouped[key].sources:
                        grouped[key].sources.append(s)
                # Merge reasons (unique, preserve order)
                for r in c.reasons:
                    if r not in grouped[key].reasons:
                        grouped[key].reasons.append(r)
                # Merge condition notes (unique)
                if c.condition_note and c.condition_note not in existing.condition_note:
                    merged_note = existing.condition_note.rstrip(".") + " " + c.condition_note
                    grouped[key].condition_note = merged_note
                # Boost is_current_dasha
                if c.is_current_dasha:
                    grouped[key].is_current_dasha = True
                # Keep best pacification
                if c.pacification and not existing.pacification:
                    grouped[key].pacification = c.pacification
            else:
                grouped[key] = c

        result = list(grouped.values())

        # Sort: priority (high→low), then planet order, then source count (more = higher)
        def sort_key(c):
            priority_val = _PRIORITY_ORDER.get(c.priority, 2)
            planet_val = _PLANET_ORDER.index(c.planet) if c.planet in _PLANET_ORDER else 99
            source_count = -len(c.sources)  # Negative so more sources = lower = higher
            return (priority_val, planet_val, source_count)

        result.sort(key=sort_key)
        return result

    # --- Utility ---

    def _planetary_remedy_to_dict(self, remedy: PlanetaryRemedy, conditions: Optional[Dict]) -> Dict[str, Any]:
        """Convert PlanetaryRemedy to dict for API response."""
        needs_full = False
        if conditions:
            needs_full = conditions["dignity"] == "debilitated" or bool(conditions["afflicted_by"])

        mantras = remedy.mantras
        if not needs_full and mantras and len(mantras) > 3:
            mantras = mantras[:3]

        charities = remedy.charities
        if not needs_full and charities and len(charities) > 3:
            charities = charities[:3]

        return {
            "planet_sanskrit": PLANET_NAMES.get(remedy.planet, ("", ""))[0],
            "deity": remedy.deity,
            "gemstone": remedy.gemstone_details,
            "mantras": mantras,
            "charities": charities,
            "rituals": remedy.rituals,
            "colors": remedy.colors,
            "days": remedy.days,
            "havan": remedy.havan,
            "jadi": remedy.jadi,
            "seva": remedy.seva,
            "mudras": remedy.mudras,
            "mudra_adhikara": adhikara_display(_MUDRA_ADHIKARA) if remedy.mudras else None,
            "asanas": remedy.asanas,
            "yantras": remedy.yantras,
            "bhasma": remedy.bhasma,
            "snan": remedy.snan,
            "rudraksha": remedy.rudraksha,
            "fasting_days": remedy.fasting_days,
        }
