"""
Tests for Structured Rule Registry (SPEC 8 Phase 1G)
=====================================================
Covers: rule model construction/validation, source locator, conditions,
association-vs-instruction, evidence statuses + enablement invariant, outcome
states, conflict representation, immutability, and the (empty) registry.

Run: py -m pytest test_rule_registry.py -q
"""

import pytest

from vedic_astrology.rule_registry import (
    Condition,
    ConditionOperator,
    EvidenceStatus,
    RuleConflict,
    RuleOutcome,
    RuleOutcomeStatus,
    RuleOutput,
    RuleRegistry,
    RuleType,
    SourceLocator,
    SourceRule,
    Tradition,
)


def _sourced_rule(rule_id="R1", **overrides):
    kwargs = dict(
        rule_id=rule_id,
        rule_type=RuleType.ASSOCIATION,
        tradition=Tradition.CLASSICAL_JYOTISH,
        conditions=(Condition("vara.name", ConditionOperator.EQUALS, "Monday"),),
        output=RuleOutput(value="Monday"),
        evidence_status=EvidenceStatus.SOURCED,
        source="Test Source",
    )
    kwargs.update(overrides)
    return SourceRule(**kwargs)


# ===========================================================================
# Rule model — construction & validation
# ===========================================================================

def test_valid_rule_construction():
    rule = _sourced_rule()
    assert rule.rule_id == "R1"
    assert rule.tradition is Tradition.CLASSICAL_JYOTISH
    assert rule.evidence_status is EvidenceStatus.SOURCED


def test_missing_rule_id_rejected():
    with pytest.raises(ValueError):
        _sourced_rule(rule_id="")
    with pytest.raises(ValueError):
        _sourced_rule(rule_id="   ")


def test_valid_traditions():
    for t in Tradition:
        assert t in (
            Tradition.CLASSICAL_JYOTISH, Tradition.LAL_KITAB, Tradition.PURANIC,
            Tradition.AYURVEDA, Tradition.YOGA, Tradition.TANTRA,
        )


def test_invalid_tradition_rejected():
    with pytest.raises(ValueError):
        Tradition("not_a_tradition")


def test_invalid_evidence_status_rejected():
    with pytest.raises(ValueError):
        EvidenceStatus("maybe_sourced")


# ===========================================================================
# Source locator
# ===========================================================================

def test_complete_locator():
    loc = SourceLocator(
        source_title="Shiva Purana", book="Vidyeshvara Samhita",
        chapter="1", verse="1-2", edition="Gita Press",
    )
    assert loc.source_title == "Shiva Purana"
    assert loc.verse == "1-2"


def test_partial_locator():
    loc = SourceLocator(source_title="BPHS", chapter="36")
    assert loc.chapter == "36"
    assert loc.verse is None


def test_absent_locator_all_none():
    loc = SourceLocator()
    for f in ("source_title", "book", "chapter", "section", "verse",
              "page", "line", "edition", "translation"):
        assert getattr(loc, f) is None


def test_no_fabricated_locator_on_rule():
    # A rule with a source title but no locator must keep source_locator=None.
    rule = _sourced_rule(source_locator=None)
    assert rule.source_locator is None
    assert rule.source == "Test Source"


# ===========================================================================
# Conditions
# ===========================================================================

def test_condition_equals():
    c = Condition("nakshatra", ConditionOperator.EQUALS, "ASHWINI")
    assert c.matches("ASHWINI") is True
    assert c.matches("BHARANI") is False


def test_condition_not_equals():
    c = Condition("nakshatra", ConditionOperator.NOT_EQUALS, "ASHWINI")
    assert c.matches("BHARANI") is True
    assert c.matches("ASHWINI") is False


def test_condition_in():
    c = Condition("nakshatra", ConditionOperator.IN, ["ASHWINI", "BHARANI"])
    assert c.matches("ASHWINI") is True
    assert c.matches("ROHINI") is False


def test_condition_not_in():
    c = Condition("nakshatra", ConditionOperator.NOT_IN, ["ASHWINI"])
    assert c.matches("ROHINI") is True
    assert c.matches("ASHWINI") is False


def test_malformed_in_condition_rejected():
    # IN with a bare string must be rejected (substring semantics is wrong).
    with pytest.raises(ValueError):
        Condition("nakshatra", ConditionOperator.IN, "ASHWINI")


def test_empty_condition_field_rejected():
    with pytest.raises(ValueError):
        Condition("", ConditionOperator.EQUALS, "x")


# ===========================================================================
# Association vs instruction
# ===========================================================================

