"""
Procedure Engine (SPEC 7 Phase 1)
==================================
Deterministic procedure-resolution layer.

Takes: IntelligentCandidates from SPEC 6
Returns: ProcedureInstruction with resolved/unresolved/conflict fields

Pipeline:
  SPEC 3/4 → raw candidates
  SPEC 5   → feasibility/safety filtering
  SPEC 6   → priority/intelligence
  SPEC 7   → procedure/execution resolution

Design:
  ProcedureInstruction    — output data structure
  ProcedureRule           — single rule (field → value for a planet)
  ProcedureRuleRegistry   — collection of rules, built from existing project data
  ConflictResolver        — deterministic field-level conflict resolution
  ProcedureResolver       — main engine: rules → instruction
"""

from enum import Enum
from typing import Any, Dict, List, Optional, Tuple
from dataclasses import dataclass, field

from .constants import Planet, PLANET_MANTRAS, PLANET_DEITIES


# --- Status Model ---

class ProcedureStatus(Enum):
    RESOLVED = "resolved"
    PARTIALLY_RESOLVED = "partially_resolved"
    UNRESOLVED = "unresolved"
    CONFLICT = "conflict"


# --- Provenance ---

@dataclass
class SourceReference:
    """Traceability for a resolved field."""
    field: str
    rule_id: str
    source_type: str  # "existing_project_constant" | "provisional" | "remedy_specific"
    value: Any


@dataclass
class FieldConflict:
    """Equal-precedence conflicting rules for one field."""
    field: str
    conflicting_rule_ids: List[str]
    candidate_values: List[Any]


# --- Instruction Output ---

@dataclass
class ProcedureInstruction:
    """
    Resolved (or unresolved) procedure for a single remedy.

    Fields intentionally left None mean: no authoritative rule is available.
    unresolved_fields lists them explicitly.  Do NOT guess or fabricate.
    """
    # Identity
    planet: Planet
    category: str   # "gemstone", "mantra", "charity", "puja", "ritual", "general"
    remedy_name: str
    status: ProcedureStatus
    name: Optional[str] = None   # gemstone name (e.g. "Ruby (Manikya)")

    # Phase 1 resolvable fields
    day: Optional[str] = None
    metal: Optional[str] = None
    finger: Optional[str] = None
    count: Optional[int] = None
    color: Optional[str] = None
    mantra: Optional[str] = None
    deity: Optional[str] = None

    # Phase 1 deferred fields (no authoritative project data yet)
    tithi: Optional[str] = None
    nakshatra: Optional[str] = None
    muhurta: Optional[str] = None
    direction: Optional[str] = None
    duration: Optional[str] = None
    location: Optional[str] = None
    tradition: Optional[str] = None
    oil: Optional[str] = None
    ritu: Optional[str] = None
    gender: Optional[str] = None
    age: Optional[str] = None
    script: Optional[str] = None

    # From SPEC 6 (passthrough, never altered by SPEC 7)
    priority: Optional[str] = None

    # Verification
    verification: Optional[str] = None

    # Conflicts and unresolved
    conflicts: List[FieldConflict] = field(default_factory=list)
    unresolved_fields: List[str] = field(default_factory=list)
    sources: List[SourceReference] = field(default_factory=list)
    deferred_fields: List[str] = field(default_factory=list)


# --- Rule Model ---

@dataclass
class ProcedureRule:
    """
    A single deterministic rule mapping a planet+category to field values.

    Precedence:
      1 = remedy-specific  (e.g. "for Ruby on Sunday, use Gold")
      2 = planetary/deity  (e.g. "Mars day = Tuesday")
      3 = authoritative existing project constant
      4 = provisional / inferred
    """
    rule_id: str
    category: str           # "gemstone", "mantra", "charity", "general", …
    planet: Planet
    fields: Dict[str, Any]  # field_name → value
    precedence: int         # 1 = remedy-specific … 4 = provisional
    source: str             # human-readable provenance


# --- Registry ---

