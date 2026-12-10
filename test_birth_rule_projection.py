"""
SPEC 8 Phase 1Q tests: BirthFacts -> SourceRule projection
==========================================================

Covers the mandated checks: Tithi enum conversion in the adapter, match /
no-match behaviour of the Chaturdashi and Amavasya rules through the
production registry, provenance joins (verification_status, convention),
trigger-fact retention, no procedural expansion, JSON serialization safety,
and the documented unavailability of BPHS_84 / BG doctrine from BirthFacts.
"""

import json
from datetime import datetime
from zoneinfo import ZoneInfo

from vedic_astrology.astronomical import Location
from vedic_astrology.birth_facts import build_birth_facts
from vedic_astrology.birth_rule_projection import (
    birth_facts_to_rule_facts,
    build_production_rule_registry,
    evaluate_birth_facts,
)
from vedic_astrology.constants import Tithi
from vedic_astrology.rule_registry import EvidenceStatus, RuleOutcomeStatus
from vedic_astrology.source_registry import VerificationStatus

BLR = Location(12.9716, 77.5946, "Asia/Kolkata")
IST = ZoneInfo("Asia/Kolkata")

# Fixtures verified against the live calculation layer (Phase 1Q probe):
#   Amavasya (tithi 30)         2026-11-08 18:00 IST
#   Krishna Chaturdashi parts   2026-12-07/08 spans (parts 1, 2, 6)
#   Wrong tithi (8, part 2)     2026-09-18 17:30 IST
AMAVASYA_BF = build_birth_facts(datetime(2026, 11, 8, 18, 0, tzinfo=IST), BLR)
CHATUR_P1_BF = build_birth_facts(datetime(2026, 12, 7, 3, 0, tzinfo=IST), BLR)
CHATUR_P2_BF = build_birth_facts(datetime(2026, 12, 7, 7, 30, tzinfo=IST), BLR)
CHATUR_P6_BF = build_birth_facts(datetime(2026, 12, 8, 1, 0, tzinfo=IST), BLR)
WRONG_TITHI_BF = build_birth_facts(datetime(2026, 9, 18, 17, 30, tzinfo=IST), BLR)


def test_tithi_enum_conversion_in_adapter():
    facts = birth_facts_to_rule_facts(AMAVASYA_BF)
    assert facts["birth_tithi"] is Tithi.AMAVASYA
    assert type(facts["birth_tithi"]) is Tithi
    assert not isinstance(facts["birth_tithi"], int)
    assert isinstance(facts["tithi_part"], int)

    facts2 = birth_facts_to_rule_facts(CHATUR_P2_BF)
    assert facts2["birth_tithi"] is Tithi.KRISHNA_CHATURDASHI


def test_amavasya_birth_matches_bphs_86():
    result = evaluate_birth_facts(AMAVASYA_BF)
    assert result.status is RuleOutcomeStatus.MATCHED
    assert result.rule_id == "BPHS_86_AMAVASYA_BIRTH"
    assert result.claim_id == "BPHS_86_1_9"


def test_chaturdashi_part2_matches_bphs_87():
    result = evaluate_birth_facts(CHATUR_P2_BF)
    assert result.status is RuleOutcomeStatus.MATCHED
    assert result.rule_id == "BPHS_87_KRISHNA_CHATURDASHI_PARTS_2_6"
    assert result.trigger_facts["tithi_part"] == 2


def test_chaturdashi_part1_does_not_match():
    result = evaluate_birth_facts(CHATUR_P1_BF)
    assert result.trigger_facts["birth_tithi"] is Tithi.KRISHNA_CHATURDASHI
    assert result.trigger_facts["tithi_part"] == 1
    assert result.status is RuleOutcomeStatus.RULE_NOT_MATCHED
    assert result.rule_id is None


def test_chaturdashi_part6_matches_bphs_87():
    result = evaluate_birth_facts(CHATUR_P6_BF)
    assert result.status is RuleOutcomeStatus.MATCHED
    assert result.rule_id == "BPHS_87_KRISHNA_CHATURDASHI_PARTS_2_6"
    assert result.trigger_facts["tithi_part"] == 6