def test_association_does_not_become_procedure():
    assoc = _sourced_rule(
        rule_id="ASSOC", rule_type=RuleType.ASSOCIATION,
        output=RuleOutput(value="Monday"),
    )
    proc = _sourced_rule(
        rule_id="PROC", rule_type=RuleType.PROCEDURE,
        output=RuleOutput(value="perform remedy on Monday"),
    )
    assert assoc.rule_type is RuleType.ASSOCIATION
    assert proc.rule_type is RuleType.PROCEDURE
    assert assoc.rule_type is not RuleType.PROCEDURE
    assert assoc.output != proc.output


def test_rule_types_distinct():
    assert len({RuleType.ASSOCIATION, RuleType.CONTEXT, RuleType.TIMING,
                RuleType.PROCEDURE, RuleType.RECOMMENDATION}) == 5


# ===========================================================================
# Evidence status + enablement invariant
# ===========================================================================

def test_unsupported_cannot_be_enabled():
    with pytest.raises(ValueError):
        _sourced_rule(
            evidence_status=EvidenceStatus.UNSUPPORTED, enabled=True,
            source=None,
        )


def test_unsupported_defaults_disabled():
    rule = _sourced_rule(
        evidence_status=EvidenceStatus.UNSUPPORTED, source=None, enabled=None,
    )
    assert rule.enabled is False


def test_provisional_defaults_disabled():
    rule = _sourced_rule(
        evidence_status=EvidenceStatus.PROVISIONAL,
        notes="retained for legacy; no locator", enabled=None,
    )
    assert rule.enabled is False


def test_sourced_defaults_enabled():
    rule = _sourced_rule(enabled=None)
    assert rule.enabled is True


def test_sourced_requires_source():
    with pytest.raises(ValueError):
        _sourced_rule(source=None)


def test_provisional_requires_justification():
    with pytest.raises(ValueError):
        _sourced_rule(evidence_status=EvidenceStatus.PROVISIONAL, notes=None)


# ===========================================================================
# Outcome states
# ===========================================================================

def test_all_outcome_states_representable():
    outcomes = [
        RuleOutcome(status=RuleOutcomeStatus.MATCHED, rule_id="R1"),
        RuleOutcome(status=RuleOutcomeStatus.NO_VALIDATED_RULE),
        RuleOutcome(status=RuleOutcomeStatus.RULE_NOT_MATCHED, rule_id="R1"),
        RuleOutcome(status=RuleOutcomeStatus.BLOCKED_BY_SAFETY,
                    rule_id="R1", safety_hard_stop="AGE_HARD_STOP"),
        RuleOutcome(status=RuleOutcomeStatus.CONFLICT,
                    conflicting_rule_ids=("R1", "R2")),
        RuleOutcome(status=RuleOutcomeStatus.PROVISIONAL_DISABLED, rule_id="R1"),
        RuleOutcome(status=RuleOutcomeStatus.EVIDENCE_GAP),
    ]
    assert [o.status for o in outcomes] == list(RuleOutcomeStatus)


def test_outcome_carries_metadata():
    o = RuleOutcome(
        status=RuleOutcomeStatus.CONFLICT,
        conflicting_rule_ids=("R1", "R2"),
        reason="both rules supply the same field",
    )
    assert o.conflicting_rule_ids == ("R1", "R2")
    assert "same field" in o.reason


# ===========================================================================
# Conflict model
# ===========================================================================

def test_conflict_preserved_not_resolved():
    c = RuleConflict(
        rule_id_a="R1", rule_id_b="R2",
        tradition_a=Tradition.CLASSICAL_JYOTISH, tradition_b=Tradition.LAL_KITAB,
        reason="different remedy for same planet",
    )
    assert c.rule_id_a == "R1"
    assert c.rule_id_b == "R2"
    assert c.tradition_a is not c.tradition_b


# ===========================================================================
# Immutability
# ===========================================================================

def test_rule_is_immutable():
    rule = _sourced_rule()
    with pytest.raises(Exception):
        rule.rule_id = "CHANGED"  # frozen dataclass raises FrozenInstanceError


def test_condition_is_immutable():
    c = Condition("nakshatra", ConditionOperator.EQUALS, "ASHWINI")
    with pytest.raises(Exception):
        c.value = "BHARANI"


# ===========================================================================
# Registry
# ===========================================================================

def test_registry_starts_empty():
    assert len(RuleRegistry()) == 0


def test_registry_add_and_get():
    reg = RuleRegistry()
    rule = _sourced_rule(rule_id="R1")
    reg.add_rule(rule)
    assert len(reg) == 1
    assert reg.get("R1") is rule
    assert reg.get("MISSING") is None


def test_registry_rejects_duplicate_rule_id():
    reg = RuleRegistry()
    reg.add_rule(_sourced_rule(rule_id="R1"))
    with pytest.raises(ValueError):
        reg.add_rule(_sourced_rule(rule_id="R1"))


def test_registry_contains_zero_production_rules_by_default():
    # Phase 1G invariant: no astrology rules are populated into the registry.
    assert len(RuleRegistry().all_rules()) == 0
