"""
Tests for the First Verified Astrology Recommendation (SPEC 8 Phase 1K)
========================================================================
Proves the astrology-fact -> verified-source-claim -> rule -> recommendation
chain, and that it is genuinely source-backed (not an inferred association).

Run: py -m pytest test_astrology_rule.py -q
"""

import pytest

from vedic_astrology.rule_registry import (
    Condition,
    ConditionOperator,
    EvidenceStatus,
    RuleOutcomeStatus,
    RuleOutput,
    RuleRegistry,
    RuleType,
    SourceRule,
    Tradition,
)
from vedic_astrology.source_evidence import (
    BPHS,
    BPHS_84_GRHA_SHANTI_CLAIM,
    BPHS_84_GRHA_SHANTI_VERIFICATION,
)
from vedic_astrology.source_rules import (
    BG_18_66_DOCTRINE_RULE,
    BPHS_84_GRHA_SHANTI_RULE,
    register_astrology_rule,
    register_rule,
)


# ===========================================================================
# TEST 1 — Source claim is verified
# ===========================================================================

def test_claim_is_verified():
    assert BPHS_84_GRHA_SHANTI_CLAIM.claim_id == "BPHS_84_26_27"
    assert BPHS_84_GRHA_SHANTI_CLAIM.source_id == "BPHS"
    assert BPHS_84_GRHA_SHANTI_CLAIM.locator.chapter == "84"
    assert BPHS_84_GRHA_SHANTI_CLAIM.evidence_status is EvidenceStatus.SOURCED
    assert BPHS_84_GRHA_SHANTI_CLAIM.verification_status.value == "claim_verified"
    assert BPHS_84_GRHA_SHANTI_VERIFICATION.claim_id == "BPHS_84_26_27"


# ===========================================================================
# TEST 2 — Source explicitly supports astrology -> recommendation
# ===========================================================================

def test_claim_explicitly_states_condition_and_recommendation():
    text = BPHS_84_GRHA_SHANTI_CLAIM.claim_text_or_summary
    # Astrological condition present.
    assert "adverse effects" in text
    # Recommended action present.
    assert "worship and appeasing" in text
    # Correctly classified as a recommendation, not a doctrine/association.
    assert BPHS_84_GRHA_SHANTI_CLAIM.claim_type.value == "recommendation"


# ===========================================================================
# TEST 3 — Rule construction
# ===========================================================================

def test_rule_construction():
    r = BPHS_84_GRHA_SHANTI_RULE
    assert r.rule_id == "BPHS_84_GRHA_SHANTI_DEBILITATED"
    assert r.rule_type is RuleType.RECOMMENDATION
    assert r.tradition is Tradition.CLASSICAL_JYOTISH
    assert r.source_id == "BPHS"
    assert r.claim_id == "BPHS_84_26_27"
    assert r.evidence_status is EvidenceStatus.SOURCED
    assert r.conditions[0].field == "dignity"
    assert r.conditions[0].operator is ConditionOperator.EQUALS
    assert r.conditions[0].value == "debilitated"
    assert r.enabled is True


# ===========================================================================
# TEST 4 — Matching astrology fact
# ===========================================================================

def test_matching_astrology_fact():
    reg = register_astrology_rule(RuleRegistry())
    outcome = reg.evaluate({"dignity": "debilitated"})
    assert outcome.status is RuleOutcomeStatus.MATCHED
    assert outcome.rule_id == "BPHS_84_GRHA_SHANTI_DEBILITATED"
    assert outcome.output.value["action"] == "graha_shanti"


# ===========================================================================
# TEST 5 — Nonmatching astrology fact
# ===========================================================================

def test_nonmatching_astrology_fact():
    reg = register_astrology_rule(RuleRegistry())
    outcome = reg.evaluate({"dignity": "exalted"})
    assert outcome.status is RuleOutcomeStatus.RULE_NOT_MATCHED
    assert outcome.rule_id is None
    assert outcome.output is None


