"""
Structured Rule Registry + Evidence / Provenance Infrastructure (SPEC 8 Phase 1G)
==================================================================================
A generic, provenance-bearing representation for source-grounded rules. This is
INFRASTRUCTURE ONLY — it defines the data structures a future rule engine will
use, but populates ZERO production astrology rules and performs no
recommendation/evaluation behaviour.

The architecture keeps these layers distinct and traceable:

    calculated fact -> rule -> source/provenance -> output -> procedure

and represents *why a rule did not fire* as explicitly as *that* it fired.

This module is additive: it does NOT migrate, rewrite, or touch SPEC 7's
``ProcedureRule`` / ``ProcedureRuleRegistry`` / ``ProcedureInstruction``. Those
remain frozen and unchanged. This registry lives alongside them.

Design notes (from the Phase 1F audit):
- No classical text is machine-readable; ``source`` is a title string and
  ``source_locator`` is structured but optional (None when unknown — never
  fabricated).
- ``evidence_status`` is explicit and must be assigned, never inferred from a
  non-empty ``source`` string.
- ``tradition`` is a controlled enum; no universal precedence between
  traditions is assumed (a precedence policy is future work).
- ``rule_type`` distinguishes ASSOCIATION from PROCEDURE — an association rule
  never auto-converts into a procedure instruction.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, Mapping, Optional, Tuple


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class Tradition(str, Enum):
    CLASSICAL_JYOTISH = "classical_jyotish"
    LAL_KITAB = "lal_kitab"
    PURANIC = "puranic"
    AYURVEDA = "ayurveda"
    YOGA = "yoga"
    TANTRA = "tantra"


class EvidenceStatus(str, Enum):
    SOURCED = "sourced"
    PROVISIONAL = "provisional"
    UNSUPPORTED = "unsupported"


class RuleType(str, Enum):
    ASSOCIATION = "association"
    CONTEXT = "context"
    TIMING = "timing"
    PROCEDURE = "procedure"
    RECOMMENDATION = "recommendation"
    DOCTRINE = "doctrine"


class ConditionOperator(str, Enum):
    EQUALS = "equals"
    NOT_EQUALS = "not_equals"
    IN = "in"
    NOT_IN = "not_in"


class RuleOutcomeStatus(str, Enum):
    MATCHED = "matched"
    NO_VALIDATED_RULE = "no_validated_rule"
    RULE_NOT_MATCHED = "rule_not_matched"
    BLOCKED_BY_SAFETY = "blocked_by_safety"
    CONFLICT = "conflict"
    PROVISIONAL_DISABLED = "provisional_disabled"
    EVIDENCE_GAP = "evidence_gap"


# ---------------------------------------------------------------------------
# Source locator
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class SourceLocator:
    """Structured source locator. All fields optional; None means unknown.

    A source title with an absent locator (all-None) is preserved honestly —
    the source is named but NOT claimed to be fully traceable.
    """

    source_title: Optional[str] = None
    book: Optional[str] = None
    chapter: Optional[str] = None
    section: Optional[str] = None
    verse: Optional[str] = None
    page: Optional[str] = None
    line: Optional[str] = None
    edition: Optional[str] = None
    translation: Optional[str] = None


# ---------------------------------------------------------------------------
# Conditions
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Condition:
    """A single data-only predicate: ``field <operator> value``.

    No ``eval``, no embedded executable code. Operators are a fixed, safe set.
    """

    field: str
    operator: ConditionOperator
    value: Any

    def __post_init__(self) -> None:
        if not self.field or not self.field.strip():
            raise ValueError("condition field must be non-empty")
        if self.operator in (ConditionOperator.IN, ConditionOperator.NOT_IN):
            if isinstance(self.value, (str, bytes)) or not hasattr(self.value, "__contains__"):
                raise ValueError(
                    "IN/NOT_IN requires a non-string collection value"
                )

    def matches(self, actual: Any) -> bool:
        if self.operator is ConditionOperator.EQUALS:
            return actual == self.value
        if self.operator is ConditionOperator.NOT_EQUALS:
            return actual != self.value
        if self.operator is ConditionOperator.IN:
            return actual in self.value
        if self.operator is ConditionOperator.NOT_IN:
            return actual not in self.value
        return False


# ---------------------------------------------------------------------------
# Output
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class RuleOutput:
    """Structured rule output. ``value`` is a structured payload (dict/list/…),
    not a bare recommendation string. The category is carried by ``rule_type``.
    """

    value: Any
    label: Optional[str] = None


# ---------------------------------------------------------------------------
# Rule
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class SourceRule:
    """A single source-grounded rule (data only, no behaviour)."""

    rule_id: str
    rule_type: RuleType
    tradition: Tradition
    conditions: Tuple[Condition, ...]
    output: RuleOutput
    evidence_status: EvidenceStatus
    priority: int = 0
    source: Optional[str] = None
    source_id: Optional[str] = None
    claim_id: Optional[str] = None
    source_locator: Optional[SourceLocator] = None
    convention: Optional[str] = None
    exclusions: Tuple[str, ...] = ()
    conflicts: Tuple[str, ...] = ()
    notes: Optional[str] = None
    enabled: Optional[bool] = None

    def __post_init__(self) -> None:
        # Safe enablement default: only SOURCED rules default to enabled.
        if self.enabled is None:
            object.__setattr__(
                self, "enabled", self.evidence_status is EvidenceStatus.SOURCED
            )
        if not self.rule_id or not self.rule_id.strip():
            raise ValueError("rule_id must be non-empty")
        if self.evidence_status is EvidenceStatus.UNSUPPORTED and self.enabled:
            raise ValueError("UNSUPPORTED rule cannot be enabled")
        if self.evidence_status is EvidenceStatus.SOURCED and not self.source:
            raise ValueError("SOURCED rule requires a source title")
        if self.evidence_status is EvidenceStatus.PROVISIONAL and not self.notes:
            raise ValueError("PROVISIONAL rule requires a justification note")

    def matches(self, facts: Mapping[str, Any]) -> bool:
        """True when every condition holds against ``facts`` (field -> value)."""
        return all(c.matches(facts.get(c.field)) for c in self.conditions)


# ---------------------------------------------------------------------------
# Conflict model
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class RuleConflict:
    """A recorded conflict between two rules. Preserved, never auto-resolved."""

    rule_id_a: str
    rule_id_b: str
    reason: str = ""
    tradition_a: Optional[Tradition] = None
    tradition_b: Optional[Tradition] = None


# ---------------------------------------------------------------------------
# Outcome model
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class RuleOutcome:
    """Explicit outcome of consulting the registry for a fact/context.

    Distinguishes the six "why not" states plus MATCHED. Carries structured
    metadata (rule_id, reason, conflicting ids, safety id, evidence, source).
    """

    status: RuleOutcomeStatus
    rule_id: Optional[str] = None
    reason: str = ""
    conflicting_rule_ids: Tuple[str, ...] = ()
    safety_hard_stop: Optional[str] = None
    evidence_status: Optional[EvidenceStatus] = None
    source: Optional[str] = None
    source_id: Optional[str] = None
    claim_id: Optional[str] = None
    source_locator: Optional[SourceLocator] = None
    output: Optional[RuleOutput] = None


# ---------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------

class RuleRegistry:
    """Container for SourceRule objects. Starts empty; rules are added with
    structural validation. ``evaluate`` matches enabled rules against facts."""

    def __init__(self) -> None:
        self._rules: Dict[str, SourceRule] = {}

    def add_rule(self, rule: SourceRule) -> None:
        if rule.rule_id in self._rules:
            raise ValueError("duplicate rule_id: {}".format(rule.rule_id))
        self._rules[rule.rule_id] = rule

    def get(self, rule_id: str) -> Optional[SourceRule]:
        return self._rules.get(rule_id)

    def all_rules(self) -> Tuple[SourceRule, ...]:
        return tuple(self._rules.values())

    def evaluate(self, facts: Mapping[str, Any]) -> RuleOutcome:
        """Evaluate enabled rules against ``facts`` (field -> value).

        Returns MATCHED for the first enabled matching rule, RULE_NOT_MATCHED
        when rules exist but none match, or NO_VALIDATED_RULE when empty.
        """
        if not self._rules:
            return RuleOutcome(
                status=RuleOutcomeStatus.NO_VALIDATED_RULE,
                reason="no rules registered",
            )
        for rule in self._rules.values():
            if not rule.enabled:
                continue
            if rule.matches(facts):
                return RuleOutcome(
                    status=RuleOutcomeStatus.MATCHED,
                    rule_id=rule.rule_id,
                    reason="rule matched",
                    evidence_status=rule.evidence_status,
                    source=rule.source,
                    source_id=rule.source_id,
                    claim_id=rule.claim_id,
                    source_locator=rule.source_locator,
                    output=rule.output,
                )
        return RuleOutcome(
            status=RuleOutcomeStatus.RULE_NOT_MATCHED,
            reason="no enabled rule matched the given facts",
        )

    def __len__(self) -> int:
        return len(self._rules)
