"""
Tests for Source Acquisition & Verification Infrastructure (SPEC 8 Phase 1I)
=============================================================================
Covers: SourceRecord, SourceLocator, SourceClaim, verification statuses,
provenance preservation, claim/rule separation, and integrity invariants.

Run: py -m pytest test_source_registry.py -q
"""

import pytest

from vedic_astrology.rule_registry import (
    EvidenceStatus,
    RuleRegistry,
    SourceLocator,
    Tradition,
)
from vedic_astrology.source_registry import (
    ClaimType,
    SourceClaim,
    SourceRecord,
    SourceRegistry,
    SourceType,
    SourceVerification,
    VerificationMethod,
    VerificationStatus,
)


def _source(source_id="S1", **overrides):
    kwargs = dict(source_id=source_id, title="Brihat Parashara Hora Shastra")
    kwargs.update(overrides)
    return SourceRecord(**kwargs)


def _claim(claim_id="C1", source_id="S1", **overrides):
    kwargs = dict(claim_id=claim_id, source_id=source_id)
    kwargs.update(overrides)
    return SourceClaim(**kwargs)


# ===========================================================================
# SourceRecord
# ===========================================================================

def test_valid_source():
    s = _source()
    assert s.source_id == "S1"
    assert s.title == "Brihat Parashara Hora Shastra"


def test_source_requires_id():
    with pytest.raises(ValueError):
        _source(source_id="")
    with pytest.raises(ValueError):
        _source(source_id="  ")


def test_source_requires_title():
    with pytest.raises(ValueError):
        _source(title="")


def test_source_optional_metadata_absent_by_default():
    s = _source()
    assert s.author is None
    assert s.tradition is None
    assert s.source_type is None
    assert s.publication_year is None
    assert s.artifact_hash is None


def test_source_tradition_validation():
    s = _source(tradition=Tradition.CLASSICAL_JYOTISH)
    assert s.tradition is Tradition.CLASSICAL_JYOTISH
    with pytest.raises(ValueError):
        Tradition("unknown_tradition")


def test_source_type_values():
    s = _source(source_type=SourceType.PRIMARY_TEXT)
    assert s.source_type is SourceType.PRIMARY_TEXT


# ===========================================================================
# SourceLocator (reused from rule_registry)
# ===========================================================================

def test_locator_chapter_verse():
    loc = SourceLocator(book="BPHS", chapter="36", verse="12")
    assert loc.chapter == "36"
    assert loc.verse == "12"


def test_locator_page_section_edition():
    loc = SourceLocator(page="183", section="4.2", edition="Gita Press")
    assert loc.page == "183"
    assert loc.section == "4.2"


def test_locator_missing():
    assert SourceLocator().chapter is None


def test_locator_partial():
    loc = SourceLocator(chapter="1")
    assert loc.chapter == "1"
    assert loc.verse is None


def test_no_fabricated_locator():
    c = _claim(locator=None)
    assert c.locator is None


# ===========================================================================
# SourceClaim
# ===========================================================================

def test_valid_claim():
    c = _claim()
    assert c.claim_id == "C1"
    assert c.source_id == "S1"


def test_claim_requires_id():
    with pytest.raises(ValueError):
        _claim(claim_id="")


def test_claim_requires_source_id():
    with pytest.raises(ValueError):
        _claim(source_id="")


def test_claim_carries_locator_and_type():
    c = _claim(
        locator=SourceLocator(chapter="36", verse="12"),
        claim_type=ClaimType.OBSERVANCE,
    )
    assert c.locator.chapter == "36"
    assert c.claim_type is ClaimType.OBSERVANCE


def test_claim_evidence_defaults_unsupported():
    # No automatic evidence inference: default is UNSUPPORTED, not SOURCED.
    c = _claim()
    assert c.evidence_status is EvidenceStatus.UNSUPPORTED


def test_claim_verification_defaults_unverified():
    c = _claim()
    assert c.verification_status is VerificationStatus.UNVERIFIED


