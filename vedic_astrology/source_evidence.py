"""
Verified Source Evidence: Bhagavad Gita 18.66 (SPEC 8 Phase 1J-A)
==================================================================
One genuine, inspected, cross-referenced source claim. This is EVIDENCE only —
not a rule, not a recommendation.

Claim: Bhagavad Gita 18.66, the "charama shloka" (śaraṇāgati — complete
surrender to the divine).

Verified against: Telang's 1882 translation (Sacred Books of the East Vol. 8,
public domain), the Gita Supersite (IIT Kanpur), and independent Sanskrit
editions (Devanagari + IAST). All agree on the identical Sanskrit text and the
locator chapter 18, verse 66.

RuleRegistry remains empty; no SourceRule is created here.
"""

from .rule_registry import EvidenceStatus, SourceLocator, Tradition
from .source_registry import (
    ClaimType,
    SourceClaim,
    SourceRecord,
    SourceRegistry,
    SourceType,
    SourceVerification,
    VerificationMethod,
    VerificationStatus,
)

BHAGAVAD_GITA = SourceRecord(
    source_id="BG",
    title="Śrīmad Bhagavadgītā (Bhagavad Gita)",
    author="Vyāsa (traditional attribution)",
    tradition=Tradition.YOGA,
    source_type=SourceType.PRIMARY_TEXT,
    language="Sanskrit",
    url_or_reference="https://sacred-texts.com/hin/sbe08/ ; https://www.gitasupersite.iitk.ac.in",
    notes=(
        "Public domain: original Sanskrit and Telang's 1882 translation (Sacred "
        "Books of the East Vol. 8, Oxford Clarendon Press)."
    ),
)

BG_18_66_CLAIM = SourceClaim(
    claim_id="BG_18_66",
    source_id="BG",
    locator=SourceLocator(book="Bhagavad Gita", chapter="18", verse="66"),
    claim_text_or_summary=(
        "sarva-dharmān parityajya mām ekaṁ śaraṇaṁ vraja; "
        "ahaṁ tvā sarva-pāpebhyo mokṣayiṣyāmi mā śucaḥ"
    ),
    language="Sanskrit",
    translation=(
        "Forsaking all duties, come to me as your sole refuge. I will release "
        "you from all sins. Be not grieved. (Telang, SBE Vol. 8, 1882)"
    ),
    claim_type=ClaimType.DOCTRINE,
    tradition=Tradition.YOGA,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes="The 'charama shloka' (final teaching verse): śaraṇāgati — complete surrender to the divine.",
)

BG_18_66_VERIFICATION = SourceVerification(
    verification_id="V_BG_18_66",
    claim_id="BG_18_66",
    status=VerificationStatus.CLAIM_VERIFIED,
    verified_by="manual review + cross-reference",
    verification_method=VerificationMethod.CROSS_REFERENCE,
    verification_date="2026-09-21",
    verification_notes=(
        "Sanskrit text and locator 18.66 directly inspected and cross-verified "
        "across Telang SBE Vol. 8 (1882, public domain), Gita Supersite (IIT "
        "Kanpur), and independent Devanagari + IAST editions."
    ),
)


# ---------------------------------------------------------------------------
# Astrology-relevant evidence: BPHS Ch. 84 (Graha Shanti)
# ---------------------------------------------------------------------------

BPHS = SourceRecord(
    source_id="BPHS",
    title="Brihat Parashara Hora Shastra",
    author="Sage Parashara (traditional attribution)",
    tradition=Tradition.CLASSICAL_JYOTISH,
    source_type=SourceType.PRIMARY_TEXT,
    language="Sanskrit",
    url_or_reference="https://archive.org/details/ParasharaHoraSastra (Santhanam translation)",
    notes=(
        "Public domain: original Sanskrit (~ancient). Ch. 84 'Graha Shanti' "
        "(Remedial Measures from the Malevolence of Grahas) inspected via the "
        "publicly available Santhanam translation."
    ),
)

