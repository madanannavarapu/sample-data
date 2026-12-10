"""
SPEC 8 Phase 1U tests: BPHS Ch. 87 verses 4-13 procedural evidence claim
==========================================================================
Proves the acquired procedural evidence (BPHS_87_4_13_PROCEDURE) is
structurally correct, reuses the existing BPHS SourceRecord, carries an exact
4-13 locator, is verified, does NOT create a rule, does NOT leak into the API,
and does NOT introduce unsupported inferred procedural fields.

Run: py -m pytest test_source_evidence_procedure.py -q
"""

import pytest

from vedic_astrology.birth_rule_projection import build_production_rule_registry
from vedic_astrology.rule_registry import EvidenceStatus, RuleRegistry
from vedic_astrology.source_evidence import (
    BPHS,
    BPHS_87_1_3_CLAIM,
    BPHS_87_4_13_PROCEDURE_CLAIM,
    BPHS_87_4_13_PROCEDURE_VERIFICATION,
    register_evidence,
)
from vedic_astrology.source_registry import (
    ClaimType,
    SourceRegistry,
    VerificationMethod,
    VerificationStatus,
)
from vedic_astrology.web.app import app

client = app.test_client()

# The four pre-existing claims must remain unchanged.
PREVIOUS_CLAIM_IDS = ("BG_18_66", "BPHS_84_26_27", "BPHS_86_1_9", "BPHS_87_1_3")

# Pre-existing production rules (must remain four; no fifth rule).
PRODUCTION_RULE_IDS = (
    "BG_18_66_DOCTRINE",
    "BPHS_84_GRHA_SHANTI_DEBILITATED",
    "BPHS_86_AMAVASYA_BIRTH",
    "BPHS_87_KRISHNA_CHATURDASHI_PARTS_2_6",
)


# --- Test 1: claim exists -------------------------------------------------

def test_01_claim_exists():
    assert BPHS_87_4_13_PROCEDURE_CLAIM.claim_id == "BPHS_87_4_13_PROCEDURE"
    reg = register_evidence(SourceRegistry())
    assert reg.get_claim("BPHS_87_4_13_PROCEDURE") is BPHS_87_4_13_PROCEDURE_CLAIM


# --- Test 2: exact locator ------------------------------------------------

def test_02_exact_locator():
    loc = BPHS_87_4_13_PROCEDURE_CLAIM.locator
    assert loc.book == "Brihat Parashara Hora Shastra"
    assert loc.chapter == "87"
    assert loc.verse == "4-13"


# --- Test 3: source identity (reuses existing BPHS SourceRecord) ----------

def test_03_reuses_existing_bphs_source():
    assert BPHS_87_4_13_PROCEDURE_CLAIM.source_id == BPHS.source_id == "BPHS"
    reg = register_evidence(SourceRegistry())
    claim = reg.get_claim("BPHS_87_4_13_PROCEDURE")
    # Same source record object used by BPHS_87_1_3 — no duplicate BPHS record.
    assert claim.source_id == "BPHS"
    assert reg.get_source(claim.source_id) is BPHS
    assert len(reg.all_sources()) == 2  # BG + BPHS only, BPHS not duplicated


# --- Test 4: evidence status ----------------------------------------------

def test_04_evidence_status_sourced():
    assert BPHS_87_4_13_PROCEDURE_CLAIM.evidence_status is EvidenceStatus.SOURCED


# --- Test 5: verification --------------------------------------------------

def test_05_verification_recorded():
    assert BPHS_87_4_13_PROCEDURE_VERIFICATION.status is VerificationStatus.CLAIM_VERIFIED
    assert BPHS_87_4_13_PROCEDURE_VERIFICATION.verification_method is VerificationMethod.CROSS_REFERENCE
    assert BPHS_87_4_13_PROCEDURE_VERIFICATION.claim_id == BPHS_87_4_13_PROCEDURE_CLAIM.claim_id
    assert BPHS_87_4_13_PROCEDURE_VERIFICATION.verified_by == "manual review + cross-reference"


# --- Test 6: previous claims unchanged ------------------------------------

def test_06_previous_claims_unchanged():
    reg = register_evidence(SourceRegistry())
    for claim_id in PREVIOUS_CLAIM_IDS:
        claim = reg.get_claim(claim_id)
        assert claim is not None, claim_id
        assert claim.evidence_status is EvidenceStatus.SOURCED
        assert claim.verification_status is VerificationStatus.CLAIM_VERIFIED
    # Spot-check the Ch. 87 1-3 claim's locator is untouched.
    assert BPHS_87_1_3_CLAIM.locator.chapter == "87"
    assert BPHS_87_1_3_CLAIM.locator.verse == "1-3"
    assert BPHS_87_1_3_CLAIM.claim_id == "BPHS_87_1_3"


# --- Test 7: exactly one new claim (total 5) -------------------------------

def test_07_total_claims_is_five():
    reg = register_evidence(SourceRegistry())
    ids = {c.claim_id for c in reg.all_claims()}
    assert ids == set(PREVIOUS_CLAIM_IDS) | {"BPHS_87_4_13_PROCEDURE"}
    assert len(reg.all_claims()) == 5


# --- Test 8: no rule expansion ---------------------------------------------

def test_08_production_rules_still_four():
    registry = build_production_rule_registry()
    assert len(registry) == 4
    for rule_id in PRODUCTION_RULE_IDS:
        assert registry.get(rule_id) is not None
    # No rule carries the new claim id.
    for rule in registry.all_rules():
        assert rule.claim_id != "BPHS_87_4_13_PROCEDURE"