class ProcedureRuleRegistry:
    """
    Collection of ProcedureRules, built from existing project data.

    Phase 1: rules derived from RemediesDatabase + constants.
    Phase 2+: add remedy-specific / provisional rules via add_rule().
    """

    def __init__(self):
        self.rules: List[ProcedureRule] = []
        self._build_from_existing_data()

    def _build_from_existing_data(self):
        """Derive rules from existing authoritative project constants."""
        from .remedies import RemediesDatabase
        db = RemediesDatabase()

        for planet, remedy in db.remedies.items():
            # --- Day ---
            if remedy.days:
                self.rules.append(ProcedureRule(
                    rule_id=f"{planet.name}_DAY",
                    category="general",
                    planet=planet,
                    fields={"day": remedy.days[0]},
                    precedence=3,
                    source="remedies.py PlanetaryRemedy.days",
                ))

            # --- Metal (from top-level metals list) ---
            if remedy.metals:
                self.rules.append(ProcedureRule(
                    rule_id=f"{planet.name}_METAL",
                    category="general",
                    planet=planet,
                    fields={"metal": remedy.metals[0]},
                    precedence=3,
                    source="remedies.py PlanetaryRemedy.metals",
                ))

            # --- Count (first number) ---
            if remedy.numbers:
                self.rules.append(ProcedureRule(
                    rule_id=f"{planet.name}_COUNT",
                    category="general",
                    planet=planet,
                    fields={"count": remedy.numbers[0]},
                    precedence=3,
                    source="remedies.py PlanetaryRemedy.numbers",
                ))

            # --- Color (first color) ---
            if remedy.colors:
                self.rules.append(ProcedureRule(
                    rule_id=f"{planet.name}_COLOR",
                    category="general",
                    planet=planet,
                    fields={"color": remedy.colors[0]},
                    precedence=3,
                    source="remedies.py PlanetaryRemedy.colors",
                ))

            # --- Mantra (from constants) ---
            mantra = PLANET_MANTRAS.get(planet)
            if mantra:
                self.rules.append(ProcedureRule(
                    rule_id=f"{planet.name}_MANTRA",
                    category="general",
                    planet=planet,
                    fields={"mantra": mantra},
                    precedence=3,
                    source="constants.py PLANET_MANTRAS",
                ))

            # --- Deity (from constants) ---
            deity = PLANET_DEITIES.get(planet)
            if deity:
                self.rules.append(ProcedureRule(
                    rule_id=f"{planet.name}_DEITY",
                    category="general",
                    planet=planet,
                    fields={"deity": deity},
                    precedence=3,
                    source="constants.py PLANET_DEITIES",
                ))

            # Gemstone procedure fields: these source fields explicitly describe
            # gemstone wearing/application, rather than planetary associations.
            for field_name in ("name", "finger", "weight", "metal", "time"):
                value = remedy.gemstone_details.get(field_name)
                if value:
                    self.rules.append(ProcedureRule(
                        rule_id=f"{planet.name}_GEM_{field_name.upper()}",
                        category="gemstone",
                        planet=planet,
                        fields={field_name: value},
                        precedence=3,
                        source="remedies.py PlanetaryRemedy.gemstone_details",
                    ))

    def add_rule(self, rule: ProcedureRule):
        """Add a rule (Phase 2+ extension point)."""
        self.rules.append(rule)

    def get_rules_for(self, planet: Planet, category: Optional[str] = None) -> List[ProcedureRule]:
        """Return rules matching planet and (optionally) category."""
        return [
            r for r in self.rules
            if r.planet == planet
            and (category is None or r.category == category or r.category == "general")
        ]


# --- Conflict Resolution ---

class ConflictResolver:
    """
    Deterministic field-level conflict resolution.

    Precedence order:
      1 remedy-specific  (highest)
      2 planetary/deity
      3 authoritative project constant
      4 provisional      (lowest)

    Equal-precedence with different values → "conflict".
    """

    @staticmethod
    def resolve_field(
        rules: List[ProcedureRule], field_name: str,
    ) -> Tuple[Optional[Any], List[str], str]:
        """
        Resolve a single field from a set of rules.

        Returns (value, conflicting_rule_ids, status):
          status = "resolved"   → value is set, no conflict
          status = "conflict"   → value is None, conflicting_rule_ids populated
          status = "unresolved" → no rule touches this field
        """
        candidates = [
            (r.rule_id, r.fields.get(field_name), r.precedence)
            for r in rules
            if field_name in r.fields
        ]
        if not candidates:
            return None, [], "unresolved"

        # Sort by precedence (lower number = higher authority)
        candidates.sort(key=lambda x: x[2])
        min_prec = candidates[0][2]
        top = [c for c in candidates if c[2] == min_prec]

        # If all top-precedence rules agree, it's resolved
        distinct_values = {str(c[1]) for c in top}
        if len(distinct_values) == 1:
            # Return winning rule_id(s) for provenance tracking
            return top[0][1], [c[0] for c in top], "resolved"

        # Equal precedence, different values → conflict
        return None, [c[0] for c in top], "conflict"


# --- Main Engine ---

# Phase 1 resolvable fields (legitimate procedure instructions from authoritative data)
_RESOLVABLE_FIELDS = ("name", "finger", "mantra", "weight", "metal", "time")

# Association-only fields (planetary associations, NOT procedure instructions)
# Presented as metadata, not as execution instructions.
_ASSOCIATION_ONLY_FIELDS = ("day", "count", "color", "deity")

# Phase 2 deferred fields (no authoritative project data yet)
_DEFERRED_FIELDS = (
    "tithi", "nakshatra", "muhurta", "direction", "duration",
    "location", "tradition", "oil", "ritu", "gender", "age", "script",
)