BPHS_84_GRHA_SHANTI_CLAIM = SourceClaim(
    claim_id="BPHS_84_26_27",
    source_id="BPHS",
    locator=SourceLocator(book="Brihat Parashara Hora Shastra", chapter="84", verse="26-27"),
    claim_text_or_summary=(
        "The planet who is the cause of adverse effects to a person at any time "
        "should be handled by worship and appeasing."
    ),
    language="Sanskrit",
    translation=(
        "The Planet, who is the cause of adverse effects to a person at any "
        "time, should be handled by worship and appeasing. (R. Santhanam translation)"
    ),
    claim_type=ClaimType.RECOMMENDATION,
    tradition=Tradition.CLASSICAL_JYOTISH,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "Astrological condition (as stated): a graha causing adverse effects. "
        "Recommendation: worship and appease it (mantra 84.17-20; charity 84.25). "
        "The source does NOT itself define 'adverse effects' as debilitation; "
        "equating them is an application decision, not a textual claim."
    ),
)

BPHS_84_GRHA_SHANTI_VERIFICATION = SourceVerification(
    verification_id="V_BPHS_84_26_27",
    claim_id="BPHS_84_26_27",
    status=VerificationStatus.CLAIM_VERIFIED,
    verified_by="manual review + cross-reference",
    verification_method=VerificationMethod.CROSS_REFERENCE,
    verification_date="2026-09-21",
    verification_notes=(
        "BPHS Ch. 84 verse text (vv. 1-2, 17-20, 25, 26-27) inspected in the "
        "Santhanam translation and cross-referenced across independent sources "
        "(all agree on the chapter title and the explicit 'appease the malefic "
        "planet' prescription)."
    ),
)

BPHS_86_AMAVASYA_CLAIM = SourceClaim(
    claim_id="BPHS_86_1_9",
    source_id="BPHS",
    locator=SourceLocator(book="Brihat Parashara Hora Shastra", chapter="86", verse="1-9"),
    claim_text_or_summary=(
        "The person born on Amavasya is stated to be poverty stricken; it is "
        "therefore essential to adopt remedial measures to obtain relief from "
        "the evil effects of such a birth."
    ),
    language="Sanskrit",
    translation=(
        "The person, born on Amavasya, is always poverty stricken. It is "
        "therefore essential to adopt remedial measures to obtain relief from "
        "the evil effects of such births... Take a Kalash (water vessel)... "
        "(R. Santhanam translation)"
    ),
    claim_type=ClaimType.RECOMMENDATION,
    tradition=Tradition.CLASSICAL_JYOTISH,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "Astrological condition (as stated): birth on Amavasya (the new-moon "
        "tithi). Recommendation: adopt remedial measures (the Kalasha rite). "
        "The trigger maps directly to the deterministic birth tithi; no "
        "application mapping is required."
    ),
)

BPHS_86_AMAVASYA_VERIFICATION = SourceVerification(
    verification_id="V_BPHS_86_1_9",
    claim_id="BPHS_86_1_9",
    status=VerificationStatus.CLAIM_VERIFIED,
    verified_by="manual review + cross-reference",
    verification_method=VerificationMethod.CROSS_REFERENCE,
    verification_date="2026-09-21",
    verification_notes=(
        "BPHS Ch. 86 verses 1-9 inspected in the Santhanam translation and "
        "cross-referenced across independent sources; all agree on the explicit "
        "'born on Amavasya -> adopt remedial measures' prescription."
    ),
)

