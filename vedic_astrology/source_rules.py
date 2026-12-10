"""
First Verified SourceRule: Bhagavad Gita 18.66 Doctrine (SPEC 8 Phase 1J)
=========================================================================
Converts the verified SourceClaim BG_18_66 into exactly one SourceRule,
proving the evidence-to-rule pipeline. This is a DOCTRINAL INFORMATIONAL rule
only — it is NOT an astrology rule, NOT a remedy, NOT a personalized
recommendation.

Condition: the input fact references the verified claim id "BG_18_66" (an
explicit evidence/doctrine reference — no planet/nakshatra/tithi/astro field).
Output: the doctrinal statement of śaraṇāgati, with full provenance back to
the SourceRecord, SourceClaim, SourceLocator, and SourceVerification.
"""

from .rule_registry import (
    Condition,
    ConditionOperator,
    EvidenceStatus,
    RuleOutput,
    RuleRegistry,
    RuleType,
    SourceRule,
    Tradition,
)
from .source_evidence import (
    BG_18_66_CLAIM,
    BHAGAVAD_GITA,
    BPHS,
    BPHS_84_GRHA_SHANTI_CLAIM,
    BPHS_86_AMAVASYA_CLAIM,
    BPHS_87_1_3_CLAIM,
)
from .constants import Tithi

BG_18_66_DOCTRINE_RULE = SourceRule(
    rule_id="BG_18_66_DOCTRINE",
    rule_type=RuleType.DOCTRINE,
    tradition=Tradition.YOGA,
    conditions=(Condition("claim_id", ConditionOperator.EQUALS, "BG_18_66"),),
    output=RuleOutput(
        value={
            "doctrine": "śaraṇāgati — complete surrender and taking refuge in Krishna",
            "sanskrit": (
                "sarva-dharmān parityajya mām ekaṁ śaraṇaṁ vraja; "
                "ahaṁ tvā sarva-pāpebhyo mokṣayiṣyāmi mā śucaḥ"
            ),
            "translation": (
                "Forsaking all duties, come to me as your sole refuge. I will "
                "release you from all sins. Be not grieved. (Telang, SBE Vol. 8, 1882)"
            ),
        },
        label="Bhagavad Gita 18.66 — śaraṇāgati (complete surrender)",
    ),
    evidence_status=EvidenceStatus.SOURCED,
    source=BHAGAVAD_GITA.title,
    source_id=BHAGAVAD_GITA.source_id,
    claim_id=BG_18_66_CLAIM.claim_id,
    source_locator=BG_18_66_CLAIM.locator,
    notes=(
        "Doctrinal informational rule only; NOT an astrology/remedy "
        "recommendation. Derived from verified claim BG_18_66 "
        "(verification V_BG_18_66)."
    ),
    enabled=True,
)


def register_rule(registry: RuleRegistry) -> RuleRegistry:
    """Register the single verified doctrinal rule into a RuleRegistry."""
    registry.add_rule(BG_18_66_DOCTRINE_RULE)
    return registry


BPHS_84_GRHA_SHANTI_RULE = SourceRule(
    rule_id="BPHS_84_GRHA_SHANTI_DEBILITATED",
    rule_type=RuleType.RECOMMENDATION,
    tradition=Tradition.CLASSICAL_JYOTISH,
    conditions=(Condition("dignity", ConditionOperator.EQUALS, "debilitated"),),
    output=RuleOutput(
        value={
            "action": "graha_shanti",
            "description": (
                "Worship and appease the debilitated planet (Graha Shanti): "
                "recite its mantra and offer its charity item, per BPHS Ch. 84."
            ),
        },
        label="Graha Shanti — appease the debilitated planet (BPHS Ch. 84)",
    ),
    evidence_status=EvidenceStatus.SOURCED,
    source=BPHS.title,
    source_id=BPHS.source_id,
    claim_id=BPHS_84_GRHA_SHANTI_CLAIM.claim_id,
    source_locator=BPHS_84_GRHA_SHANTI_CLAIM.locator,
    convention=(
        "application mapping: dignity=='debilitated' used as a deterministic "
        "proxy for the source's 'adverse effects'"
    ),
    notes=(
        "SOURCE CLAIM: the cited BPHS 84.26-27 passage addresses 'a planet "
        "causing adverse effects' and prescribes worship/appeasement. "
        "APPLICATION MAPPING: this rule applies that instruction to the "
        "separately calculated 'debilitated' condition as a deterministic "
        "proxy. The passage does NOT itself state that every debilitated "
        "planet is the intended condition."
    ),
    enabled=True,
)


