"""
Tests for the BPHS Chapter 87 Krishna Chaturdashi Rule (SPEC 8 Phase 1O-R)
===========================================================================
Proves: birth_tithi == Krishna Chaturdashi AND tithi_part in {2..6} -> verified
BPHS 87 claim -> SourceRule -> MATCHED remedial recommendation, with NO
application mapping and NO unsupported procedure fields. Part 1 must NOT match.

Run: py -m pytest test_chaturdashi_rule.py -q
"""

import pytest

from vedic_astrology.constants import Tithi
from vedic_astrology.rule_registry import (
    Condition,
    ConditionOperator,
    EvidenceStatus,
    RuleOutcomeStatus,
    RuleRegistry,
)
from vedic_astrology.source_evidence import (
    BPHS,
    BPHS_87_1_3_CLAIM,
    BPHS_87_1_3_VERIFICATION,
)
from vedic_astrology.source_registry import VerificationStatus
from vedic_astrology.source_rules import (
    BG_18_66_DOCTRINE_RULE,
    BPHS_84_GRHA_SHANTI_RULE,
    BPHS_86_AMAVASYA_BIRTH_RULE,
    BPHS_87_KRISHNA_CHATURDASHI_PARTS_2_6,
    register_amavasya_rule,
    register_astrology_rule,
    register_chaturdashi_rule,
    register_rule,
)


def _eval(birth_tithi, tithi_part):
    reg = register_chaturdashi_rule(RuleRegistry())
    return reg.evaluate({"birth_tithi": birth_tithi, "tithi_part": tithi_part})


# ===========================================================================
# Test 1 — Part 1: NO MATCH (the mandatory regression guard)
# ===========================================================================

def test_part_1_does_not_match():
    outcome = _eval(Tithi.KRISHNA_CHATURDASHI, 1)
    assert outcome.status is RuleOutcomeStatus.RULE_NOT_MATCHED
    assert outcome.rule_id is None


# ===========================================================================
# Test 2 — Part 2: MATCHED
# ===========================================================================

def test_part_2_matches():
    outcome = _eval(Tithi.KRISHNA_CHATURDASHI, 2)
    assert outcome.status is RuleOutcomeStatus.MATCHED
    assert outcome.rule_id == "BPHS_87_KRISHNA_CHATURDASHI_PARTS_2_6"


# ===========================================================================
# Test 3 — Part 6: MATCHED
# ===========================================================================

def test_part_6_matches():
    outcome = _eval(Tithi.KRISHNA_CHATURDASHI, 6)
    assert outcome.status is RuleOutcomeStatus.MATCHED
    assert outcome.rule_id == "BPHS_87_KRISHNA_CHATURDASHI_PARTS_2_6"


# ===========================================================================
# Test 4 — All six parts: 1 = no match, 2-6 = match
# ===========================================================================

def test_all_six_parts():
    expected = {1: False, 2: True, 3: True, 4: True, 5: True, 6: True}
    for part, should_match in expected.items():
        outcome = _eval(Tithi.KRISHNA_CHATURDASHI, part)
        if should_match:
            assert outcome.status is RuleOutcomeStatus.MATCHED, part
        else:
            assert outcome.status is RuleOutcomeStatus.RULE_NOT_MATCHED, part


# ===========================================================================
# Test 5 — Wrong tithi: the part number alone never triggers the rule
# ===========================================================================

def test_wrong_tithi_does_not_match():
    outcome = _eval(Tithi.AMAVASYA, 2)
    assert outcome.status is RuleOutcomeStatus.RULE_NOT_MATCHED
    outcome = _eval(Tithi.PURNIMA, 6)
    assert outcome.status is RuleOutcomeStatus.RULE_NOT_MATCHED


# ===========================================================================
# Test 6 — Provenance survives evaluation
# ===========================================================================