def test_wrong_tithi_with_part2_does_not_match_bphs_87():
    facts = birth_facts_to_rule_facts(WRONG_TITHI_BF)
    assert facts["birth_tithi"] is not Tithi.KRISHNA_CHATURDASHI
    assert facts["tithi_part"] == 2
    result = evaluate_birth_facts(WRONG_TITHI_BF)
    assert result.status is RuleOutcomeStatus.RULE_NOT_MATCHED
    assert result.rule_id != "BPHS_87_KRISHNA_CHATURDASHI_PARTS_2_6"


def test_provenance_projection_and_serialization():
    result = evaluate_birth_facts(CHATUR_P2_BF)
    assert result.rule_id == "BPHS_87_KRISHNA_CHATURDASHI_PARTS_2_6"
    assert result.claim_id == "BPHS_87_1_3"
    assert result.source == "Brihat Parashara Hora Shastra"
    assert result.source_id == "BPHS"
    assert result.source_locator is not None
    assert result.source_locator.chapter == "87"
    assert result.source_locator.verse == "1-3"
    assert result.evidence_status is EvidenceStatus.SOURCED
    assert result.verification_status is VerificationStatus.CLAIM_VERIFIED
    assert result.verification_status.value == "claim_verified"
    assert result.convention is None

    data = result.to_dict()
    payload = json.dumps(data)
    restored = json.loads(payload)
    assert restored["claim_id"] == "BPHS_87_1_3"
    assert restored["status"] == "matched"
    assert restored["evidence_status"] == "sourced"
    assert restored["verification_status"] == "claim_verified"
    assert restored["convention"] is None
    assert restored["trigger_facts"]["birth_tithi"] == "KRISHNA_CHATURDASHI"
    assert restored["source_locator"] == {"book": "Brihat Parashara Hora Shastra", "chapter": "87", "verse": "1-3"}
    assert isinstance(restored["output"], dict)
    assert set(restored["output"]) == {"value", "label"}


def test_trigger_facts_retained_and_faithful():
    result = evaluate_birth_facts(CHATUR_P2_BF)
    expected = birth_facts_to_rule_facts(CHATUR_P2_BF)
    assert result.trigger_facts == expected
    assert result.trigger_facts["birth_tithi"] is Tithi.KRISHNA_CHATURDASHI
    assert result.trigger_facts["tithi_part"] == 2


def test_no_procedure_expansion_in_bphs_87_output():
    result = evaluate_birth_facts(CHATUR_P2_BF)
    assert result.output is not None
    value = result.output.value
    forbidden = {
        "mantra", "count", "deity", "havan", "kalasha", "idol",
        "gemstone", "fasting", "weekday", "colour", "muhurta",
        "temple", "timing", "repetition", "procedure",
    }
    assert set(value) == {"action", "description"}
    assert not (set(value) & forbidden)
    assert value["action"] == "immediate_remedial_measures"
    output_dict = result.to_dict()["output"]
    assert set(output_dict["value"]) == {"action", "description"}
    assert not (set(output_dict["value"]) & forbidden)


def test_bg_doctrine_and_bphs_84_not_birth_triggered():
    registry = build_production_rule_registry()
    assert len(registry) == 4
    for rule_id in (
        "BG_18_66_DOCTRINE",
        "BPHS_84_GRHA_SHANTI_DEBILITATED",
        "BPHS_86_AMAVASYA_BIRTH",
        "BPHS_87_KRISHNA_CHATURDASHI_PARTS_2_6",
    ):
        assert registry.get(rule_id) is not None

    # Convention preserved verbatim on the BPHS 84 rule.
    rule_84 = registry.get("BPHS_84_GRHA_SHANTI_DEBILITATED")
    assert rule_84.convention is not None
    assert rule_84.convention.startswith("application mapping:")

    # Adapter emits no invented facts for doctrine/dignity rules.
    facts = birth_facts_to_rule_facts(AMAVASYA_BF)
    assert "dignity" not in facts
    assert "claim_id" not in facts

    # Neither rule can match from BirthFacts alone.
    for bf in (AMAVASYA_BF, CHATUR_P2_BF, WRONG_TITHI_BF):
        result = evaluate_birth_facts(bf)
        assert result.rule_id != "BG_18_66_DOCTRINE"
        assert result.rule_id != "BPHS_84_GRHA_SHANTI_DEBILITATED"