BPHS_87_1_3_CLAIM = SourceClaim(
    claim_id="BPHS_87_1_3",
    source_id="BPHS",
    locator=SourceLocator(book="Brihat Parashara Hora Shastra", chapter="87", verse="1-3"),
    claim_text_or_summary=(
        "The span of Chaturdashi is divided into six parts; birth in the first "
        "part is auspicious, while birth in parts 2-6 causes progressively "
        "adverse effects; it is therefore essential to take immediate remedial "
        "measures to escape these evil effects."
    ),
    language="Sanskrit",
    translation=(
        "The Sage said. Divide the span of Chaturdashi in 6 parts. The birth in "
        "the first part is auspicious. Second part causes destruction, or death "
        "of father. Third part causes death of the mother. Fourth part takes "
        "away the maternal uncle. Fifth part destroys the entire family "
        "(Khula - generation). Sixth part causes loss of wealth, or destruction "
        "(death) of the native. Therefore it is essential to take immediate "
        "remedial measures to escape these evil effects. (R. Santhanam "
        "translation)"
    ),
    claim_type=ClaimType.RECOMMENDATION,
    tradition=Tradition.CLASSICAL_JYOTISH,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "Astrological condition (as stated): birth on Krishna Chaturdashi in "
        "the second through sixth of six equal parts of the Chaturdashi span; "
        "the first part is explicitly auspicious. Recommendation: take "
        "immediate remedial measures. The six-part trigger maps directly to "
        "the deterministic birth tithi plus tithi part; no application mapping "
        "is required."
    ),
)

BPHS_87_1_3_VERIFICATION = SourceVerification(
    verification_id="V_BPHS_87_1_3",
    claim_id="BPHS_87_1_3",
    status=VerificationStatus.CLAIM_VERIFIED,
    verified_by="manual review + cross-reference",
    verification_method=VerificationMethod.CROSS_REFERENCE,
    verification_date="2026-09-22",
    verification_notes=(
        "BPHS Ch. 87 ('Remedies from Birth on Krishna Chaturdashi') verses "
        "1-13 inspected in the Santhanam translation full text on archive.org "
        "(the URL referenced by the repository's BPHS SourceRecord) and "
        "cross-referenced against the independent jyotishvidya.com Ch. 87 "
        "transcription; verses 1-3 agree verbatim on the six-part division of "
        "Chaturdashi, the auspicious first part, and the 'take immediate "
        "remedial measures' prescription for parts 2-6."
    ),
)

BPHS_87_4_13_PROCEDURE_CLAIM = SourceClaim(
    claim_id="BPHS_87_4_13_PROCEDURE",
    source_id="BPHS",
    locator=SourceLocator(book="Brihat Parashara Hora Shastra", chapter="87", verse="4-13"),
    claim_text_or_summary=(
        "Procedure (as stated): obtain an idol of Lord Shiva made of gold "
        "(one Karsha — equal in weight to the former silver Rupee — or a "
        "weight one can afford); the idol is to have a New Moon on the "
        "forehead, a white garland round the neck, three eyes (one on the "
        "forehead), white robes, a bull seat, two arms, and carry Vara and "
        "Abhaya. After invocation with the Varun Mantra, worship is performed; "
        "a Kalash is placed in the North-East direction with the 'Imah Mai "
        "Varun', 'Tan Tva Yami', 'Tvan Nai Agni' mantras, followed by japa "
        "and 'Bhadra Agni' suktas. After sprinkling water over the Shiva idol "
        "(Abhisheka), the nine Grahas are worshipped; Havan follows using "
        "ghee, sesame-seed powder, Urad, Sarson and wood of Pipal, Pakar, "
        "Palas and Khadir trees, with 108 or 28 oblations made separately for "
        "the nine Grahas; Havan with sesame seeds is then performed for the "
        "nine Grahas. Finally the Kalash water is sprinkled on the native and "
        "his parents, and Brahmins are fed according to means."
    ),
    language="Sanskrit",
    translation=(
        "4-5. Have an idol of Lord Shiva, made of one Karsha (equal in weight "
        "to the former silver Rupee) of gold, or of weight one can afford. "
        "The idol should have a New Moon on the forehead, have a white garland "
        "round the neck, have three eyes (one being on the forehead), be "
        "dressed in white robes, be seated on a bull, be two-armed and carry "
        "Vara and Abhaya. 6-13. Then after invocation with Varun Mantra "
        "worship should be performed by chanting … etc. Mantras. Thereafter a "
        "Kalash should be placed in the North-East direction with chanting of "
        "'Imah Mai Varun', 'Tan Tva Yami', 'Tvan Nai Agni' Mantras, followed "
        "by Japa etc. and 'Bhadra Agni' and suktas and the chanting of Mantra. "
        "Then, after sprinkling water over the idol of Lord Shiva (Abhisheka), "
        "the nine Grahas should be worshipped. This should be followed by "
        "Havan, by using Ghi, powder of sesame seeds, Urda, Sarson and wood "
        "pieces of Pipal, Pakar, Palas and Khadir trees. 108, or 28 oblations "
        "should be made separately for the nine Grahas. Thereafter, along with "
        "chanting of … etc. Mantras, Havan should be performed with sesame "
        "seeds for the nine Grahas. Lastly the water of the Kalash should be "
        "sprinkled on the native and his parents and the Brahmins should be "
        "fed, according to means. (R. Santhanam translation)"
    ),
    claim_type=ClaimType.PROCEDURE,
    tradition=Tradition.CLASSICAL_JYOTISH,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "Pure procedure claim covering BPHS Ch. 87 verses 4-13 only; it "
        "prescribes ritual steps and names no astrological trigger of its own "
        "(the six-part Chaturdashi trigger is the separate BPHS_87_1_3 "
        "claim). Material explicitly stated: gold idol (one Karsha or an "
        "affordable weight), white garland, white robes, Pipal/Pakar/Palas/"
        "Khadir wood, ghee, sesame seeds, Urad, Sarson. AMBIGUOUS in the "
        "source: several mantra names are elided in the printed translation "
        "as '… etc.'; no timing/day/frequency, priest requirement, temple, or "
        "repetition schedule is stated. Intentionally NOT inferred, per the "
        "source semantics discipline: sequence of steps beyond the printed "
        "order, gemstone, fasting, weekday, colour as a rule, metal beyond "
        "the stated gold, mantra/japa counts, modern substitutions, safety "
        "assumptions, spiritual efficacy claims. The claim is evidence only; "
        "no rule, remedy, or calculation is derived from it in this phase."
    ),
)

