"""
Tests for the First Source-Explicit Birth-Tithi Recommendation (SPEC 8 Phase 1N)
================================================================================
Proves: birth_tithi == Amavasya -> verified BPHS 86 claim -> SourceRule ->
MATCHED recommendation, with NO application mapping.

Run: py -m pytest test_amavasya_rule.py -q
"""

import pytest

from vedic_astrology.constants import Tithi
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
    BPHS_86_AMAVASYA_CLAIM,
    BPHS_86_AMAVASYA_VERIFICATION,
)
from vedic_astrology.source_registry import VerificationStatus
from vedic_astrology.source_rules import (
    BG_18_66_DOCTRINE_RULE,
    BPHS_84_GRHA_SHANTI_RULE,
    BPHS_86_AMAVASYA_BIRTH_RULE,
    register_amavasya_rule,
    register_astrology_rule,
    register_rule,
)


# ===========================================================================
# Test 1 — Source claim exists
# ===========================================================================

def test_claim_exists():
    assert BPHS_86_AMAVASYA_CLAIM.claim_id == "BPHS_86_1_9"
    assert BPHS_86_AMAVASYA_CLAIM.source_id == "BPHS"


# ===========================================================================
# Test 2 — Claim is verified
# ===========================================================================

def test_claim_verified():
    assert BPHS_86_AMAVASYA_CLAIM.verification_status is VerificationStatus.CLAIM_VERIFIED
    assert BPHS_86_AMAVASYA_VERIFICATION.claim_id == "BPHS_86_1_9"


# ===========================================================================
# Test 3 — Source explicitly states the trigger (Amavasya birth)
# ===========================================================================

def test_claim_states_amavasya_trigger():
    text = BPHS_86_AMAVASYA_CLAIM.claim_text_or_summary
    assert "Amavasya" in text
    assert "born on Amavasya" in text.lower() or "Amavasya" in text


# ===========================================================================
# Test 4 — Source explicitly states the action
# ===========================================================================

def test_claim_states_remedial_action():
    text = BPHS_86_AMAVASYA_CLAIM.claim_text_or_summary
    assert "remedial measures" in text


# ===========================================================================
# Test 5 — Rule construction
# ===========================================================================

def test_rule_construction():
    r = BPHS_86_AMAVASYA_BIRTH_RULE
    assert r.rule_id == "BPHS_86_AMAVASYA_BIRTH"
    assert r.rule_type is RuleType.RECOMMENDATION
    assert r.evidence_status is EvidenceStatus.SOURCED
    assert r.source_id == "BPHS"
    assert r.claim_id == "BPHS_86_1_9"
    assert r.tradition is Tradition.CLASSICAL_JYOTISH
    assert r.enabled is True


# ===========================================================================
# Test 6 — Amavasya matches
# ===========================================================================

def test_amavasya_matches():
    reg = register_amavasya_rule(RuleRegistry())
    outcome = reg.evaluate({"birth_tithi": Tithi.AMAVASYA})
    assert outcome.status is RuleOutcomeStatus.MATCHED
    assert outcome.rule_id == "BPHS_86_AMAVASYA_BIRTH"
    assert outcome.output.value["action"] == "amavasya_birth_remedy"


# ===========================================================================
# Test 7 — Non-Amavasya does not match
# ===========================================================================

def test_non_amavasya_does_not_match():
    reg = register_amavasya_rule(RuleRegistry())
    outcome = reg.evaluate({"birth_tithi": Tithi.PURNIMA})
    assert outcome.status is RuleOutcomeStatus.RULE_NOT_MATCHED
    assert outcome.rule_id is None


# ===========================================================================
# Test 8 — Provenance survives evaluation
# ===========================================================================

def test_provenance_survives_evaluation():
    reg = register_amavasya_rule(RuleRegistry())
    outcome = reg.evaluate({"birth_tithi": Tithi.AMAVASYA})
    assert outcome.source_id == "BPHS"
    assert outcome.claim_id == "BPHS_86_1_9"
    assert outcome.source_locator.chapter == "86"
    assert outcome.output is not None


# ===========================================================================
# Test 9 — No application mapping
# ===========================================================================

def test_no_application_mapping():
    assert BPHS_86_AMAVASYA_BIRTH_RULE.convention is None
    # The rule's own notes explicitly state no mapping is required.
    assert "no application mapping" in BPHS_86_AMAVASYA_BIRTH_RULE.notes.lower()


# ===========================================================================
# Test 10 — Phase 1K rule retains its application mapping
# ===========================================================================

def test_phase_1k_rule_still_mapped():
    assert BPHS_84_GRHA_SHANTI_RULE.convention is not None
    assert "application mapping" in BPHS_84_GRHA_SHANTI_RULE.convention


# ===========================================================================
# Test 11 — BG doctrine remains doctrine
# ===========================================================================

def test_bg_doctrine_unchanged():
    assert BG_18_66_DOCTRINE_RULE.rule_type is RuleType.DOCTRINE
    assert BG_18_66_DOCTRINE_RULE.rule_type is not RuleType.RECOMMENDATION


# ===========================================================================
# Test 12 — Exactly one additional rule (2 + 1 = 3 total)
# ===========================================================================

def test_exactly_three_rules():
    reg = RuleRegistry()
    register_rule(reg)               # BG_18_66_DOCTRINE
    register_astrology_rule(reg)     # BPHS_84_GRHA_SHANTI_DEBILITATED
    register_amavasya_rule(reg)      # BPHS_86_AMAVASYA_BIRTH
    assert len(reg) == 3
    assert reg.get("BPHS_86_AMAVASYA_BIRTH") is BPHS_86_AMAVASYA_BIRTH_RULE