def merge_procedures(general, gemstone):
    """Merge general-category and gemstone-category ProcedureInstructions.

    Returns a raw dict (callers apply JSON serialization). Gemstone rules
    supply finger/weight/time; general supplies mantra/metal. Equal-precedence
    differing values surface as a conflict (never silently overwritten).
    """
    by_field = {}
    for s in general.sources + gemstone.sources:
        by_field.setdefault(s.field, []).append(s)

    resolved = {}
    conflicts = []
    for field, ss in by_field.items():
        non_assoc = [s for s in ss if s.source_type != "association"]
        if non_assoc:
            distinct = {str(s.value) for s in non_assoc}
            if len(distinct) == 1:
                resolved[field] = non_assoc[0].value
            else:
                conflicts.append({
                    "field": field,
                    "conflicting_rule_ids": [s.rule_id for s in non_assoc],
                    "candidate_values": [s.value for s in non_assoc],
                })

    conflict_fields = {c["field"] for c in conflicts}
    associations = {}
    for s in general.sources + gemstone.sources:
        if s.source_type == "association":
            associations.setdefault(s.field, s.value)

    deferred = [f for f in gemstone.deferred_fields if f not in conflict_fields]
    resolvable_missing = [f for f in _RESOLVABLE_FIELDS if f not in resolved and f not in conflict_fields]
    unresolved = sorted(set(resolvable_missing + deferred), key=lambda x: (0, x) if x in ("finger", "weight", "time") else (1, x))

    resolvable_resolved = {f for f in resolved if f in _RESOLVABLE_FIELDS}
    if conflicts:
        status = "conflict"
    elif len(resolvable_resolved) == len(_RESOLVABLE_FIELDS):
        status = "resolved"
    elif resolvable_resolved:
        status = "partially_resolved"
    else:
        status = "unresolved"

    return {
        "planet": general.planet.name,
        "category": "general",
        "remedy_name": general.remedy_name,
        "procedure_status": status,
        "resolved": resolved,
        "associations": associations,
        "unresolved_fields": unresolved,
        "deferred_fields": deferred,
        "conflicts": conflicts,
        "sources": general.sources + gemstone.sources,
        "priority": general.priority,
    }


class ProcedureResolver:
    """
    Deterministic procedure-resolution engine.

    Usage:
        resolver = ProcedureResolver()
        instruction = resolver.resolve(planet, category, remedy_name, priority)
    """

    def __init__(self, registry: Optional[ProcedureRuleRegistry] = None):
        self.registry = registry or ProcedureRuleRegistry()

    def resolve(
        self,
        planet: Planet,
        category: str,
        remedy_name: str,
        priority: Optional[str] = None,
    ) -> ProcedureInstruction:
        """
        Resolve procedure fields for a single remedy.

        Returns a ProcedureInstruction with resolved values, unresolved list,
        and any conflicts — never fabricates missing data.
        """
        rules = self.registry.get_rules_for(planet, category)

        instruction = ProcedureInstruction(
            planet=planet,
            category=category,
            remedy_name=remedy_name,
            status=ProcedureStatus.UNRESOLVED,
            priority=priority,
        )

        resolved_count = 0
        conflict_count = 0

        for fname in _RESOLVABLE_FIELDS:
            value, conflict_ids, status = ConflictResolver.resolve_field(rules, fname)

            if status == "resolved":
                setattr(instruction, fname, value)
                instruction.sources.append(SourceReference(
                    field=fname,
                    rule_id=conflict_ids[0] if conflict_ids else "unknown",
                    source_type="existing_project_constant",
                    value=value,
                ))
                resolved_count += 1

            elif status == "conflict":
                instruction.conflicts.append(FieldConflict(
                    field=fname,
                    conflicting_rule_ids=conflict_ids,
                    candidate_values=[value] if value is not None else [],
                ))
                conflict_count += 1

            else:  # unresolved
                instruction.unresolved_fields.append(fname)

        # Association-only fields: resolve values but mark as association, not procedure
        for fname in _ASSOCIATION_ONLY_FIELDS:
            value, conflict_ids, status = ConflictResolver.resolve_field(rules, fname)
            if status == "resolved":
                instruction.sources.append(SourceReference(
                    field=fname,
                    rule_id=conflict_ids[0] if conflict_ids else "unknown",
                    source_type="association",
                    value=value,
                ))

        instruction.unresolved_fields.extend(_DEFERRED_FIELDS)
        instruction.deferred_fields = list(_DEFERRED_FIELDS)

        # Determine overall status
        if conflict_count > 0:
            instruction.status = ProcedureStatus.CONFLICT
        elif resolved_count == len(_RESOLVABLE_FIELDS):
            instruction.status = ProcedureStatus.RESOLVED
        elif resolved_count > 0:
            instruction.status = ProcedureStatus.PARTIALLY_RESOLVED
        else:
            instruction.status = ProcedureStatus.UNRESOLVED

        return instruction
