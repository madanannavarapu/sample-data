"""
Tests for the Verified Source Evidence package (SPEC 8 Phase 1J-A)
===================================================================
Proves the acquired BG 18.66 evidence is structurally correct, carries a real
locator and verification record, and does NOT create any production rule.

Run: py -m pytest test_source_evidence.py -q
"""

import pytest

from vedic_astrology.rule_registry import (
    EvidenceStatus,
    RuleRegistry,
    Tradition,
)
from vedic_astrology.source_evidence import (
    BG_18_66_CLAIM,
    BG_18_66_VERIFICATION,
    BHAGAVAD_GITA,
    BPHS,
    BPHS_87_1_3_CLAIM,
    BPHS_87_1_3_VERIFICATION,
    register_evidence,
)
from vedic_astrology.source_registry import (
    ClaimType,
    SourceClaim,
    SourceRegistry,
    SourceType,
    VerificationMethod,
    VerificationStatus,
)


def test_source_artifact_metadata_is_recorded():
    assert BHAGAVAD_GITA.source_id == "BG"
    assert "Bhagavad" in BHAGAVAD_GITA.title
    assert BHAGAVAD_GITA.author is not None
    assert BHAGAVAD_GITA.language == "Sanskrit"


def test_source_record_preserves_license_or_reference():
    assert BHAGAVAD_GITA.url_or_reference is not None
    assert "public domain" in BHAGAVAD_GITA.notes.lower()
    assert BHAGAVAD_GITA.source_type is SourceType.PRIMARY_TEXT
    assert BHAGAVAD_GITA.tradition is Tradition.YOGA


def test_source_claim_preserves_locator():
    assert BG_18_66_CLAIM.locator.chapter == "18"
    assert BG_18_66_CLAIM.locator.verse == "66"
    assert BG_18_66_CLAIM.locator.book == "Bhagavad Gita"


def test_source_claim_preserves_claim_type():
    assert BG_18_66_CLAIM.claim_type is ClaimType.DOCTRINE


def test_source_claim_preserves_evidence_status():
    assert BG_18_66_CLAIM.evidence_status is EvidenceStatus.SOURCED


def test_source_claim_preserves_sanskrit_and_translation():
    assert "parityajya" in BG_18_66_CLAIM.claim_text_or_summary
    assert BG_18_66_CLAIM.translation is not None
    assert "Telang" in BG_18_66_CLAIM.translation


def test_source_verification_records_method_and_status():
    assert BG_18_66_VERIFICATION.status is VerificationStatus.CLAIM_VERIFIED
    assert BG_18_66_VERIFICATION.verification_method is VerificationMethod.CROSS_REFERENCE
    assert BG_18_66_VERIFICATION.claim_id == BG_18_66_CLAIM.claim_id


def test_verified_claim_is_distinguishable_from_unverified_claim():
    unverified = SourceClaim(claim_id="UNV", source_id="BG")
    assert BG_18_66_CLAIM.verification_status is VerificationStatus.CLAIM_VERIFIED
    assert unverified.verification_status is VerificationStatus.UNVERIFIED
    assert BG_18_66_CLAIM.verification_status is not unverified.verification_status


def test_source_registry_contains_verified_claims():
    reg = register_evidence(SourceRegistry())
    assert len(reg.all_sources()) == 2  # BG (doctrine) + BPHS (astrology)
    assert len(reg.all_claims()) == 5  # BG_18_66 + BPHS_84_26_27 + BPHS_86_1_9 + BPHS_87_1_3 + BPHS_87_4_13_PROCEDURE
    claim = reg.get_claim("BG_18_66")
    assert claim.verification_status is VerificationStatus.CLAIM_VERIFIED
    # claim -> source -> locator chain is intact
    assert reg.get_source(claim.source_id) is BHAGAVAD_GITA
    assert claim.locator.verse == "66"


def test_bphs_chapter_87_claim_is_recorded():
    assert BPHS_87_1_3_CLAIM.claim_id == "BPHS_87_1_3"
    assert BPHS_87_1_3_CLAIM.source_id == BPHS.source_id == "BPHS"
    assert BPHS_87_1_3_CLAIM.locator.chapter == "87"
    assert BPHS_87_1_3_CLAIM.locator.verse == "1-3"
    assert BPHS_87_1_3_CLAIM.claim_type is ClaimType.RECOMMENDATION
    assert BPHS_87_1_3_CLAIM.evidence_status is EvidenceStatus.SOURCED
    assert BPHS_87_1_3_CLAIM.verification_status is VerificationStatus.CLAIM_VERIFIED


def test_bphs_chapter_87_claim_preserves_six_part_division():
    text = BPHS_87_1_3_CLAIM.claim_text_or_summary
    assert "six parts" in text
    assert "first part" in text
    assert "remedial measures" in text
    translation = BPHS_87_1_3_CLAIM.translation
    assert "Divide the span of Chaturdashi in 6 parts" in translation
    assert "first part is auspicious" in translation
    assert "Second part" in translation and "Sixth part" in translation
    # the first part is explicitly distinguished from parts 2-6
    assert "parts 2-6" in text


def test_bphs_chapter_87_verification_records_method_and_status():
    assert BPHS_87_1_3_VERIFICATION.status is VerificationStatus.CLAIM_VERIFIED
    assert BPHS_87_1_3_VERIFICATION.verification_method is VerificationMethod.CROSS_REFERENCE
    assert BPHS_87_1_3_VERIFICATION.claim_id == BPHS_87_1_3_CLAIM.claim_id
    assert BPHS_87_1_3_VERIFICATION.verified_by == "manual review + cross-reference"


def test_bphs_chapter_87_claim_uses_existing_bphs_source():
    # Phase 1O-E: reuses the existing BPHS SourceRecord — no duplicate source.
    reg = register_evidence(SourceRegistry())
    claim = reg.get_claim("BPHS_87_1_3")
    assert claim is BPHS_87_1_3_CLAIM
    assert reg.get_source(claim.source_id) is BPHS
    assert len(reg.all_sources()) == 2  # BG + BPHS only, BPHS not duplicated


def test_no_rule_registry_entries_created():
    rules = RuleRegistry()
    register_evidence(SourceRegistry())
    assert len(rules) == 0


def test_evidence_is_not_a_rule():
    # The evidence package contains no SourceRule; it only references the
    # source/claim/verification models.
    assert not hasattr(BHAGAVAD_GITA, "conditions")
    assert not hasattr(BG_18_66_CLAIM, "conditions")
