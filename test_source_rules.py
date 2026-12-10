"""
Tests for the First Verified SourceRule (SPEC 8 Phase 1J)
==========================================================
Proves the evidence-to-rule pipeline: BG_18_66 SourceClaim -> SourceRule ->
RuleRegistry -> evaluation -> provenance-preserving outcome.

Run: py -m pytest test_source_rules.py -q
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
    BG_18_66_CLAIM,
    BG_18_66_VERIFICATION,
    BHAGAVAD_GITA,
)
from vedic_astrology.source_rules import BG_18_66_DOCTRINE_RULE, register_rule


# ===========================================================================
# TEST 1 — Verified claim can produce the rule
# ===========================================================================

def test_rule_carries_full_provenance():
    r = BG_18_66_DOCTRINE_RULE
    assert r.rule_id == "BG_18_66_DOCTRINE"
    assert r.rule_type is RuleType.DOCTRINE
    assert r.source_id == BHAGAVAD_GITA.source_id == "BG"
    assert r.claim_id == BG_18_66_CLAIM.claim_id == "BG_18_66"
    assert r.evidence_status is EvidenceStatus.SOURCED
    assert r.source_locator is BG_18_66_CLAIM.locator
    assert r.source_locator.chapter == "18"
    assert r.source_locator.verse == "66"
    assert r.enabled is True


def test_rule_links_to_verification():
    # The verification record references the same claim_id as the rule.
    assert BG_18_66_VERIFICATION.claim_id == BG_18_66_DOCTRINE_RULE.claim_id
    assert BG_18_66_VERIFICATION.status.value == "claim_verified"


# ===========================================================================
# TEST 2 — Rule registers successfully
# ===========================================================================

def test_rule_registers_once():
    reg = register_rule(RuleRegistry())
    assert len(reg) == 1
    assert reg.get("BG_18_66_DOCTRINE") is BG_18_66_DOCTRINE_RULE


# ===========================================================================
# TEST 3 — Matching explicit doctrine reference
# ===========================================================================

def test_matching_doctrine_reference_matches():
    reg = register_rule(RuleRegistry())
    outcome = reg.evaluate({"claim_id": "BG_18_66"})
    assert outcome.status is RuleOutcomeStatus.MATCHED
    assert outcome.rule_id == "BG_18_66_DOCTRINE"
    assert "śaraṇāgati" in outcome.output.value["doctrine"]
    assert outcome.output.label is not None


# ===========================================================================
# TEST 4 — Nonmatching input
# ===========================================================================

def test_nonmatching_reference_returns_rule_not_matched():
    reg = register_rule(RuleRegistry())
    outcome = reg.evaluate({"claim_id": "BG_2_20"})
    assert outcome.status is RuleOutcomeStatus.RULE_NOT_MATCHED
    assert outcome.rule_id is None


# ===========================================================================
# TEST 5 — Provenance survives evaluation
# ===========================================================================

def test_provenance_survives_evaluation():
    reg = register_rule(RuleRegistry())
    outcome = reg.evaluate({"claim_id": "BG_18_66"})
    assert outcome.rule_id == "BG_18_66_DOCTRINE"
    assert outcome.source_id == "BG"
    assert outcome.claim_id == "BG_18_66"
    assert outcome.source_locator.verse == "66"
    assert outcome.evidence_status is EvidenceStatus.SOURCED


# ===========================================================================
# TEST 6 — Unverified claim cannot become SOURCED rule
# ===========================================================================

def test_unverified_claim_cannot_be_active_sourced_rule():
    # A rule whose evidence is only PROVISIONAL (as for an unverified claim)
    # must default to disabled.
    provisional = SourceRule(
        rule_id="UNVERIFIED_EXAMPLE",
        rule_type=RuleType.DOCTRINE,
        tradition=Tradition.YOGA,
        conditions=(Condition("claim_id", ConditionOperator.EQUALS, "X"),),
        output=RuleOutput(value="unverified doctrine"),
        evidence_status=EvidenceStatus.PROVISIONAL,
        source="Some Source",
        notes="unverified claim retained provisionally",
    )
    assert provisional.enabled is False
    # UNSUPPORTED cannot be enabled at all (existing validation).
    with pytest.raises(ValueError):
        SourceRule(
            rule_id="UNSUPPORTED_EXAMPLE",
            rule_type=RuleType.DOCTRINE,
            tradition=Tradition.YOGA,
            conditions=(Condition("claim_id", ConditionOperator.EQUALS, "X"),),
            output=RuleOutput(value="x"),
            evidence_status=EvidenceStatus.UNSUPPORTED,
            enabled=True,
        )


# ===========================================================================
# TEST 7 — Duplicate rule rejected
# ===========================================================================

def test_duplicate_rule_rejected():
    reg = register_rule(RuleRegistry())
    with pytest.raises(ValueError):
        reg.add_rule(BG_18_66_DOCTRINE_RULE)
    assert len(reg) == 1


# ===========================================================================
# TEST 8 — No astrology semantics
# ===========================================================================

def test_no_astrology_semantics():
    r = BG_18_66_DOCTRINE_RULE
    assert r.rule_type is RuleType.DOCTRINE
    assert r.rule_type is not RuleType.RECOMMENDATION
    assert r.rule_type is not RuleType.PROCEDURE
    # The only condition field is an evidence/doctrine reference, not an
    # astrology field.
    assert {c.field for c in r.conditions} == {"claim_id"}
    assert "planet" not in r.conditions[0].field
    assert "nakshatra" not in r.conditions[0].field