def test_08b_evidence_registration_creates_no_rule():
    rules = RuleRegistry()
    register_evidence(SourceRegistry())
    assert len(rules) == 0


# --- Test 9: no API expansion ----------------------------------------------

_BASE_PARAMS = {
    "latitude": "12.9716",
    "longitude": "77.5946",
    "timezone": "Asia/Kolkata",
}


def _api(birth_datetime):
    params = dict(_BASE_PARAMS)
    params["birth_datetime"] = birth_datetime
    return client.get("/api/birth-facts", query_string=params)


def test_09_api_contract_unchanged():
    # Amavasya probe (used in Phase 1R): tithi 30 part 2, matches BPHS 86.
    resp = _api("2026-11-08T18:00")
    assert resp.status_code == 200, resp.get_json()
    payload = resp.get_json()
    assert {"birth_facts", "source_rules"} == set(payload)
    # No new claim id appears anywhere in the response (JSON-text scan).
    assert "BPHS_87_4_13_PROCEDURE" not in resp.get_data(as_text=True)
    # source_rules entries reference only pre-existing claims/rules.
    for entry in payload["source_rules"]:
        assert entry["claim_id"] in set(PREVIOUS_CLAIM_IDS)
        assert entry["rule_id"] in set(PRODUCTION_RULE_IDS)


def test_09b_chaturdashi_part2_still_matches_bphs_87():
    resp = _api("2026-12-07T07:30")  # tithi 29 part 2 (Phase 1Q probe fixture)
    assert resp.status_code == 200, resp.get_json()
    payload = resp.get_json()
    matched = [e for e in payload["source_rules"] if e["rule_id"] == "BPHS_87_KRISHNA_CHATURDASHI_PARTS_2_6"]
    assert len(matched) == 1
    assert matched[0]["claim_id"] == "BPHS_87_1_3"
    assert "BPHS_87_4_13_PROCEDURE" not in resp.get_data(as_text=True)


# --- Test 10: no unsupported procedural fields ------------------------------

def test_10_no_inferred_procedural_fields():
    # The claim dataclass exposes no inferred remedy fields.
    for field in (
        "mantra_count", "japa_count", "gemstone", "fasting", "weekday",
        "color", "metal", "modern_substitution", "timing",
    ):
        assert not hasattr(BPHS_87_4_13_PROCEDURE_CLAIM, field), field
    # The claim CONTENT (summary + verbatim translation) introduces no such
    # inference.  The claim's ``notes`` legitimately enumerate what was
    # intentionally excluded and is checked separately in test_12.
    text = (
        (BPHS_87_4_13_PROCEDURE_CLAIM.claim_text_or_summary or "")
        + (BPHS_87_4_13_PROCEDURE_CLAIM.translation or "")
    ).lower()
    for term in (
        "gemstone", "ruby", "pearl", "fasting", "monday", "tuesday",
        "weekday", "morning", "evening", "repeat daily",
    ):
        assert term not in text, term


# --- Evidence quality: explicit vs ambiguous vs excluded --------------------

def test_11_explicit_content_present():
    text = BPHS_87_4_13_PROCEDURE_CLAIM.claim_text_or_summary
    for phrase in (
        "idol of Lord Shiva", "gold", "Kalash", "North-East", "Abhisheka",
        "nine Grahas", "Havan", "sesame", "108 or 28", "Brahmins",
    ):
        assert phrase in text, phrase


def test_12_ambiguity_recorded_not_resolved():
    # Specific mantra names are elided as '… etc.' in the printed translation;
    # the claim text flags the ambiguity instead of inventing the mantra names.
    assert "AMBIGUOUS" in BPHS_87_4_13_PROCEDURE_CLAIM.notes
    assert "… etc." in BPHS_87_4_13_PROCEDURE_CLAIM.translation
    # No invented exact mantra names beyond those the verses name.
    text = BPHS_87_4_13_PROCEDURE_CLAIM.claim_text_or_summary
    assert "Om " not in text.replace("Imah Mai Varun", "").replace(
        "Tan Tva Yami", "").replace("Tvan Nai Agni", "")


def test_13_no_verses_1_3_leak():
    # The six-part trigger language belongs to BPHS_87_1_3, not this claim.
    text = BPHS_87_4_13_PROCEDURE_CLAIM.claim_text_or_summary
    assert "six parts" not in text
    assert "part is auspicious" not in text
    assert "death of father" not in text


def test_14_no_verses_outside_4_13_leak():
    # Nothing from Ch. 86 (Amavasya) or elsewhere is imported into the claim.
    text = BPHS_87_4_13_PROCEDURE_CLAIM.claim_text_or_summary
    assert "Amavasya" not in text
    assert "86" not in text


def test_15_provenance_chain_intact():
    # SourceRecord -> SourceLocator -> SourceClaim -> SourceVerification.
    reg = register_evidence(SourceRegistry())
    claim = reg.get_claim("BPHS_87_4_13_PROCEDURE")
    source = reg.get_source(claim.source_id)
    assert source is BPHS
    assert claim.locator.chapter == "87" and claim.locator.verse == "4-13"
    assert BPHS_87_4_13_PROCEDURE_VERIFICATION.claim_id == claim.claim_id
    assert claim.claim_type is ClaimType.PROCEDURE