def test_provenance_survives_evaluation():
    outcome = _eval(Tithi.KRISHNA_CHATURDASHI, 3)
    assert outcome.claim_id == "BPHS_87_1_3"
    assert outcome.source_locator.chapter == "87"
    assert outcome.source_locator.verse == "1-3"
    assert outcome.evidence_status is EvidenceStatus.SOURCED
    assert BPHS_87_1_3_CLAIM.verification_status is VerificationStatus.CLAIM_VERIFIED
    assert BPHS_87_1_3_VERIFICATION.claim_id == "BPHS_87_1_3"
    assert outcome.source_id == BPHS.source_id


# ===========================================================================
# Test 7 — No application mapping
# ===========================================================================

def test_no_application_mapping():
    assert BPHS_87_KRISHNA_CHATURDASHI_PARTS_2_6.convention is None
    assert "no application mapping" in BPHS_87_KRISHNA_CHATURDASHI_PARTS_2_6.notes.lower()


# ===========================================================================
# Test 8 — Procedure boundary: only the source-supported recommendation
# ===========================================================================

def test_procedure_boundary_no_unsupported_fields():
    rule = BPHS_87_KRISHNA_CHATURDASHI_PARTS_2_6
    value = rule.output.value
    assert set(value.keys()) == {"action", "description"}
    assert value["action"] == "immediate_remedial_measures"
    serialized = repr(value).lower()
    for forbidden in (
        "mantra", "deity", "shiva idol", "kalash", "havan", "homa",
        "gemstone", "yantra", "colour", "color", "weekday", "fasting",
        "temple", "muhurta", "samagri", "oblation", "repetition", "count",
    ):
        assert forbidden not in serialized, forbidden


# ===========================================================================
# Test 9 — Existing rules: no regression
# ===========================================================================

def test_existing_rules_no_regression():
    # BG doctrine still matches its claim id.
    assert BG_18_66_DOCTRINE_RULE.rule_id == "BG_18_66_DOCTRINE"
    # Phase 1K still carries its application mapping.
    assert BPHS_84_GRHA_SHANTI_RULE.convention is not None
    assert "application mapping" in BPHS_84_GRHA_SHANTI_RULE.convention
    # Phase 1N still matches Amavasya independently.
    assert BPHS_86_AMAVASYA_BIRTH_RULE.claim_id == "BPHS_86_1_9"
    reg = RuleRegistry()
    register_rule(reg)
    register_astrology_rule(reg)
    register_amavasya_rule(reg)
    outcome = reg.evaluate({"birth_tithi": Tithi.AMAVASYA})
    assert outcome.status is RuleOutcomeStatus.MATCHED
    assert outcome.rule_id == "BPHS_86_AMAVASYA_BIRTH"


# ===========================================================================
# Rule construction / registry count
# ===========================================================================

def test_rule_construction():
    r = BPHS_87_KRISHNA_CHATURDASHI_PARTS_2_6
    assert r.rule_id == "BPHS_87_KRISHNA_CHATURDASHI_PARTS_2_6"
    assert r.claim_id == "BPHS_87_1_3"
    assert r.evidence_status is EvidenceStatus.SOURCED
    assert r.enabled is True
    assert len(r.conditions) == 2
    field_ops = {(c.field, c.operator) for c in r.conditions}
    assert ("birth_tithi", ConditionOperator.EQUALS) in field_ops
    assert ("tithi_part", ConditionOperator.IN) in field_ops


def test_exactly_four_rules():
    reg = RuleRegistry()
    register_rule(reg)             # BG_18_66_DOCTRINE
    register_astrology_rule(reg)   # BPHS_84_GRHA_SHANTI_DEBILITATED
    register_amavasya_rule(reg)    # BPHS_86_AMAVASYA_BIRTH
    register_chaturdashi_rule(reg) # BPHS_87_KRISHNA_CHATURDASHI_PARTS_2_6
    assert len(reg) == 4
    assert reg.get("BPHS_87_KRISHNA_CHATURDASHI_PARTS_2_6") is (
        BPHS_87_KRISHNA_CHATURDASHI_PARTS_2_6
    )