BPHS_87_4_13_PROCEDURE_VERIFICATION = SourceVerification(
    verification_id="V_BPHS_87_4_13_PROCEDURE",
    claim_id="BPHS_87_4_13_PROCEDURE",
    status=VerificationStatus.CLAIM_VERIFIED,
    verified_by="manual review + cross-reference",
    verification_method=VerificationMethod.CROSS_REFERENCE,
    verification_date="2026-09-22",
    verification_notes=(
        "BPHS Ch. 87 ('Remedies from Birth on Krishna Chaturdashi') verses "
        "4-13 re-inspected directly in the Santhanam translation full text "
        "(the archive.org edition referenced by the repository's BPHS "
        "SourceRecord) and cross-referenced against the independent "
        "jyotishvidya.com Ch. 87 transcription; verses 4-13 agree verbatim on "
        "the gold Shiva idol, Kalash in the North-East, Abhisheka, nine-Graha "
        "worship, Havan materials and the 108-or-28 oblations, the final "
        "sprinkling and Brahmin feeding. The claim reflects only what the "
        "verses explicitly state; mantra names elided as '… etc.' are flagged "
        "as ambiguous rather than filled in; no unsupported procedural detail "
        "was added and no detail from verses 1-3 (the six-part trigger) leaked "
        "into this claim."
    ),
)


def register_evidence(registry: SourceRegistry) -> SourceRegistry:
    """Register the verified source records + claims into a SourceRegistry."""
    registry.add_source(BHAGAVAD_GITA)
    registry.add_claim(BG_18_66_CLAIM)
    registry.add_source(BPHS)
    registry.add_claim(BPHS_84_GRHA_SHANTI_CLAIM)
    registry.add_claim(BPHS_86_AMAVASYA_CLAIM)
    registry.add_claim(BPHS_87_1_3_CLAIM)
    registry.add_claim(BPHS_87_4_13_PROCEDURE_CLAIM)
    return registry