# ===========================================================================
# TEST 6 — Provenance survives evaluation
# ===========================================================================

def test_provenance_survives_evaluation():
    reg = register_astrology_rule(RuleRegistry())
    outcome = reg.evaluate({"dignity": "debilitated"})
    assert outcome.rule_id == "BPHS_84_GRHA_SHANTI_DEBILITATED"
    assert outcome.source_id == "BPHS"
    assert outcome.claim_id == "BPHS_84_26_27"
    assert outcome.source_locator.chapter == "84"
    assert outcome.evidence_status is EvidenceStatus.SOURCED


# ===========================================================================
# TEST 7 — Unverified claim cannot become active SOURCED rule
# ===========================================================================

def test_unverified_claim_cannot_be_active_sourced_rule():
    provisional = SourceRule(
        rule_id="UNVERIFIED_ASTROLOGY_EXAMPLE",
        rule_type=RuleType.RECOMMENDATION,
        tradition=Tradition.CLASSICAL_JYOTISH,
        conditions=(Condition("dignity", ConditionOperator.EQUALS, "debilitated"),),
        output=RuleOutput(value="appease the planet"),
        evidence_status=EvidenceStatus.PROVISIONAL,
        source="Some Source",
        notes="retained provisionally, locator unverified",
    )
    assert provisional.enabled is False
    with pytest.raises(ValueError):
        SourceRule(
            rule_id="UNSUPPORTED_ASTROLOGY_EXAMPLE",
            rule_type=RuleType.RECOMMENDATION,
            tradition=Tradition.CLASSICAL_JYOTISH,
            conditions=(Condition("dignity", ConditionOperator.EQUALS, "debilitated"),),
            output=RuleOutput(value="x"),
            evidence_status=EvidenceStatus.UNSUPPORTED,
            enabled=True,
        )


# ===========================================================================
# TEST 8 — Exactly one new astrology rule (doctrine + astrology = 2 total)
# ===========================================================================

def test_exactly_one_new_astrology_rule():
    reg = RuleRegistry()
    register_rule(reg)  # BG_18_66_DOCTRINE (Phase 1J)
    register_astrology_rule(reg)  # BPHS_84_GRHA_SHANTI (Phase 1K)
    assert len(reg) == 2
    types = {r.rule_type for r in reg.all_rules()}
    assert RuleType.DOCTRINE in types
    assert RuleType.RECOMMENDATION in types


# ===========================================================================
# TEST 9 — No inferred procedure
# ===========================================================================

def test_no_inferred_procedure_details():
    value = BPHS_84_GRHA_SHANTI_RULE.output.value
    for unsupported in ("day", "time", "count", "colour", "color", "metal", "gemstone"):
        assert unsupported not in value


# ===========================================================================
# TEST 10 — No astrology mapping from BG 18.66
# ===========================================================================

def test_bg_18_66_remains_doctrine():
    assert BG_18_66_DOCTRINE_RULE.rule_type is RuleType.DOCTRINE
    assert BG_18_66_DOCTRINE_RULE.rule_type is not RuleType.RECOMMENDATION
    assert {c.field for c in BG_18_66_DOCTRINE_RULE.conditions} == {"claim_id"}


# ===========================================================================
# TEST 11 — Application mapping is explicitly distinguished from source claim
# ===========================================================================

def test_application_mapping_is_explicitly_labeled():
    # The rule must NOT overstate the source: BPHS establishes "adverse planet
    # -> appease"; the "debilitated" trigger is the application's proxy.
    notes = BPHS_84_GRHA_SHANTI_RULE.notes
    assert "SOURCE CLAIM" in notes
    assert "APPLICATION MAPPING" in notes
    assert "does NOT itself" in notes
    assert "proxy" in BPHS_84_GRHA_SHANTI_RULE.convention
    # The claim itself is purely about the source statement.
    claim_notes = BPHS_84_GRHA_SHANTI_CLAIM.notes
    assert "application decision" in claim_notes
