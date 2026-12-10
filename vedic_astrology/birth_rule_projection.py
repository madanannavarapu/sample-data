"""
Birth-Facts -> Source-Rule Projection (SPEC 8 Phase 1Q)
======================================================

Smallest production bridge between the verified BirthFacts calculation layer
and the verified SourceRule/RuleRegistry layer. Integration only: no new
evidence, rules, remedies, procedures, calculations, or interpretation.

Flow:
    BirthFacts -> birth_facts_to_rule_facts() -> RuleRegistry.evaluate()
               -> project_rule_outcome()      -> BirthRuleResult (+ to_dict)

Production registry contents (imported from source_rules.py, never redefined):

- BG_18_66_DOCTRINE
      Doctrine rule, NOT birth-triggered: its only condition is
      claim_id == "BG_18_66", a doctrine reference the BirthFacts adapter
      never emits. It is registered so the production registry holds the
      complete four-rule set, but it cannot match from a birth instant.
      Existing behaviour preserved exactly.

- BPHS_84_GRHA_SHANTI_DEBILITATED
      Requires the fact ``dignity`` == "debilitated". BirthFacts carries no
      planetary-dignity fact, and inventing one is forbidden. The rule stays
      registered with its application-mapping convention intact; it simply
      cannot match from BirthFacts alone. Existing behaviour preserved.

- BPHS_86_AMAVASYA_BIRTH
      Trigger: birth_tithi == Tithi.AMAVASYA. Matchable from BirthFacts.

- BPHS_87_KRISHNA_CHATURDASHI_PARTS_2_6
      Trigger: birth_tithi == Tithi.KRISHNA_CHATURDASHI AND
      tithi_part IN (2..6). Matchable from BirthFacts.

Provenance joins (RuleOutcome deliberately does not carry these two fields;
the projection recovers them instead of mutating the frozen rule layer):

- verification_status: claim_id -> SourceRegistry.get_claim()
                       -> SourceClaim.verification_status
- convention:          rule_id  -> RuleRegistry.get() -> SourceRule.convention

The None vs "application mapping: ..." distinction is preserved verbatim.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import Enum
from typing import Any, Dict, Mapping, Optional

from .birth_facts import BirthFacts
from .constants import Tithi
from .rule_registry import (
    EvidenceStatus,
    RuleOutcome,
    RuleOutcomeStatus,
    RuleOutput,
    RuleRegistry,
    SourceLocator,
)
from .source_evidence import register_evidence
from .source_registry import SourceRegistry, VerificationStatus
from .source_rules import (
    register_amavasya_rule,
    register_astrology_rule,
    register_chaturdashi_rule,
    register_rule,
)


def birth_facts_to_rule_facts(birth_facts: BirthFacts) -> Dict[str, Any]:
    """Map BirthFacts to the fact dict the existing SourceRules evaluate.

    Emits only facts required by existing rule conditions (birth_tithi,
    tithi_part); nothing speculative. ``TithiInfo.number`` (int) is converted
    to the ``Tithi`` enum because the rules compare against ``Tithi`` members
    (plain Enum, not IntEnum) — a raw int never matches.
    """
    return {
        "birth_tithi": Tithi(birth_facts.tithi.number),
        "tithi_part": birth_facts.tithi_part,
    }


def build_production_rule_registry() -> RuleRegistry:
    """Assemble the production registry from the four existing rule factories."""
    registry = RuleRegistry()
    register_rule(registry)
    register_astrology_rule(registry)
    register_amavasya_rule(registry)
    register_chaturdashi_rule(registry)
    return registry


def build_evidence_registry() -> SourceRegistry:
    """SourceRegistry with the verified claims, for the verification join."""
    return register_evidence(SourceRegistry())


@dataclass(frozen=True)
class BirthRuleResult:
    """Projected, provenance-complete result of evaluating BirthFacts against
    the production rule registry.

    Retains the RuleOutcome fields plus the two joined fields
    (verification_status, convention) and the actual evaluation facts.
    """

    status: RuleOutcomeStatus
    trigger_facts: Mapping[str, Any]
    rule_id: Optional[str] = None
    output: Optional[RuleOutput] = None
    source: Optional[str] = None
    source_id: Optional[str] = None
    claim_id: Optional[str] = None
    source_locator: Optional[SourceLocator] = None
    evidence_status: Optional[EvidenceStatus] = None
    verification_status: Optional[VerificationStatus] = None
    convention: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Deterministic JSON-safe dict. Enums serialize to their values;
        Tithi serializes to its member name; SourceLocator drops unknown
        (None) fields; structured output is kept as value+label, never
        flattened to a string."""
        return {
            "rule_id": self.rule_id,
            "status": self.status.value,
            "trigger_facts": _serialize_facts(self.trigger_facts),
            "output": asdict(self.output) if self.output else None,
            "source": self.source,
            "source_id": self.source_id,
            "claim_id": self.claim_id,
            "source_locator": _serialize_locator(self.source_locator),
            "evidence_status": (
                self.evidence_status.value if self.evidence_status else None
            ),
            "verification_status": (
                self.verification_status.value if self.verification_status else None
            ),
            "convention": self.convention,
        }


def _serialize_facts(facts: Mapping[str, Any]) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    for key, value in facts.items():
        if isinstance(value, Tithi):
            out[key] = value.name
        elif isinstance(value, Enum):
            out[key] = value.value
        else:
            out[key] = value
    return out


def _serialize_locator(locator: Optional[SourceLocator]) -> Optional[Dict[str, Any]]:
    if locator is None:
        return None
    return {k: v for k, v in asdict(locator).items() if v is not None}


def project_rule_outcome(
    outcome: RuleOutcome,
    trigger_facts: Mapping[str, Any],
    rule_registry: RuleRegistry,
    evidence_registry: SourceRegistry,
) -> BirthRuleResult:
    """Project a RuleOutcome into a BirthRuleResult, joining provenance.

    - convention: resolved from the registered SourceRule by rule_id
      (preserves None vs the application-mapping string verbatim).
    - verification_status: resolved from the SourceClaim by claim_id.
    Both joins yield None when the outcome did not match a rule/claim.
    """
    convention: Optional[str] = None
    if outcome.rule_id:
        rule = rule_registry.get(outcome.rule_id)
        if rule is not None:
            convention = rule.convention

    verification_status: Optional[VerificationStatus] = None
    if outcome.claim_id:
        claim = evidence_registry.get_claim(outcome.claim_id)
        if claim is not None:
            verification_status = claim.verification_status

    return BirthRuleResult(
        status=outcome.status,
        rule_id=outcome.rule_id,
        output=outcome.output,
        source=outcome.source,
        source_id=outcome.source_id,
        claim_id=outcome.claim_id,
        source_locator=outcome.source_locator,
        evidence_status=outcome.evidence_status,
        verification_status=verification_status,
        convention=convention,
        trigger_facts=dict(trigger_facts),
    )


def evaluate_birth_facts(birth_facts: BirthFacts) -> BirthRuleResult:
    """End-to-end: BirthFacts -> facts -> production registry -> projection."""
    rule_registry = build_production_rule_registry()
    evidence_registry = build_evidence_registry()
    facts = birth_facts_to_rule_facts(birth_facts)
    outcome = rule_registry.evaluate(facts)
    return project_rule_outcome(outcome, facts, rule_registry, evidence_registry)