# ===========================================================================
# Verification statuses
# ===========================================================================

def test_verification_statuses_distinct():
    assert len({
        VerificationStatus.UNVERIFIED,
        VerificationStatus.SOURCE_IDENTIFIED,
        VerificationStatus.LOCATOR_VERIFIED,
        VerificationStatus.CLAIM_VERIFIED,
        VerificationStatus.INDEPENDENTLY_VERIFIED,
        VerificationStatus.REJECTED,
    }) == 6


def test_no_false_promotion_of_status():
    # source_identified must NOT equal claim_verified.
    identified = _claim(verification_status=VerificationStatus.SOURCE_IDENTIFIED)
    verified = _claim(verification_status=VerificationStatus.CLAIM_VERIFIED)
    assert identified.verification_status is not VerificationStatus.CLAIM_VERIFIED
    assert verified.verification_status is VerificationStatus.CLAIM_VERIFIED


def test_verification_record():
    v = SourceVerification(
        verification_id="V1",
        claim_id="C1",
        status=VerificationStatus.LOCATOR_VERIFIED,
        verified_by="reviewer",
        verification_method=VerificationMethod.CROSS_REFERENCE,
        verification_date="2026-09-21",
    )
    assert v.claim_id == "C1"
    assert v.status is VerificationStatus.LOCATOR_VERIFIED
    assert v.verification_method is VerificationMethod.CROSS_REFERENCE


# ===========================================================================
# Provenance: claim -> source -> locator
# ===========================================================================

def test_claim_to_source_to_locator_preserved():
    reg = SourceRegistry()
    source = _source(source_id="S1", title="Shiva Purana")
    locator = SourceLocator(book="Vidyeshvara Samhita", chapter="1")
    claim = _claim(claim_id="C1", source_id="S1", locator=locator)

    reg.add_source(source)
    reg.add_claim(claim)

    resolved = reg.get_claim("C1")
    assert resolved.source_id == "S1"
    assert reg.get_source(resolved.source_id) is source
    assert resolved.locator is locator
    assert reg.get_source(resolved.source_id).title == "Shiva Purana"


# ===========================================================================
# Separation: SourceClaim is not a rule / recommendation
# ===========================================================================

def test_claim_does_not_create_rule():
    # The source registry has no mechanism to convert a claim into a rule.
    reg = SourceRegistry()
    assert not hasattr(reg, "add_rule")
    assert not hasattr(reg, "rules")


def test_source_claim_does_not_populate_rule_registry():
    rules = RuleRegistry()
    src = SourceRegistry()
    src.add_source(_source("S1"))
    src.add_claim(_claim("C1", "S1"))
    assert len(rules) == 0


# ===========================================================================
# Integrity / immutability
# ===========================================================================

def test_records_are_immutable():
    s = _source()
    with pytest.raises(Exception):
        s.title = "CHANGED"
    c = _claim()
    with pytest.raises(Exception):
        c.source_id = "OTHER"


def test_registry_rejects_duplicate_source_id():
    reg = SourceRegistry()
    reg.add_source(_source("S1"))
    with pytest.raises(ValueError):
        reg.add_source(_source("S1"))


def test_registry_rejects_duplicate_claim_id():
    reg = SourceRegistry()
    reg.add_source(_source("S1"))
    reg.add_claim(_claim("C1", "S1"))
    with pytest.raises(ValueError):
        reg.add_claim(_claim("C1", "S1"))


def test_registry_starts_empty():
    assert len(SourceRegistry()) == 0
    assert len(SourceRegistry().all_claims()) == 0


def test_no_automatic_evidence_inference():
    # A source name alone must never produce SOURCED.
    c = _claim(
        source_id="S1",
        claim_text_or_summary="chant mantra on Monday",
    )
    assert c.evidence_status is not EvidenceStatus.SOURCED
    assert c.evidence_status is EvidenceStatus.UNSUPPORTED