def register_astrology_rule(registry: RuleRegistry) -> RuleRegistry:
    """Register the single verified astrology recommendation rule."""
    registry.add_rule(BPHS_84_GRHA_SHANTI_RULE)
    return registry


BPHS_86_AMAVASYA_BIRTH_RULE = SourceRule(
    rule_id="BPHS_86_AMAVASYA_BIRTH",
    rule_type=RuleType.RECOMMENDATION,
    tradition=Tradition.CLASSICAL_JYOTISH,
    conditions=(Condition("birth_tithi", ConditionOperator.EQUALS, Tithi.AMAVASYA),),
    output=RuleOutput(
        value={
            "action": "amavasya_birth_remedy",
            "description": (
                "Adopt remedial measures for Amavasya birth (the Kalasha rite "
                "prescribed by BPHS Ch. 86)."
            ),
        },
        label="Remedial measures for Amavasya birth (BPHS Ch. 86)",
    ),
    evidence_status=EvidenceStatus.SOURCED,
    source=BPHS.title,
    source_id=BPHS.source_id,
    claim_id=BPHS_86_AMAVASYA_CLAIM.claim_id,
    source_locator=BPHS_86_AMAVASYA_CLAIM.locator,
    notes=(
        "SOURCE-EXPLICIT: the cited BPHS 86.1-9 passage states 'born on "
        "Amavasya' and prescribes remedial measures. The trigger maps directly "
        "to the deterministic birth tithi (Amavasya = tithi 30); no application "
        "mapping is required."
    ),
    enabled=True,
)


def register_amavasya_rule(registry: RuleRegistry) -> RuleRegistry:
    """Register the source-explicit Amavasya-birth recommendation rule."""
    registry.add_rule(BPHS_86_AMAVASYA_BIRTH_RULE)
    return registry


BPHS_87_KRISHNA_CHATURDASHI_PARTS_2_6 = SourceRule(
    rule_id="BPHS_87_KRISHNA_CHATURDASHI_PARTS_2_6",
    rule_type=RuleType.RECOMMENDATION,
    tradition=Tradition.CLASSICAL_JYOTISH,
    conditions=(
        Condition("birth_tithi", ConditionOperator.EQUALS, Tithi.KRISHNA_CHATURDASHI),
        Condition("tithi_part", ConditionOperator.IN, (2, 3, 4, 5, 6)),
    ),
    output=RuleOutput(
        value={
            "action": "immediate_remedial_measures",
            "description": (
                "Take immediate remedial measures to escape the adverse "
                "effects of birth in parts 2-6 of Krishna Chaturdashi, "
                "per BPHS Ch. 87."
            ),
        },
        label="Immediate remedial measures — Krishna Chaturdashi birth, parts 2-6 (BPHS Ch. 87)",
    ),
    evidence_status=EvidenceStatus.SOURCED,
    source=BPHS.title,
    source_id=BPHS.source_id,
    claim_id=BPHS_87_1_3_CLAIM.claim_id,
    source_locator=BPHS_87_1_3_CLAIM.locator,
    notes=(
        "SOURCE-EXPLICIT: the cited BPHS 87.1-3 passage divides the span of "
        "Chaturdashi into six parts, states the first part is auspicious, and "
        "prescribes immediate remedial measures for parts 2-6. Both triggers "
        "map directly to deterministic facts (birth tithi + tithi part); no "
        "application mapping is required. Part 1 deliberately excluded: "
        "'The birth in the first part is auspicious.' Verses 4-13 (Shiva "
        "idol / Kalash / Havan procedure) are NOT part of claim "
        "BPHS_87_1_3 and are not implemented here."
    ),
    enabled=True,
)


def register_chaturdashi_rule(registry: RuleRegistry) -> RuleRegistry:
    """Register the source-explicit Krishna Chaturdashi parts 2-6 rule."""
    registry.add_rule(BPHS_87_KRISHNA_CHATURDASHI_PARTS_2_6)
    return registry
