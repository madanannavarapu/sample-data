"""
Source Acquisition & Verification Infrastructure (SPEC 8 Phase 1I)
====================================================================
Structured source metadata, claims, locators, and verification state. This
infrastructure records SOURCE EVIDENCE only — it does NOT create astrology
rules or recommendations.

Layer separation (never collapsed):

    SOURCE  ->  CLAIM  ->  VERIFICATION  ->  RULE  ->  RECOMMENDATION
                   (Phase 1I covers only the first three)

A ``SourceClaim`` is evidence. It is NOT a ``SourceRule`` and never converts
into one automatically; rule creation remains an intentional, reviewable step.

Conventions:
- Reuses ``Tradition``, ``EvidenceStatus``, and ``SourceLocator`` from
  ``rule_registry.py`` (frozen Phase 1G models) — no duplication.
- ``evidence_status`` is explicitly assigned, never inferred: a source name or
  locator alone never yields ``SOURCED``.
- ``verification_status`` is a distinct axis from evidence status: a claim may
  be ``source_identified`` yet still ``UNSUPPORTED``.
- Calculation provenance (Astronomical/Panchanga/Muhurta engines) is kept
  strictly separate from this textual-source provenance.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Dict, Optional, Tuple

from .rule_registry import EvidenceStatus, SourceLocator, Tradition


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class SourceType(str, Enum):
    PRIMARY_TEXT = "primary_text"
    COMMENTARY = "commentary"
    TRANSLATION = "translation"
    EDITION = "edition"
    SECONDARY_REFERENCE = "secondary_reference"
    MODERN_REFERENCE = "modern_reference"
    REPOSITORY_ARTIFACT = "repository_artifact"
    WEB_REFERENCE = "web_reference"


class ClaimType(str, Enum):
    DOCTRINE = "doctrine"
    ASSOCIATION = "association"
    CALCULATION = "calculation"
    TIMING = "timing"
    PROCEDURE = "procedure"
    OBSERVANCE = "observance"
    PROHIBITION = "prohibition"
    RECOMMENDATION = "recommendation"


class VerificationStatus(str, Enum):
    UNVERIFIED = "unverified"
    SOURCE_IDENTIFIED = "source_identified"
    LOCATOR_VERIFIED = "locator_verified"
    CLAIM_VERIFIED = "claim_verified"
    INDEPENDENTLY_VERIFIED = "independently_verified"
    REJECTED = "rejected"


class VerificationMethod(str, Enum):
    MANUAL_REVIEW = "manual_review"
    CROSS_REFERENCE = "cross_reference"
    EDITION_COMPARISON = "edition_comparison"
    SOURCE_ARTIFACT_CHECK = "source_artifact_check"


# ---------------------------------------------------------------------------
# Source metadata
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class SourceRecord:
    """Bibliographic metadata for one source. Only ``source_id`` and ``title``
    are required; missing metadata is left absent rather than invented."""

    source_id: str
    title: str
    author: Optional[str] = None
    tradition: Optional[Tradition] = None
    source_type: Optional[SourceType] = None
    edition: Optional[str] = None
    publisher: Optional[str] = None
    publication_year: Optional[str] = None
    translator: Optional[str] = None
    language: Optional[str] = None
    url_or_reference: Optional[str] = None
    artifact_reference: Optional[str] = None
    artifact_hash: Optional[str] = None
    notes: Optional[str] = None

    def __post_init__(self) -> None:
        if not self.source_id or not self.source_id.strip():
            raise ValueError("source_id must be non-empty")
        if not self.title or not self.title.strip():
            raise ValueError("title must be non-empty")


# ---------------------------------------------------------------------------
# Source claim
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class SourceClaim:
    """A claim extracted/referenced from a source, at a specific locator.

    This is evidence, not a rule. ``evidence_status`` defaults to UNSUPPORTED
    and ``verification_status`` to UNVERIFIED — neither is inferred.
    """

    claim_id: str
    source_id: str
    locator: Optional[SourceLocator] = None
    claim_text_or_summary: Optional[str] = None
    language: Optional[str] = None
    translation: Optional[str] = None
    claim_type: Optional[ClaimType] = None
    tradition: Optional[Tradition] = None
    evidence_status: EvidenceStatus = EvidenceStatus.UNSUPPORTED
    verification_status: VerificationStatus = VerificationStatus.UNVERIFIED
    notes: Optional[str] = None

    def __post_init__(self) -> None:
        if not self.claim_id or not self.claim_id.strip():
            raise ValueError("claim_id must be non-empty")
        if not self.source_id or not self.source_id.strip():
            raise ValueError("source_id must be non-empty")


# ---------------------------------------------------------------------------
# Verification record
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class SourceVerification:
    """A record of a verification event for a claim. Never asserts
    ``independently_verified`` without an explicit record of independence."""

    verification_id: str
    claim_id: str
    status: VerificationStatus = VerificationStatus.UNVERIFIED
    verified_by: Optional[str] = None
    verification_method: Optional[VerificationMethod] = None
    verification_date: Optional[str] = None
    verification_notes: Optional[str] = None

    def __post_init__(self) -> None:
        if not self.verification_id or not self.verification_id.strip():
            raise ValueError("verification_id must be non-empty")
        if not self.claim_id or not self.claim_id.strip():
            raise ValueError("claim_id must be non-empty")


# ---------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------

class SourceRegistry:
    """Container for SourceRecord and SourceClaim objects.

    Stores metadata only. No automatic persistence, no source acquisition, no
    rule creation."""

    def __init__(self) -> None:
        self._sources: Dict[str, SourceRecord] = {}
        self._claims: Dict[str, SourceClaim] = {}

    def add_source(self, source: SourceRecord) -> None:
        if source.source_id in self._sources:
            raise ValueError("duplicate source_id: {}".format(source.source_id))
        self._sources[source.source_id] = source

    def get_source(self, source_id: str) -> Optional[SourceRecord]:
        return self._sources.get(source_id)

    def all_sources(self) -> Tuple[SourceRecord, ...]:
        return tuple(self._sources.values())

    def add_claim(self, claim: SourceClaim) -> None:
        if claim.claim_id in self._claims:
            raise ValueError("duplicate claim_id: {}".format(claim.claim_id))
        self._claims[claim.claim_id] = claim

    def get_claim(self, claim_id: str) -> Optional[SourceClaim]:
        return self._claims.get(claim_id)

    def all_claims(self) -> Tuple[SourceClaim, ...]:
        return tuple(self._claims.values())

    def __len__(self) -> int:
        return len(self._sources)
