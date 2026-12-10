"""
Scriptural Grounding Layer — Phase 1 (audit-backed record model + policies)
============================================================================
Implements the settled design in ``vedic_astrology/scripture_audit.md``
(chant sessions 2026-10, items #1–#7). This module adds the Scripture-Audit
evidence layer on top of the frozen Phase 1I source infrastructure:

    TEXT -> RECENSION -> ANCHOR -> CLAIM -> EVIDENCE -> CONFLICT
    dual-rank priority policy        (audit item #5)
    surface-conflict + override      (audit item #6)
    conflict-handling policy         (user correction 2026-10-23):
        DEFAULT preserve-both (variants are scholarly data, not failures);
        auto recension-scoped / layer-scoped; human review ONLY when the
        decision changes a user-facing action, authority scope, or safety —
        never silently merge, choose, or promote commentary to base text.
    anchored-cell inventory          (audit item #7)

Scope discipline (mirrors ``source_registry.py``):
- SOURCE -> CLAIM layer only. No SourceRule, no remedy, no recommendation is
  created here and nothing converts into one automatically.
- ``evidence_status`` / ``verification_status`` / stratum / confidence are
  explicitly assigned per claim, never inferred.
- Only audited, anchored cells may surface as supported; every other cell is
  research-backlog (never shown to users as supported — audit item #7).

Shortcodes (audit conventions): SBH = Śrīmad-Bhāgavatam, SB = Śatapatha-
Brāhmaṇa, BAU = Bṛhadāraṇyaka Upaniṣad, CHU = Chāndogya-Upaniṣad,
BG = Bhagavad Gītā.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Optional, Sequence, Set, Tuple

from .rule_registry import EvidenceStatus, SourceLocator
from .source_registry import (
    ClaimType,
    SourceClaim,
    SourceRegistry,
    SourceVerification,
    SourceType,
    VerificationMethod,
    VerificationStatus,
)
from .source_registry import SourceRecord


# ---------------------------------------------------------------------------
# Strata & confidence (audit conventions, locked)
# ---------------------------------------------------------------------------

class Stratum(str, Enum):
    """Internal evidence strata (7). Ids are semantic: the ordinal is metadata,
    never part of the id — two strata must not share a number (audit item #16).

    RECEPTION is not a stratum in the promotive sense: it never outranks one.
    """

    SRUTI = "sruti"                        # Śruti / Brāhmaṇa — rank 1
    SMRTI = "smrti_shastra"                # Smṛti-Śāstra incl. Bhagavad Gītā — 2
    ITIHASA_PURANA = "itihasa_purana"      # Itihāsa / Purāṇa, canonical S2 — 3
    VEDANGA = "vedanga"                    # canonical S3: Jyotiṣa-śāstra class (BPHS)
    UPAVEDA = "upaveda"                    # Upaveda — 5 (no claim yet)
    AGAMA_TANTRA = "agama_tantra"          # Āgama-Tantra-Nigama — 6 (no claim yet)
    RECEPTION = "reception"                # Reception / commentary — 7


# Dual-rank hard order. ITIHASA_PURANA stays at 3 on purpose: promoting it to
# SMRTI's rank would let a sanskrit-verified Purāṇa claim outrank BG 7.22 and
# flip the grant-allocation re-anchor (audit item #5, item #16).
_STRATUM_RANK: Dict[Stratum, int] = {
    Stratum.SRUTI: 1,
    Stratum.SMRTI: 2,
    Stratum.ITIHASA_PURANA: 3,
    Stratum.VEDANGA: 4,
    Stratum.UPAVEDA: 5,
    Stratum.AGAMA_TANTRA: 6,
    Stratum.RECEPTION: 7,
}


class ScripturalConfidence(str, Enum):
    """Audit confidence enum, ascending. Assigned per claim, never inferred."""

    MODERN_COMPILATION = "modern-compilation"
    COMMENTARY_LEVEL = "commentary-level"
    TRANSLATION_VERIFIED_SINGLE = "translation-verified-single"
    TRANSLATION_VERIFIED_INDEPENDENT = "translation-verified-independent"
    # One Sanskrit witness read directly, no second witness and no independent
    # translation consulted. The rung that previously did not exist, which made
    # every single-witness Sanskrit audit unrepresentable (audit item #18).
    SANSKRIT_SINGLE = "sanskrit-single"
    SANSKRIT_VERIFIED = "sanskrit-verified"


_CONF_ORDER: Dict[ScripturalConfidence, int] = {
    ScripturalConfidence.MODERN_COMPILATION: 0,
    ScripturalConfidence.COMMENTARY_LEVEL: 1,
    ScripturalConfidence.TRANSLATION_VERIFIED_SINGLE: 2,
    ScripturalConfidence.TRANSLATION_VERIFIED_INDEPENDENT: 3,
    ScripturalConfidence.SANSKRIT_SINGLE: 4,
    ScripturalConfidence.SANSKRIT_VERIFIED: 5,
}


# ---------------------------------------------------------------------------
# Source records (TEXT records; recensions live in claim locators/notes)
# ---------------------------------------------------------------------------

BAU = SourceRecord(
    source_id="BAU",
    title="Bṛhadāraṇyaka Upaniṣad",
    source_type=SourceType.PRIMARY_TEXT,
    language="Sanskrit",
    url_or_reference="GRETIL Madhyandina + TITUS dual-stream dump",
    notes=(
        "Śruti. One TEXT, two recension-scoped anchoring tracks (M=Madhyandina, "
        "K=Kāṇva) with M = K-1 WITHIN each brāhmaṇa block only — offset "
        "direction varies per block; never project across blocks."
    ),
)

SB = SourceRecord(
    source_id="SB",
    title="Śatapatha-Brāhmaṇa",
    source_type=SourceType.PRIMARY_TEXT,
    language="Sanskrit",
    url_or_reference="GRETIL Madhyandina kāṇḍa 14 C-text + TITUS paired dump (pMK/pM/k)",
    notes="Śruti (Brāhmaṇa). Dual-edition (GRETIL + TITUS) anchoring used.",
)

SBH = SourceRecord(
    source_id="SBH",
    title="Śrīmad-Bhāgavatam",
    source_type=SourceType.PRIMARY_TEXT,
    language="Sanskrit",
    url_or_reference=(
        "vedabase.io / gitabase.com / vedabase.cc / vedapath.app (Devanagari "
        "byte-identical); Tagare AITM Vol. 7, Motilal 1976 for translation"
    ),
    notes="No recension split known (contrast BAU); no recension-variant records required.",
)

RV = SourceRecord(
    source_id="RV",
    title="Ṛgveda-Saṃhitā",
    source_type=SourceType.PRIMARY_TEXT,
    language="Sanskrit",
    url_or_reference=(
        "GRETIL (Van Nooten-Holland ed., converted by Detlef Eichler, "
        "unaccented saṃhitāpāṭha); śākhā parallel: Vājasaneyī-Saṃhitā "
        "3.60 (Mādhyandina) via vedapath.app"
    ),
    notes=(
        "Śruti (highest stratum). The manuscript base is the Sākala "
        "saṃhitāpāṭha; the mantra shares cross-śākhā parallels (ṚV 7.59.12 "
        "= VS 3.60 = TS 1.8.6.i per tradition) — claim-level notes carry "
        "the śākhā detail."
    ),
)

CHU = SourceRecord(
    source_id="CHU",
    title="Chāndogya-Upaniṣad",
    source_type=SourceType.PRIMARY_TEXT,
    language="Sanskrit",
    url_or_reference=(
        "GRETIL mūla IAST (1_sanskr/1_veda/4_upa/chup___u.htm) + "
        "wisdomlib Devanagari per-verse pages (Motilal Banarsidass, "
        "Swami Lokeswarananda ed.)"
    ),
    notes=(
        "Śruti. GRETIL ↔ commentary-based khaṇḍa numbering runs +1 from "
        "GRETIL 5.6.2 in the five-fires stretch — locators cite GRETIL "
        "numbering, claim notes carry the resolution rule."
    ),
)

MBH = SourceRecord(
    source_id="MBH",
    title="Mahābhārata (Anuśāsana Parva)",
    source_type=SourceType.PRIMARY_TEXT,
    language="Sanskrit",
    url_or_reference=(
        "GRETIL mūla IAST (2_epic/mbh/mbh_13_u.htm) + VedKosh full "
        "Devanagari+IAST pāṭha; Ganguli translation (public domain, "
        "sacred-texts CXLIX / wisdomlib)"
    ),
    notes=(
        "Itihāsa (S3). Viṣṇusahasranāma = GRETIL chapter 13,135 (= "
        "printed vulgate 'Anuśāsana 149', see claim notes). Critical "
        "apparatus (@018 variant loci) interleaves variant lines inside "
        "the mūla span — locators cite mūla marker numbers (13,135.NNNx)."
    ),
)

GRAHABIJA = SourceRecord(
    source_id="GRAHABIJA",
    title="Navagraha bīja-mantra compilation tradition",
    source_type=SourceType.MODERN_REFERENCE,
    language="Sanskrit (Devanagari/IAST via modern compilations), English",
    url_or_reference=(
        "AstroJanamPatrika 'Navagraha Beej Mantra' (Purohit Darpan line) + "
        "AstroBhava 'Navagraha Beej Mantras' (six-script parallel texts); "
        "both carry the same nine-form set"
    ),
    notes=(
        "Reception (S6) — anonymous tantric seed-syllable formulas "
        "transmitted through jyotiṣa remedy manuals/paddhatis. No critical "
        "edition and no primary-text locus found: GRETIL holds no "
        "navagraha-bīja text; Śāradātilaka (Avalon) scan is image-only; "
        "Mantra Mahodadhi Devanagari OCR is unusable. BPHS graha-śānti "
        "carries VEDIC verses + recitation counts, NOT these bīja forms — "
        "never cite BPHS at verse level for them."
    ),
)

YOGASUTRA = SourceRecord(
    source_id="YOGASUTRA",
    title="Pātañjalayogaśāstra (Yoga-sūtra with bhāṣya)",
    source_type=SourceType.PRIMARY_TEXT,
    language="Sanskrit",
    url_or_reference=(
        "sūtra text as presented by mantra.tips and yoga-vidya.de; critical "
        "edition and translation quoted via Ph. A. Maas, 'Sthirasukham Āsanam' "
        "(V&R unipress, 2018)"
    ),
    notes=(
        "Darśana/technical śāstra; filed under `smrti_shastra` (canonical S2) in "
        "this project's taxonomy, not under S6. Single-witness treatment: the "
        "sūtras are short and textually stable, but no critical edition was "
        "diffed, so claims top out at `translation-verified-single`."
    ),
)

JATAKA_PARIJATA = SourceRecord(
    source_id="JATAKA_PARIJATA",
    title="Jātaka Pārijāta (Vaidyanātha Dīkṣita) — Ch. 2, Grahasvarūpa",
    source_type=SourceType.PRIMARY_TEXT,
    language="Sanskrit",
    url_or_reference=(
        "V. Subramanya Sastri translation (1932) via archive.org; "
        "Sanskrit mūla in Devanāgarī, OCR'd"
    ),
    notes=(
        "Jyotiṣa-śāstra → `vedanga` (canonical S3). Single-witness treatment: "
        "the English translation is by V. Subramanya Sastri (1932) and is "
        "readable, but the Sanskrit mūla is garbled by OCR. Claims top out at "
        "`translation-verified-single`. Ch. 2 Sloka 15 assigns the four Vedas "
        "to Jupiter, Venus, Mars, Mercury (in order)."
    ),
)

SIVASVARODAYA = SourceRecord(
    source_id="SIVASVARODAYA",
    title="Śiva Svarodaya (nāḍī-graha mapping)",
    source_type=SourceType.PRIMARY_TEXT,
    language="Sanskrit",
    url_or_reference=(
        "shaktanand.blogspot.com English translation (2012) of the Sanskrit text; "
        "archive.org OCR (Ram Kumar Rai) for the printed edition"
    ),
    notes=(
        "Tantra/Āgama → `agama_tantra` (canonical S5). Provides the "
        "nāḍī→graha mapping that grounds prāṇāyāma: right nadi (Sūrya/Piṅgalā) "
        "= Mars(Fire), Sun(Earth), Saturn(Water), Rāhu(Air); left nadi "
        "(Candra/Iḍā) = Moon(Water), Mercury(Earth), Jupiter(Air), "
        "Venus(Fire). Single-witness treatment: the English translation is "
        "readable but the Sanskrit mūla is from an OCR'd text. Claims top out "
        "at `translation-verified-single`. The prāṇāyāma assignment "
        "(Sūrya Bhedana for right-nadi grahas, Candra Bhedana for left-nadi "
        "grahas) is DERIVED from the nāḍī mapping, not directly stated."
    ),
)

MANU = SourceRecord(
    source_id="MANU",
    title="Mānava-Dharmaśāstra (Manusmṛti)",
    source_type=SourceType.PRIMARY_TEXT,
    language="Sanskrit",
    url_or_reference=(
        "GRETIL TEI XML `sa_manusmRti.xml` (Muneo Tokunaga input; Olivelle "
        "verse correspondence carried as @corresp)"
    ),
    notes=(
        "Dharmaśāstra → internal stratum `smrti_shastra` (canonical S2, rank 2). "
        "Single witness: the GRETIL transcription only, so claims top out at "
        "`sanskrit-single`. Locators use the GRETIL xml:id (Manu_N.M) with "
        "Olivelle's numbering in @corresp where it differs."
    ),
)

YAJNAVALKYA = SourceRecord(
    source_id="YAJNAVALKYA",
    title="Yājñavalkyasmṛti",
    source_type=SourceType.PRIMARY_TEXT,
    language="Sanskrit",
    url_or_reference=(
        "GRETIL TEI XML `sa_yAjJavalkyasmRti.xml` (Muneo Tokunaga; normalized by "
        "R. Grünendahl / M. Mehner)"
    ),
    notes=(
        "Dharmaśāstra → `smrti_shastra` (canonical S2, rank 2). Single witness; "
        "claims top out at `sanskrit-single`. xml:id form YajñS_N.M."
    ),
)

GARUDA = SourceRecord(
    source_id="GARUDA",
    title="Garuḍa Purāṇa (ratna-parīkṣā sections)",
    source_type=SourceType.PRIMARY_TEXT,
    language="Sanskrit",
    url_or_reference="GRETIL TEI XML `sa_garuDapurANa.xml` (IAST, verse ids GarP_N,M.K inline)",
    notes=(
        "Purāṇa → internal `itihasa_purana` (canonical S2, rank 3). Ch. 68 is "
        "explicitly 'ratna-tadviśeṣa-vajra-parīkṣaṇa-ādi-varṇana' (examination of "
        "gems, esp. diamond) and ch. 69 covers the eight classes of pearls. "
        "Single witness; claims top out at `sanskrit-single`."
    ),
)

AGNI = SourceRecord(
    source_id="AGNI",
    title="Agni Purāṇa (tīrtha-māhātmya chapters)",
    source_type=SourceType.PRIMARY_TEXT,
    language="Sanskrit",
    url_or_reference="GRETIL TEI XML `sa_agnipurANa.xml` (IAST, verse ids AP_N.NNNab inline)",
    notes=(
        "Purāṇa → `itihasa_purana` (canonical S2). Ch. 109 = tīrthamāhātmya; "
        "chs. 110-112 = Vārāṇasī māhātmya. Single witness; claims top out at "
        "`sanskrit-single`."
    ),
)

CARAKA = SourceRecord(
    source_id="CARAKA",
    title="Caraka Saṃhitā (Sūtra Sthāna — Laṅghanabṛṁhaṇīya Adhyāya)",
    source_type=SourceType.PRIMARY_TEXT,
    language="Sanskrit",
    url_or_reference="carakasamhitaonline.com (online edition, Sūtra Sthāna 22)",
    notes=(
        "Āyurveda → `upaveda` (canonical S4). Provides the mandatory safety gate "
        "for upavāsa (fasting): Laṅghana (fasting/reducing) is contraindicated "
        "for vāta-predominant individuals. Single online witness; claims top out "
        "at `sanskrit-single`. Demographic contraindications (pregnant, elderly, "
        "children) are NOT confirmed in this chapter's summary."
    ),
)

HYP = SourceRecord(
    source_id="HYP",
    title="Haṭhayogapradīpikā (Svātmārāma)",
    source_type=SourceType.PRIMARY_TEXT,
    language="Sanskrit",
    url_or_reference=(
        "GRETIL TEI XML `sa_svAtmArAma-haThayogapradIpikA.xml` "
        "(verse ids HYP_N.M inline in the text)"
    ),
    notes=(
        "Haṭhayoga → `reception` (canonical S6). Ch. 3 is the mudrā chapter "
        "(3.6-3.7 the daśa-mudrā list, 3.9 the secrecy clause). Single witness; "
        "claims top out at `sanskrit-single`."
    ),
)

GHERANDA = SourceRecord(
    source_id="GHERANDA",
    title="Gheraṇḍasaṃhitā",
    source_type=SourceType.PRIMARY_TEXT,
    language="Sanskrit",
    url_or_reference=(
        "GRETIL TEI XML `sa_gheraNDasaMhitA.xml` (P. Thomi input; xml:id "
        "GhS_N.M)"
    ),
    notes=(
        "Haṭhayoga → `reception` (canonical S6). Ch. 3 is the mudrā-paṭala: "
        "3.1-3.5 name all twenty-five mudrās and 3.5 states the secrecy rule. "
        "Single witness; claims top out at `sanskrit-single`."
    ),
)

RAM = SourceRecord(
    source_id="RAM",
    title="Vālmīki Rāmāyaṇa (Yuddha-kāṇḍa)",
    source_type=SourceType.PRIMARY_TEXT,
    language="Sanskrit",
    url_or_reference=(
        "Southern/vulgate recension: valmikiramayan.net Yuddha-kāṇḍa Sarga "
        "105 (IAST + K. M. K. Murthy translation) + shlokam.org Devanagari+"
        "IAST 31-verse pāṭha; GRETIL Baroda Critical Edition mūla "
        "(2_epic/ramayana/ram_06_u.htm) checked for recension scope"
    ),
    notes=(
        "Itihāsa (S3). Recension scope (data): Āditya-hṛdayam = Southern/"
        "vulgate Yuddha-kāṇḍa Sarga 105 (Sarga 107 in some vulgate "
        "printings), 31 verses; the Baroda Critical Edition (GRETIL "
        "ram_06_u.htm constituted mūla) relegates it to Appendix I No. 65 "
        "because Northern recension MSS omit it. Both facts are preserved."
    ),
)

NAVAGRAHASTOTRA = SourceRecord(
    source_id="NAVAGRAHASTOTRA",
    title="Navagraha-stotra (Vyāsa-attributed, 'japākusuma-saṃkāśaṃ')",
    source_type=SourceType.PRIMARY_TEXT,
    language="Sanskrit",
    url_or_reference=(
        "sanskritdocuments.org navanew.itx (Devanagari + English, trans. "
        "Vidhyanath Rao & Srinivas Kalyanaraman) vs sa.wikisource.org "
        "नवग्रहस्तोत्रम् (author: Vedavyāsa); manuscript witnesses: NGMCP "
        "A 1117/15 and A 1173/28(2) (both 'Author: Vyāsa')"
    ),
    notes=(
        "Independent Vyāsa-attributed stotra, NOT a purāṇa extract: the "
        "navagraha stavas that DO carry purāṇa loci are different hymns "
        "(Bṛhaddharma Purāṇa UK 11 = 80-verse navagrahastava, "
        "sanskritdocuments navagrahastavaHvyAsakRRitaH.itx; Brahmāṇḍa "
        "Purāṇa = navagrahapīḍāharastotra, sa.wikisource same page). "
        "Attribution is traditional — no authorial claim is made here."
    ),
)


# ---------------------------------------------------------------------------
# Source record - Matsya Purana (audit item #32)
# ---------------------------------------------------------------------------
MATSYA = SourceRecord(
    source_id="MATSYA",
    title="Matsya Purana",
    source_type=SourceType.PRIMARY_TEXT,
    language="Sanskrit",
    url_or_reference=(
        "GRETIL TEI XML: sa_matsyapurANa1-176.xml (Michio Yano transcription). "
        "Adhyaya 93, verses 13-16: graha to Adhidevata/Pratyadhidevata."
    ),
    notes=(
        "Purana. Single GRETIL witness - no second transcription available. "
        "Confidence: sanskrit-single. The Adhidevata/Pratyadhidevata terms "
        "appear explicitly in 93.15 (sarvesam adhidevatah)."
    ),
)

# ---------------------------------------------------------------------------
# Source record — Shiva Purana (audit item #32)
# ---------------------------------------------------------------------------
SHIVA_PURANA = SourceRecord(
    source_id="SHIVA_PURANA",
    title="Shiva Purana (Vidyeshvara-samhita)",
    source_type=SourceType.PRIMARY_TEXT,
    language="Sanskrit",
    url_or_reference=(
        "GRETIL TEI XML: sa_zivapurANabooks-1-and-7.xml (Michio Yano transcription). "
        "Book 1 (Vidyeshvara-samhita), adhyaya 18 (bhasma) and 25 (Rudraksha-mahatmya)."
    ),
    notes=(
        "Purana. Single GRETIL witness - no second transcription available. "
        "Confidence: sanskrit-single. Bhasma: 1,18.58-82. "
        "Rudraksha: 1,25 (Rudraksha-mahatmya), colophon prathamayam vidyeshvarasamhitayam ... "
        "pancavimsah adhyayah."
    ),
)

# ---------------------------------------------------------------------------
# Claims — BAU 6.4.13–21 (audit item #2)
# ---------------------------------------------------------------------------

BAU_64_CLAIM = SourceClaim(
    claim_id="BAU_6_4_13_21",
    source_id="BAU",
    locator=SourceLocator(
        book="Bṛhadāraṇyaka Upaniṣad",
        chapter="6.4",
        verse="13-21 (M) = 12-20 (K)",
        edition="GRETIL Madhyandina; GRETIL complete, Kāṇva; TITUS paired dump",
    ),
    claim_text_or_summary=(
        "Ritual-context conception / offering-quality rites block: two "
        "conception-spans with two (or three at overlaps) associated offering "
        "surfaces each, then the male-child procreation hymn with its "
        "opening/chant/oblation verses and the milk-rice-with-butter offering "
        "at the pair of closing spans."
    ),
    language="Sanskrit",
    claim_type=ClaimType.PROCEDURE,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "Sanskrit-verified (dual recension, M and K captured side-by-side). "
        "Load-bearing recension variant at 6.4.13: M 'gaurāḥ' vs K 'śuklaḥ' "
        "(see CONF_BAU_64_GAURA). Standing label correction: this block is "
        "'ritual-context conception / offering-quality rites', NEVER 'vrata'."
    ),
)

# ---------------------------------------------------------------------------
# Claims — SB 14.9.1 five-fires block (audit item #3)
# ---------------------------------------------------------------------------

SB_14_9_1_CLAIM = SourceClaim(
    claim_id="SB_14_9_1",
    source_id="SB",
    locator=SourceLocator(
        book="Śatapatha-Brāhmaṇa",
        chapter="14.9.1",
        verse="12-17 (M) = 6.2.9-14 (K)",
        edition="GRETIL Madhyandina kāṇḍa 14 C-text; TITUS dual-stream dump",
    ),
    claim_text_or_summary=(
        "Five-fires (pañcāgni-vidyā) chain: svargaloka → śraddhā → Somo rājā; "
        "parjanya → soma → vṛṣṭiḥ; ayam loka / pṛthivī → vṛṣṭi → anna; "
        "puruṣa → anna → retaḥ; yoṣā → retaḥ → puruṣaḥ. Sixth fire: puruṣo "
        "bhāsvaravaraṇaḥ. Devāyana six; pitṛyāṇa; mantha rite = M 14.9.3 = "
        "K 6.3 (order-variant)."
    ),
    language="Sanskrit",
    claim_type=ClaimType.DOCTRINE,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "Sanskrit-verified (dual edition). Conflict records: pañcāgni-attr-swap "
        "(candramā ↔ diśo 'ṅgārā in the svarga fire); local attr-swap in the "
        "pṛthivī fire. K-only loop-closure line: 'punaḥ puruṣāgnau hūyante, "
        "tato yoṣāgnau jāyante' (forced back into the puruṣa fire, then reborn "
        "from the yoṣā fire); K-add 'rājānam' at parjanya. Parallel noted: "
        "ChU 5.3–5.10 (at item #3: cross-check only; now REGISTERED as "
        "CHU_5_3_10, audit item #11)."
    ),
)

# ---------------------------------------------------------------------------
# Claims — Chāndogya-Upaniṣad 5.3–5.10 five-fires parallel (audit item #11)
# ---------------------------------------------------------------------------

CHU_5_3_10_CLAIM = SourceClaim(
    claim_id="CHU_5_3_10",
    source_id="CHU",
    locator=SourceLocator(
        book="Chāndogya-Upaniṣad",
        chapter="5.3-5.10",
        verse="5.3.1-5.10.10 (GRETIL khaṇḍas)",
        edition="GRETIL mūla IAST; wisdomlib Devanagari per-verse pages",
        translation="Swami Lokeswarananda (Motilal Banarsidass)",
    ),
    claim_text_or_summary=(
        "Śruti five-fires (pañcāgni-vidyā) chain + paths: heaven=agni "
        "(sun=samit, rays=dhūma, day=arcis, moon=aṅgārā, "
        "stars=visphuliṅga); parjanya=agni; pṛthivī=agni; puruṣa=agni "
        "(speech=samit, prāṇa=dhūma, tongue=arcis, eyes=aṅgārā, "
        "ears=visphuliṅga); yoṣā=agni (upastha=samit, "
        "upamantraṇa=dhūma, yoni=arcis, antaḥ=aṅgārā, "
        "abhinandā=visphuliṅga); fifth offering = āpaḥ puruṣavacasaḥ → "
        "garbha. Devāyāna path: arcis→ahaḥ→āpūryamāṇapakṣa→"
        "ṣaḍ-udan-māsa→saṃvatsara→āditya→candra→vidyut→"
        "amānava-puruṣa→brahma. Pitṛyāṇa: dhūma→rātri→aparapakṣa→"
        "ṣaḍ-dakṣiṇa-māsa→pitṛloka→ākāśa→candra (somo rājā, devā "
        "bhakṣayanti)→yavātsaṃpāta→vāyu→dhūma→abhra→megha→rain→"
        "vrīhi-yava-oṣadhi-vanaspataya tilamāṣā; durniṣprapataram. "
        "Result verse: 'atha ha ya etān evaṃ pañcāgnīn veda na saha "
        "tair apy ācaran pāpmanā lipyate | śuddhaḥ pūtaḥ puṇyaloko "
        "bhavati' (GRETIL 5.10.9)."
    ),
    language="Sanskrit",
    translation=(
        "Lokeswarananda, 5.4.1: 'O Gautama, heaven is the [sacrificial] "
        "fire; the sun is its fuel; the rays are the smoke; day is the "
        "flame; the moon is the embers; and the stars are the sparks.' "
        "— 5.7.1 (commentary numbering; GRETIL 5.6.2): 'O Gautama, man "
        "is the [sacrificial] fire; speech is his fuel; prāṇa is the "
        "smoke; the tongue is the flame; the eyes are the embers; and "
        "the ears are the sparks.' — 5.10.1-2 (GRETIL 5.9.2+5.10.1): "
        "'Those who know this [about the five fires] … they go after "
        "death to the world of light … and from the moon to lightning. "
        "There someone, not human, receives them and leads them to "
        "brahmaloka. This is the path of the gods.'"
    ),
    claim_type=ClaimType.DOCTRINE,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "Sanskrit-verified (dual witness: GRETIL IAST mūla span vs "
        "wisdomlib Devanagari per-verse pages). No substantive "
        "variance. Edition numbering variance (data, not conflict): "
        "from GRETIL 5.6.2 onward the commentary-based khaṇḍa numbering "
        "is +1 (GRETIL 5.6.2 = commentary 5.7.1; GRETIL 5.7.2 = "
        "commentary 5.8.1; GRETIL 5.9.2 + 5.10.1 = commentary "
        "5.10.1-2). Cross-check role: independent Śruti parallel "
        "confirming SB_14_9_1 — five-fire order identical, fire-parts "
        "mapping (samit/dhūma/arcis/aṅgāra/visphuliṅga) identical, "
        "devāyāna/pitṛyāṇa outcomes identical; GRETIL 5.9.1 carries the "
        "return-to-the-fires passage corresponding to the SB Kāṇva "
        "loop-closure line. Never promoted over the SB anchor; cell "
        "'sb14.9.1' carries both claims (audit item #11 upgrade of the "
        "item #3 'S6 cross-check only' note)."
    ),
)

# ---------------------------------------------------------------------------
# Claims — Mahābhārata Viṣṇusahasranāma (audit item #12, 2026-10-24)
# ---------------------------------------------------------------------------

MBH_13_135_CLAIM = SourceClaim(
    claim_id="MBH_13_135",
    source_id="MBH",
    locator=SourceLocator(
        book="Mahābhārata, Anuśāsana Parva",
        chapter="13,135 (GRETIL; printed vulgate 'Anuśāsana 149')",
        verse="frame 001-013; names-run 014-141; phala 142",
        edition=(
            "GRETIL mūla IAST (mbh_13_u.htm) vs VedKosh full Devanagari+"
            "IAST 108-shloka pāṭha"
        ),
        translation="Kisari Mohan Ganguli (public domain; sacred-texts CXLIX / wisdomlib)",
    ),
    claim_text_or_summary=(
        "Viṣṇusahasranāma frame: Yudhiṣṭhira's six questions (kim ekaṃ "
        "daivataṃ loke … ko dharmaḥ sarvadharmāṇāṃ … kiṃ Japanmucyate "
        "jantur janmasaṃsārabandhanāt, GRETIL 13,135.002-003) and "
        "Bhīṣma's reply (jagatprabhuṃ devadevam anantaṃ puruṣottamam | "
        "stuvan nāmasahasreṇa puruṣaḥ satatotthitaḥ, 13,135.004); the "
        "1000-name run 13,135.014-141 opening 'viśvaṃ viṣṇur vaṣaṭkāro "
        "bhūtabhavyabhavatprabhuḥ'; phala at 13,135.142: 'ākāśāt "
        "patitaṃ toyaṃ yathā gacchati sāgaram | sarvadevanamaskāraḥ "
        "keśavaṃ prati gacchati' + 'jitaṃ te puṇḍarīkākṣa'."
    ),
    language="Sanskrit",
    translation=(
        "Ganguli (framing, Section CXLIX): 'Who may be said to be the "
        "one god in the world? Who may be said to be the one object "
        "which is our sole refuge? … What are those Mantras by reciting "
        "which a living creature becomes freed from the bonds of birth "
        "and life?' — Bhīṣma: 'One should always, with alacrity and "
        "throwing away all languor, hymn the praises of that Lord of "
        "the universe, that god of gods (viz., Vasudeva), who is "
        "Infinite and the foremost of all Beings, by uttering His "
        "thousand names.' — Phala: 'Even thus have I recited to you, "
        "without any exception, the thousand excellent names of the "
        "high-souled Kesava … That man who with devotion and "
        "perseverance and heart wholly turned towards him, recites "
        "these thousand names of Vasudeva every day, after having "
        "purified himself, succeeds in acquiring great fame, a position "
        "of eminence among his kinsmen, enduring prosperity, and "
        "lastly, that which is of the highest benefit to him (viz., "
        "emancipation itself).'"
    ),
    claim_type=ClaimType.DOCTRINE,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "Sanskrit-verified (dual witness: GRETIL IAST mūla span vs "
        "VedKosh Devanagari+IAST full pāṭha). Letter-identical core "
        "across the names run; recorded pada-level recension variants "
        "(data, not conflicts): GRETIL 'virato' vs pāṭha 'virajo'; "
        "'samdha' vs 'sandha'; 'paramahspaṣṭa' vs 'paramaspaṣṭa'; "
        "framing ṛṣi/chanda verses 014*0631/0632 carry 'viśvarūpadhṛk' "
        "vs 'devakīsutaḥ' alternatives. GRETIL @018 variant block "
        "(kiṃ japyaṃ Sāvitrī digression at 26d) is apparatus-flagged "
        "variant material, absent from the standing 108-shloka pāṭha. "
        "Numbering variance (data): GRETIL 13,135 = printed vulgate "
        "'Anuśāsana 149' (Ganguli/sacred-texts Section CXLIX); GRETIL "
        "13,149 is a different chapter. Anchor for the "
        "Vishnu-worship/nama-japa remedy rows."
    ),
)


# ---------------------------------------------------------------------------
# Claims — Navagraha bīja-mantra cluster (audit item #13, 2026-10-24)
# ---------------------------------------------------------------------------

NAVAGRAHA_BIJA_CLAIM = SourceClaim(
    claim_id="NAVAGRAHA_BIJA",
    source_id="GRAHABIJA",
    locator=SourceLocator(
        book="Navagraha bīja-mantra compilation tradition",
        chapter="navagraha bīja set (nine grahas)",
        verse="not verse-located (paddhati formula, no known author)",
        edition="two independent modern compilations (see source record)",
        translation="compilation glosses, English",
    ),
    claim_text_or_summary=(
        "Nine bīja formulas, one per graha, all sharing the pattern 'oṃ + "
        "three seed syllables (āṃ/īṃ/auṃ on one consonant cluster) + saḥ + "
        "graha name in the dative + namaḥ': sūrya hrāṃ hrīṃ hrauṃ saḥ "
        "sūryāya namaḥ; candra śrāṃ śrīṃ śrauṃ saḥ candrāya namaḥ; maṅgala "
        "krāṃ krīṃ krauṃ saḥ bhaumāya namaḥ; budha brāṃ brīṃ brauṃ saḥ "
        "budhāya namaḥ; guru grāṃ grīṃ grauṃ saḥ gurave namaḥ; śukra drāṃ "
        "drīṃ drauṃ saḥ śukrāya namaḥ; śani prāṃ prīṃ prauṃ saḥ "
        "śanaiścarāya namaḥ; rāhu bhrāṃ bhrīṃ bhrauṃ saḥ rāhave namaḥ; ketu "
        "srāṃ srīṃ srauṃ saḥ ketave namaḥ."
    ),
    claim_type=ClaimType.OBSERVANCE,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "S6 modern-compilation, never strata-promotive. Cross-reference "
        "verification: two independent compilations agree on all nine "
        "forms; AstroBhava states the bījas are 'traditional tantric "
        "formulas of no known author' and that BPHS's graha-śānti gives "
        "Vedic verses instead. ENGINE ALIGNMENT (settled 2026-10-24, "
        "multi-script rule): where multiple scripts/compilations attest "
        "distinct mantras or tantric bījas, all variants are surfaced "
        "with their script/tradition attribution rather than picking one "
        "— 5/9 single-form (Sun, Mercury, Jupiter, Venus, Saturn); Moon "
        "carries 'candramase' (Vedic-dative paddhati) + 'candrāya' "
        "(Purohit Darpan paddhati); Mars carries 'krāṃ krīṃ krauṃ saḥ "
        "bhaumāya' (Purohit Darpan / tantric triad) + 'kliṃ kliṃ kliṃ "
        "sauḥ maṅgalāya' (kāma-bīja tantric variant); Rahu carries "
        "'bhrāṃ bhrīṃ bhrauṃ saḥ rāhave' (triad) + 'rāṃ rāhve' (short "
        "compilation); Ketu carries 'srāṃ srīṃ srauṃ saḥ ketave' (triad) "
        "+ 'keṃ ketave' (short compilation). Never presented as śruti or "
        "verse-level."
    ),
)

# ---------------------------------------------------------------------------
# Claims — Vālmīki Rāmāyaṇa Āditya-hṛdayam (audit item #14, 2026-10-24)
# ---------------------------------------------------------------------------

RAM_6_105_CLAIM = SourceClaim(
    claim_id="RAM_6_105",
    source_id="RAM",
    locator=SourceLocator(
        book="Vālmīki Rāmāyaṇa, Yuddha-kāṇḍa",
        chapter="Sarga 105 (Southern/vulgate; Sarga 107 in some vulgate eds; Baroda CE App. I No. 65)",
        verse="6.105.1-31 (frame 1-5; stotra & namaskāra 6-24; phala & triguṇita japa 25-31)",
        edition=(
            "valmikiramayan.net Sarga 105 IAST vs shlokam.org Devanagari+IAST "
            "31-verse pāṭha; GRETIL ram_06_u.htm (Baroda CE mūla) checked"
        ),
        translation="K. M. K. Murthy (valmikiramayan.net, 2009) + shlokam.org English",
    ),
    claim_text_or_summary=(
        "Āditya-hṛdayam (31 verses): Agastya approaches battle-weary Rāma "
        "(tato yuddhapariśrāntaṃ samare cintayā sthitam, 6.105.1) and "
        "imparts the hymn (ādityahṛdayaṃ puṇyaṃ sarvaśatruvināśanam | "
        "jayāvahaṃ japennityamakṣayyaṃ paramaṃ śivam || sarvamaṅgalamaṅgalyaṃ "
        "sarvapāpapraṇāśanam | cintāśokapraśamanamāyurvardhanamuttamam, "
        "6.105.4-5; raśmimantaṃ samudyantaṃ devāsuranamaskṛtam | pūjayasva "
        "vivasvantaṃ bhāskaraṃ bhuvaneśvaram, 6.105.6). Explicit jyotiṣa "
        "locus at 6.105.15: 'nakṣatragrahatārāṇāmadhipo viśvabhāvanaḥ | "
        "tejasāmapi tejasvī dvādaśātmannamo'stu te'. Phala & procedure at "
        "6.105.25-26, 29: 'enamāpatsu kṛcchreṣu kāntāreṣu bhayeṣu ca | "
        "kīrtayan puruṣaḥ kaścinnāvasīdati rāghava || pūjayasvainamekāgro "
        "devadevaṃ jagatpatim | etattriguṇitaṃ japtvā yuddheṣu vijayiṣyasi' "
        "+ 'trirācamya śucirbhūtvā' (threefold ācamana + 3x recitation "
        "facing the Sun)."
    ),
    language="Sanskrit",
    translation=(
        "K. M. K. Murthy (6.105.4-6, 15, 25-26): 'Aditya Hridaya … is to "
        "be muttered at all times; is holy, which can destroy all the "
        "adversaries, which can bestow victory, giving undecaying "
        "prosperity, supremely auspicious, the blessing of all blessings, "
        "root out all sins, allay all anxiety and grief, excellent and "
        "prolong life. Worship the sun-god, the ruler of the worlds, who "
        "is crowned with the rays, who appears at the horizon, who is "
        "greeted by the gods and the demons alike … (15) He is the "
        "controller of all lunar mansions, planets and stars, the creator "
        "of all and the resplendent among the splendid. O god, appearing "
        "in twelve forms, hail to you! … (25-26) O Rama! No individual "
        "glorifying this sun-god, in distresses, in difficulties, in the "
        "woods or in times of peril, comes to grief. Worship this sun-god "
        "… with undivided attention. Muttering this praise three times, "
        "you will come out victorious in battles.'"
    ),
    claim_type=ClaimType.DOCTRINE,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "Sanskrit-verified (S3 Itihāsa, dual Southern/vulgate witness: "
        "valmikiramayan.net Sarga 105 vs shlokam.org Devanagari+IAST). "
        "RECENSION SCOPE (preserved per multi-script policy): Southern/"
        "vulgate recension (Govindarāja, Tilaka, Gita Press) carries "
        "Sarga 105 in full (31 vv.); Baroda Critical Edition (GRETIL "
        "ram_06_u.htm constituted mūla) omits it from the main text and "
        "prints it in Appendix I No. 65 because Northern MSS lack it. "
        "PADA-LEVEL VARIANTS across Southern printings (both preserved): "
        "v.3d 'vijayiṣyase' vs 'vijayiṣyasi'; v.9b/c 'sādhyā aśvinau … "
        "prajāḥ prāṇa' vs 'sādhyā hyaśvinau … prajāprāṇa'; v.11d "
        "'mārtaṇḍako'ṃśumān' vs 'mārtāṇḍa aṃśumān'; v.12b 'tapano'haskaro "
        "raviḥ' vs 'tapano bhāskaro raviḥ'; v.18d 'pracaṇḍāya namo'stu te' "
        "vs 'mārtāṇḍāya namo namaḥ'; v.21b 'haraye viśvakarmaṇe' vs "
        "'vahnaye viśvakarmaṇe'; v.23c 'eṣa caivāgnihotraṃ' vs 'eṣa "
        "evāgnihotraṃ'; v.24a/d 'devāśca … sarveṣu paramaprabhuḥ' vs "
        "'vedāśca … sarva eṣa raviḥ prabhuḥ'; v.27c 'tato'gastyo jagāma "
        "sa' vs 'tadāgastyo jagāma ca'; v.30b 'yuddhārthaṃ' vs 'yuddhāya' "
        "(plus a valmikiramayan.net OCR typo at v.13b 'bugyajuḥ' for "
        "'ṛgyajuḥ'). Anchors the Sun 'Aditya Hridayam' entries in "
        "remedies.py and graha_reference.py."
    ),
)

# ---------------------------------------------------------------------------
# Claims — Navagraha-stotra, Vyāsa-attributed (audit item #15, 2026-10-24)
# ---------------------------------------------------------------------------

NAVAGRAHA_STOTRA_CLAIM = SourceClaim(
    claim_id="NAVAGRAHA_STOTRA",
    source_id="NAVAGRAHASTOTRA",
    locator=SourceLocator(
        book="Navagraha-stotra (Vyāsa-attributed)",
        chapter="one dhyāna verse per graha (Sun→Ketu) + phalaśruti",
        verse="1-9 stotra; 10-12 phalaśruti; colophon",
        edition=(
            "sanskritdocuments.org navanew.itx vs sa.wikisource.org; "
            "MS: NGMCP A 1117/15, A 1173/28(2)"
        ),
        translation=(
            "Dr. Vidhyanath Rao and Dr. Srinivas Kalyanaraman "
            "(sanskritdocuments.org)"
        ),
    ),
    claim_text_or_summary=(
        "Twelve anuṣṭubh verses, one dhyāna verse per graha in the order "
        "Sun, Moon, Mars, Mercury, Jupiter, Venus, Saturn, Rāhu, Ketu, then "
        "three phala verses: (1) japākusumasaṃkāśaṃ kāśyapeyaṃ mahādyutim | "
        "tamo'riṃ sarvapāpaghnaṃ praṇato'smi divākaram; (2) "
        "dadhiśaṅkhatuṣārābhaṃ kṣīrodārṇavasaṃbhavam | namāmi śaśinaṃ somaṃ "
        "śambhormukuṭabhūṣaṇam; (3) dharaṇīgarbhasaṃbhūtaṃ "
        "vidyutkāntisamaprabham | kumāraṃ śaktihastaṃ taṃ maṅgalaṃ "
        "praṇamāmyaham; (4) priyaṅgukalikāśyāmaṃ rūpeṇāpratimaṃ budham | "
        "saumyaṃ saumyaguṇopetaṃ taṃ budhaṃ praṇamāmyaham; (5) devānāṃ ca "
        "ṛṣīṇāṃ ca guruṃ kāñcanasaṃnibham | buddhibhūtaṃ trilokeśaṃ taṃ "
        "namāmi bṛhaspatim; (6) himakundamṛṇālābhaṃ daityānāṃ paramaṃ "
        "gurum | sarvaśāstrapravaktāraṃ bhārgavaṃ praṇamāmyaham; (7) "
        "nīlāñjanasamābhāsaṃ raviputraṃ yamāgrajam | chāyāmārtaṇḍasaṃbhūtaṃ "
        "taṃ namāmi śanaiścaram; (8) ardhakāyaṃ mahāvīryaṃ "
        "candrādityavimardanam | siṃhikāgarbhasaṃbhūtaṃ taṃ rāhuṃ "
        "praṇamāmyaham; (9) palāśapuṣpasaṃkāśaṃ tārakāgrahamastakam | "
        "raudraṃ raudrātmakaṃ ghoraṃ taṃ ketuṃ praṇamāmyaham. Phala: (10) "
        "iti vyāsamukhodgītaṃ yaḥ paṭhetsusamāhitaḥ | divā vā yadi vā "
        "rātrau vighnaśāntirbhaviṣyati; (11) naranārīnṛpāṇāṃ ca bhaved "
        "duḥsvapnanāśanam | aiśvaryamatulaṃ teṣāmārogyaṃ puṣṭivardhanam; "
        "(12) grahanakṣatrajāḥ pīḍās taskarāgnisamudbhavāḥ | tāḥ sarvāḥ "
        "praśamaṃ yānti vyāso brūte na saṃśayaḥ. Colophon: iti "
        "śrīvyāsaviracitaṃ (ādityādi)navagrahastotraṃ sampūrṇam."
    ),
    language="Sanskrit",
    translation=(
        "Vidhyanath Rao & Srinivas Kalyanaraman, verbatim: (1) 'I pray to "
        "the Sun, the day-maker, destroyer of all sins, the enemy of "
        "darkness, of great brilliance, the descendent of KAshyapa, the one "
        "who shines like the japA flower.' (2) 'I pray to the Moon who "
        "shines coolly like curds or a white shell, who arose from the "
        "ocean of milk, who has a hare on him, Soma, who is the ornament of "
        "Shiva's hair.' (3) 'I pray to Mars, born of Earth, who shines with "
        "the same brilliance as lightning, the young man who carries a "
        "spear.' (4) 'I pray to Mercury, dark like the bud of millet, of "
        "unequalled beauty, gentle and agreeable.' (5) 'I pray to Jupiter, "
        "the teacher of gods and rishis, intellect incarnate, lord of the "
        "three worlds.' (6) 'I pray to Venus, the utimate [sic] preceptor "
        "of demons, promulgator of all learning, he who shines like the "
        "fiber of snow-white jasmine.' (7) 'I pray to Saturn, the slow "
        "moving, born of Shade and Sun, the elder brother of Yama, the "
        "offspring of Sun, he who has the appearance of black collyrium.' "
        "(8) 'I pray to Rahu, having half a body, of great bravery, the "
        "eclipser of the Moon and the Sun, born of SimhikA.' (9) 'I pray to "
        "Ketu, who has the appearance of PalAsha flower, the head of stars "
        "and planets, fierce and terrifying.' (10) 'Those who read the song "
        "sung by VyAsa, will be joyous, sovereign and powerful, and will "
        "succeed in appeasing obstacles, occurring by day or by night.' "
        "(11) 'Bad dreams of men, women and kings alike will be destroyed "
        "and they will be endowed with unparalleled riches, good health and "
        "enhancing nourishment.' (12) 'All the pain, devastation caused by "
        "fire, planets and stars will be of the past, so spoke VyAsa, "
        "emphatically.'"
    ),
    claim_type=ClaimType.DOCTRINE,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "S6 RECEPTION (Vyāsa-attributed stotra, no purāṇa locus) — "
        "sanskrit-verified as to TEXT FORM only, never strata-promotive: "
        "S6 caps its rank, so it never outranks an S1/S3 anchor. Dual "
        "Sanskrit witness sanskritdocuments.org vs sa.wikisource.org agree "
        "on the whole 12-verse span; differences orthographic only "
        "(anusvāra संकाश/सङ्काश at vv.1,9; संभव/सम्भव v.2; "
        "सिंहिकागर्भसंभूत/संभूत v.8; काञ्चनसन्निभ/संनिभ v.5; "
        "नीलांजन/नीलाञ्जन v.7) — no phonological or semantic variance. "
        "VERSE-COUNT VARIANCE (data, both preserved): the full pāṭha = 12 "
        "verses (9 stotra + 3 phala) in both witnesses and in both NGMCP "
        "manuscripts (A 1117/15 ends at its v.12 'grahanakṣatrajāḥ pīḍās "
        "taskarāgnisamudbhavāḥ … vyāso brūte na saṃśayaḥ'); 11-verse "
        "printings drop the 'grahanakṣatrajāḥ' phala verse (e.g. the "
        "DevDhun online pāṭha). NĀMAN-VARIANTS (data, both preserved): v.3 "
        "'taṃ maṅgalaṃ' vs 'kumāraṃ śaktihastaṃ ca maṅgalam' vs 'taṃ kujaṃ "
        "[maṅgalaṃ]' (vignanam.org, Kuja bracketed); v.4 'rūpeṇāpratimaṃ' "
        "vs MS A 1173 'rūpeṇa pratimaṃ himam … namāmi śaśinaḥ sutam'; v.5 "
        "'buddhibhūtaṃ' vs vignanam 'buddhimantaṃ'; v.8 'mahāvīryaṃ' vs "
        "vignanam 'mahāvīraṃ'; MS A 1173 further reads v.1 "
        "'praṇamāmi divākaraṃ', v.7 'nīlāñjanasamākāraṃ … māhādvitim', v.9 "
        "'parāladhūmaśaṃkāśaṃ tārāgraha vimarddanaṃ' and a divergent phala "
        "('iti vyāsamukhodbhūtaṃ ye paṭhaṃti samāhitāḥ … śāntis teṣāṃ "
        "prajāyate') — a corrupt popular MS recension, recorded as data, "
        "not adopted. Colophon splits 'navagrahastotraṃ' vs "
        "'ādityādinavagrahastotraṃ'. A Khemraj Shrikrishnadass print (2002) "
        "byte-comparison is reported by a secondary site only and was NOT "
        "re-read here. ENGINE RELEVANCE: grounds graha_reference.py "
        "_STOTRA_VERSE (one verse locator per graha) and remedies.py "
        "mantra rows; the cells anchored elsewhere (S1/S3) still govern "
        "efficacy claims."
    ),
)

# ---------------------------------------------------------------------------
# Claims — BPHS 84 (printed 85) graha-śānti: homa materials (audit item #18)
# ---------------------------------------------------------------------------

BPHS_84_HOMA_CLAIM = SourceClaim(
    claim_id="BPHS_84_HOMA",
    source_id="BPHS",
    locator=SourceLocator(
        book="Bṛhat-Pārāśara-Horā-Śāstra",
        chapter="84 (transcription ch. 84 = Santhanam ch. 84; VedicSpace TOC runs +1)",
        verse="21-22",
        edition="sanskritdocuments.org par8190.itx + par8190.html (same transcription)",
        translation="none consulted for these two verses — read directly from the Sanskrit",
    ),
    claim_text_or_summary=(
        "Homa materials and counts for graha-śānti, in graha order "
        "(Sun→Ketu): arka, palāśa, khadira, apāmārga, pippala, udumbara, "
        "śamī, dūrvā, kuśa as samidh; the āhutis are offered with madhu "
        "(honey) and sarpis (ghee), or with dadhi (curd), or with kṣīra "
        "(milk); per graha 108 or 28 āhutis — 'ekaikasya tvaṣṭā śatam "
        "aṣṭāviṃśatir eva vā' (v.22)."
    ),
    language="Sanskrit",
    translation=None,
    claim_type=ClaimType.PROCEDURE,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "sanskrit-verified (dual witness, found in Phase 3b): sanskritdocuments "
        "transcription vv.21-22 vs the Chaukhamba edition of Śrī Sūreśa Miśra "
        "(graha-śānti = ch. 87 there, same verses at vv.19-20) — identical "
        "content: arka, palāśa, khadira, apāmārga, pippala, udumbara, śamī, "
        "dūrvā, kuśa, and 108 or 28 āhutis. The Miśra Hindi gloss confirms the "
        "graha order explicitly (Sun=arka, Moon=palāśa, Mars=khadira, "
        "Mercury=apāmārga, Jupiter=pippala, Venus=udumbara, Saturn=śamī). "
        "Differences are OCR-level (akah for arkah, pishpalah for pippalah) and "
        "of verse NUMBERING, not wording. Explicitly NOT the tantric bīja "
        "mantras (item #13) — the chapter prescribes a Vedic mantra per graha. "
        "Chapter numbering: 84 in the transcription = 87 in Miśra (the VedicSpace "
        "TOC runs yet another way) — cite by chapter title, not number. The "
        "narrower Chaturdashi context distinguishes it from "
        "BPHS_87_4_13_PROCEDURE, which prescribes a different wood set."
    ),
)

def _bphs84_locator(verse: str) -> SourceLocator:
    """BPHS 84 grahaśānti locator (transcription numbering = Miśra numbering)."""
    return SourceLocator(
        book="Bṛhat-Pārāśara-Horā-Śāstra",
        chapter="84 (transcription) = 87 (Miśra), grahaśānti",
        verse=verse,
        edition=(
            "sanskritdocuments par8190 (.itx + .html) vs Chaukhamba, "
            "Śrī Sūreśa Miśra (OCR text)"
        ),
        translation="Miśra Hindi gloss, verse-by-verse",
    )


# The japa-count verse (84.19-20) is a cipher verse. Only four of its nine
# counts are stated by any witness; the rest are decoded. One claim would hide
# that split, so it is three: witnessed, decoded-and-uncontested, and
# decoded-with-a-live-competing-reading.
BPHS_84_JAPA_WITNESSED_CLAIM = SourceClaim(
    claim_id="BPHS_84_JAPA_WITNESSED",
    source_id="BPHS",
    locator=_bphs84_locator("19-20 (transcription) = 17-18 (Miśra)"),
    claim_text_or_summary=(
        "Japa counts for graha-śānti, cipher-words multiplied by a thousand "
        "(v.20), witnessed by the Miśra gloss for the first four grahas only — "
        "'sapta rudrā diśo nandā navacandrā nṛpās tathā | tripakṣā aṣṭacandrāś ca "
        "saptacandrās tathaiva ca || imāḥ saṃkhyāḥ sahasraghnā japa-saṃkhyāḥ "
        "prakīrtitāḥ | kramād arkādikheṭānāṃ' → Sun 7,000 ('sapta'); Moon 11,000 "
        "('rudrā'); Mars 10,000 ('diśo'); Mercury 9,000 ('nandā')."
    ),
    language="Sanskrit",
    translation=(
        "Miśra gloss on the first four: 'सूर्य का मन्त्र 7000, चन्द्रमा का 11000, "
        "मंगल का 10000, बुध का 9000' (Sun 7,000; Moon 11,000; Mars 10,000; "
        "Mercury 9,000)."
    ),
    claim_type=ClaimType.PROCEDURE,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "sanskrit-verified for THESE FOUR ONLY (dual witness: sanskritdocuments "
        "transcription + Chaukhamba/Miśra OCR, whose Hindi gloss states them "
        "explicitly). These are recitation counts for the chapter's own Vedic "
        "mantras — NOT the tantric bīja forms (item #13), and NOT a japa "
        "prescription for the app's bīja mantras. The remaining five counts are "
        "NOT witnessed and are split out into BPHS_84_JAPA_CIPHER_DECODED and "
        "BPHS_84_JAPA_UNRESOLVED_DECODE — never cite this claim for them."
    ),
)

BPHS_84_JAPA_CIPHER_DECODED_CLAIM = SourceClaim(
    claim_id="BPHS_84_JAPA_CIPHER_DECODED",
    source_id="BPHS",
    locator=_bphs84_locator("19-20 (transcription) = 17-18 (Miśra)"),
    claim_text_or_summary=(
        "Japa counts for Venus and Saturn are NOT stated by any witness. They are "
        "a decode of BPHS 84.19's cipher words, applying the code-word numerals "
        "used for the four witnessed counts: Venus 16,000 ('nṛpa' 16), Saturn "
        "15,000 ('pakṣa' 15)."
    ),
    language="Sanskrit",
    translation=None,
    claim_type=ClaimType.PROCEDURE,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.LOCATOR_VERIFIED,
    notes=(
        "cipher-decode, NOT witnessed — the Miśra gloss stops after Mercury. The "
        "mūla is settled (both transcriptions agree word for word); only the "
        "numeral reading is at issue. Kept separate from "
        "BPHS_84_JAPA_UNRESOLVED_DECODE because no competing decode is on record "
        "for these two: the compounds carry no '-candra' element, so the "
        "ambiguity that affects Jupiter/Rāhu/Ketu does not arise here."
    ),
)

BPHS_84_JAPA_UNRESOLVED_DECODE_CLAIM = SourceClaim(
    claim_id="BPHS_84_JAPA_UNRESOLVED_DECODE",
    source_id="BPHS",
    locator=_bphs84_locator("19-20 (transcription) = 17-18 (Miśra)"),
    claim_text_or_summary=(
        "Jupiter, Rāhu and Ketu japa counts are cipher-decoded and the decode is "
        "UNRESOLVED. Engine currently carries Jupiter 9,000 ('nava-candrā'), Rāhu "
        "8,000 ('aṣṭa-candrā'), Ketu 7,000 ('sapta-candrā'). Competing reading of "
        "the same mūla: 19,000 / 18,000 / 17,000, i.e. '-candrā' contributes the "
        "digit 1. Both readings yield nine values for nine grahas."
    ),
    language="Sanskrit",
    translation=None,
    claim_type=ClaimType.PROCEDURE,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.LOCATOR_VERIFIED,
    notes=(
        "UNRESOLVED — record, do not adopt. For the competing reading: v.19 "
        "writes bare 'sapta' for the Sun but 'sapta-candrā' for Ketu, so -candrā "
        "is not inert; the current decode also gives Sun and Ketu both 7,000 and "
        "Mercury and Jupiter both 9,000, i.e. duplicate values in a list "
        "explicitly ordered 'kramāt' (v.20). Against: no witness states any of "
        "these three, so internal consistency alone cannot settle it — a "
        "commentary or printed critical edition is required. Engine values are "
        "unchanged pending that witness."
    ),
)

BPHS_32_KARAKAS_CLAIM = SourceClaim(
    claim_id="BPHS_32_KARAKAS",
    source_id="BPHS",
    locator=SourceLocator(
        book="Bṛhat-Pārāśara-Horā-Śāstra",
        chapter="32 (transcription), kārakādhyāya",
        verse="1-6",
        edition="sanskritdocuments.org par3140.itx (ch. 31-40)",
        translation="none consulted — read directly from the Sanskrit",
    ),
    claim_text_or_summary=(
        "Chara-kāraka scheme: seven kārakas from the Sun to Saturn, or eight "
        "including Rāhu ('sapta ravyādi śanyantān rāhuvantān vā aṣṭasaṃkhyakān'); "
        "if two grahas tie in aṃśas, take the Rāhu-included scheme "
        "('aṃśaiḥ samau grahau cet rāhuvantan cintayet'); the ātmakāraka is the "
        "graha with the highest degree within its sign, ties resolved by kalā "
        "then vikalā; the rest follow in descending order as amātyakāraka, "
        "bhrātṛkāraka, mātṛkāraka, pitṛkāraka, putrakāraka, jñātikāraka, "
        "dārakāraka; Rāhu's aṃśas are counted in reverse — subtracted from 30 "
        "('vilomagamanād rāhoḥ aṃśāḥ śodhyāḥ khavahnitaḥ')."
    ),
    language="Sanskrit",
    translation=None,
    claim_type=ClaimType.CALCULATION,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "sanskrit-single: one volunteer transcription (both .itx/.html not "
        "fetched for this chapter — .itx read). Anchors the ARITHMETIC in "
        "karakas.py: the descending-aṃśa order and the Rāhu reverse-count rule "
        "are both explicitly in the text, which is why the implementation "
        "counts Rāhu as 30 - degree. VARIANTS left open, not implemented: the "
        "text allows a seven-karaka scheme (Sun..Saturn only); and the clause "
        "'budhau rāśikalādhikyāt grāhvo naiva ātmakārakaḥ' (a special Mercury "
        "rule) is ambiguous as transmitted and is NOT implemented. This claim "
        "does NOT authorise any iṣṭa-devatā derivation: BPHS gives the kārakas, "
        "never the 12th-from-kārakāṃśa deity rule (audit item #19)."
    ),
)

BPHS_33_KARAKAMSA_PHALA_CLAIM = SourceClaim(
    claim_id="BPHS_33_KARAKAMSA_PHALA",
    source_id="BPHS",
    locator=SourceLocator(
        book="Bṛhat-Pārāśara-Horā-Śāstra",
        chapter="33 (transcription), kārakāṃśaphalādhyāya",
        verse="2-8",
        edition="sanskritdocuments.org par3140.itx (ch. 31-40)",
        translation="none consulted — read directly from the Sanskrit",
    ),
    claim_text_or_summary=(
        "Results keyed to the navāṃśa sign occupied by the ātmakāraka "
        "(kārakāṃśa), vv.2-8: Aries — mice and cats in the house, always causing "
        "fear, especially when the AK is afflicted (2); Taurus — happy, with "
        "quadrupeds; Gemini — diseases such as itching (3); Cancer — fear from "
        "water; Leo — fear from beasts; Virgo — itching and stoutness (4); Libra "
        "— born a vaiśya, skilled in cloth-making; Scorpio — fear from snakes, "
        "affliction of the mother's breast (5); Sagittarius — a fall from a "
        "height or from a vehicle; Capricorn — creatures born of water, and "
        "birds (6); Aquarius — one who becomes a maker of tanks and ponds (7); "
        "Pisces — the kārakāṃśa-born shares in liberation, mukti-bhāk (8). "
        "General rule (8c-d): not inauspicious when well-aspected by benefics, "
        "not auspicious when viewed by malefics."
    ),
    language="Sanskrit",
    translation=None,
    claim_type=ClaimType.ASSOCIATION,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "sanskrit-single: one volunteer transcription; no second edition found "
        "for this chapter (the Miśra OCR does not carry it legibly). Anchors "
        "karakas.KARAKAMSA_PHALA. ONE HALF-VERSE LEFT UNASSIGNED: the first half "
        "of v.7 ('śaṅkhamuktāpravālādyair lābho bhavati niścitah' — certain gain "
        "from shell, pearl and coral) carries no sign name in this "
        "transcription, so it is NOT attributed to Aquarius or Capricorn; "
        "guessing would invent a pair. The results are the TEXT's words, not "
        "predictions: any rendering must show the verse, per the output rule "
        "(no destiny/medical/guaranteed-outcome claims). Pisces -> mukti is the "
        "one soteriological line in the block."
    ),
)

BPHS_84_DANA_CLAIM = SourceClaim(
    claim_id="BPHS_84_DANA",
    source_id="BPHS",
    locator=SourceLocator(
        book="Bṛhat-Pārāśara-Horā-Śāstra",
        chapter="84 (transcription) = 87 (Miśra), grahaśānti",
        verse="25 (transcription) = 22 (Miśra)",
        edition=(
            "sanskritdocuments par8190 (.itx) vs Chaukhamba, Śrī Sūreśa Miśra "
            "(OCR text)"
        ),
        translation="Miśra Hindi gloss, verse-by-verse",
    ),
    claim_text_or_summary=(
        "Dakṣiṇā (gift) prescribed per graha in graha order, nine items — "
        "'dhenuḥ śaṅkhas tathānaḍvān hema vāso hayaḥ kramāt | kṛṣṇā gaur "
        "āyasaṃ chāga etā ravyādidakṣiṇāḥ': Sun cow, Moon conch, Mars bull, "
        "Mercury gold, Jupiter cloth, Venus horse, Saturn black cow, Rāhu iron, "
        "Ketu goat."
    ),
    language="Sanskrit",
    translation=(
        "Miśra gloss (verbatim, first six): 'सूर्य के लिए गोदान, चन्द्र के लिए "
        "शंखदान, मंगल के लिए वृषभदान, बुध के लिए सुवर्णदान, गुरु के लिए वस्त्र दान, "
        "शुक्र के लिए घोड़ा दान, शनि के …' — Sun cow, Moon conch, Mars bull, "
        "Mercury gold, Jupiter cloth, Venus horse, Saturn …"
    ),
    claim_type=ClaimType.OBSERVANCE,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "sanskrit-verified (dual witness: sanskritdocuments transcription v.25 "
        "+ Chaukhamba/Miśra v.22 with a Hindi gloss). The gloss states the "
        "graha→gift mapping explicitly for the first six; the last three follow "
        "in the same one-item-per-graha order (Saturn black cow, Rāhu iron, "
        "Ketu goat) — the gloss text breaks off mid-Saturn in the OCR. NUMBERING "
        "VARIANCE only (84/25 vs 87/22). This is the dakṣiṇā of the graha-śānti "
        "rite, not a general charity doctrine: the app's `donations` rows may "
        "cite it only for that context."
    ),
)

BG_6_DHYANA_CLAIM = SourceClaim(
    claim_id="BG_6_DHYANA",
    source_id="BG",
    locator=SourceLocator(
        book="Bhagavad Gītā",
        chapter="6",
        verse="10-15",
        edition="shlokam.org chapter 6 (Devanagari + IAST + word-by-word)",
        translation="shlokam.org English, verse-by-verse",
    ),
    claim_text_or_summary=(
        "Dhyāna-yoga procedure: the yogī practises constantly in solitude, "
        "alone, with mind and body controlled, free of hope and possessiveness "
        "(10); establishes a firm seat in a clean place, neither too high nor "
        "too low, of cloth, skin and kuśa grass (11); sits there making the mind "
        "one-pointed, with mind and senses restrained, for self-purification "
        "(12); holds body, head and neck even and still, gaze fixed on the tip "
        "of the nose without looking around (13); serene, fearless, firm in the "
        "brahmacarya vow, with mind restrained and intent on Me (14); and so "
        "attains the peace of nirvāṇa abiding in Me (15)."
    ),
    language="Sanskrit",
    translation=(
        "shlokam 6.10: 'Let the YOGI try constantly to keep the mind steady, "
        "remaining in solitude, alone, with the mind and body controlled, free "
        "from hope and greed.' — 6.11: 'Having, in a clean spot, established a "
        "firm seat of his own, neither too high nor too low, made of a cloth, a "
        "skin and KUSHA-grass, one over the other.'"
    ),
    claim_type=ClaimType.PROCEDURE,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "translation-verified-single: one Devanagari witness (shlokam.org) with "
        "its own verse-by-verse English; no second Devanagari witness obtained "
        "(gitasupersite and vedabase pages did not expose comparable text in "
        "this fetch) — so NOT `sanskrit-verified`. Scope notes: 6.11 names "
        "āsana as the SEAT (deśa + seat height), which is why this claim anchors "
        "`dhyana`, not `asana`; posture-as-practice belongs to Yoga-sūtra 2.46. "
        "The block prescribes no count, no time of day, no deity and no "
        "initiation. Not a medical or mental-health instruction."
    ),
)

BG_17_DANA_CLAIM = SourceClaim(
    claim_id="BG_17_DANA",
    source_id="BG",
    locator=SourceLocator(
        book="Bhagavad Gītā",
        chapter="17",
        verse="20-22",
        edition="shlokam.org chapter 17 (Devanagari + IAST + word-by-word)",
        translation="shlokam.org English, verse-by-verse",
    ),
    claim_text_or_summary=(
        "Threefold classification of dāna: sāttvika — given because it ought to "
        "be given, to one who does not return the favour, in the right place, "
        "time and to a worthy person ('deśe kāle ca pātre ca tad dānaṃ sāttvikaṃ "
        "smṛtam', 20); rājasa — given for a return or with an eye on fruit, or "
        "grudgingly (21); tāmasa — given out of place and time, to unworthy "
        "persons, without respect or with contempt (22)."
    ),
    language="Sanskrit",
    translation=(
        "shlokam 17.20: 'That gift which is given for its own sake, to one who "
        "does not return the favour, at the right place and time and to a worthy "
        "person, is considered SATTWIC.' — 17.21: 'That gift which is given for "
        "the sake of return or with an eye to fruit, or grudgingly, is considered "
        "RAJASIC.' — 17.22: 'That gift which is given at the wrong place and "
        "time, to unworthy persons, without respect or with contempt, is declared "
        "TAMASIC.'"
    ),
    claim_type=ClaimType.OBSERVANCE,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "translation-verified-single: one Devanagari witness + its own English; "
        "no second Devanagari witness obtained this session. TEXT FIND: v.20 "
        "carries the phrase 'deśe kāle ca pātre ca' — the literal deśa-kāla-pātra "
        "that the project models as ROUTE CONTEXT, not as a claim field "
        "(audit item #16). This verse is therefore the textual basis for the "
        "context fields' existence, while still being a dāna prescription. "
        "It does not define what a 'worthy person' is — any eligibility scoring "
        "is application choice, not text."
    ),
)

BG_9_27_SEVA_CLAIM = SourceClaim(
    claim_id="BG_9_27_SEVA",
    source_id="BG",
    locator=SourceLocator(
        book="Bhagavad Gītā",
        chapter="9",
        verse="27 (with 12.13-14 as disposition)",
        edition="shlokam.org chapters 9 and 12 (Devanagari + IAST + word-by-word)",
        translation="shlokam.org English, verse-by-verse",
    ),
    claim_text_or_summary=(
        "Action as offering: 'yat karoṣi yad aśnāsi yaj juhoṣi dadāsi yat | yat "
        "tapasyasi kaunteya tat kuruṣva madarpaṇam' (9.27) — whatever you do, "
        "eat, offer, give or undertake as austerity, do it as an offering to Me. "
        "Supporting disposition (12.13-14): 'adveṣṭā sarva-bhūtānāṃ maitraḥ "
        "karuṇa eva ca' — without hatred toward any being, friendly and "
        "compassionate."
    ),
    language="Sanskrit",
    translation=(
        "shlokam 9.27: 'Whatever you do, whatever you eat, whatever you offer or "
        "give away, and whatever austerities you perform — do that, O son of "
        "Kuntī, as an offering to Me.'"
    ),
    claim_type=ClaimType.OBSERVANCE,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "translation-verified-single (one Devanagari witness + its English). "
        "SCOPE IS NARROWER THAN THE PARAMETER: the text prescribes offering all "
        "action, and 12.13-14 prescribes a disposition toward all beings; it "
        "does NOT use the word sevā, does not prescribe service to a guru or to "
        "a temple, and names no beneficiary, no duration and no count. Anchoring "
        "`seva` here is defensible only as 'action offered, not for oneself' — "
        "any 'volunteer service' framing is application, not text."
    ),
)

YS_2_46_ASANA_CLAIM = SourceClaim(
    claim_id="YS_2_46_ASANA",
    source_id="YOGASUTRA",
    locator=SourceLocator(
        book="Pātañjala Yoga-sūtra",
        chapter="2 (sādhana-pāda)",
        verse="46",
        edition=(
            "Devanagari 'sthira-sukham āsanam' as presented by mantra.tips and "
            "yoga-vidya.de; critical-edition reading quoted in Maas, "
            "'Sthirasukham Āsanam' (V&R, 2018)"
        ),
        translation="Maas (2018), reading 2.46–47 as one sentence; Iyengar / Satchidananda for the popular rendering",
    ),
    claim_text_or_summary=(
        "2.46 'sthirasukham āsanam'; 2.47 'prayatnaśaithilyānantasamāpattibhyām'; "
        "2.48 'tato dvandvānabhighātaḥ'. Read as one sentence with the bhāṣya's "
        "supplied verb: a steady-comfortable posture ARISES from the slackening "
        "of effort or from merging meditatively into infinity; from that, one is "
        "not overcome by the pairs of opposites. The bhāṣya lists seat-names "
        "(padmāsana, bhadrāsana, vīrāsana, svastikāsana, daṇḍāsana, sopāśraya, "
        "paryaṅkāsana and others)."
    ),
    language="Sanskrit",
    translation=(
        "Maas 2018 (critical text): 'A steady and comfortable posture (YS 2.46) "
        "[arises] from a slackening of effort or from merging meditatively into "
        "infinity (YS 2.47).' Popular rendering (Iyengar): 'Asana is perfect "
        "firmness of body, steadiness of intelligence and benevolence of spirit.'"
    ),
    claim_type=ClaimType.DOCTRINE,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "sanskrit-verified (dual witness, found in 5b-3): GRETIL TEI XML of the "
        "Pātañjalayogaśāstra (`sa_pataJjali-yogasUtra.xml`) vs the Devanagari "
        "presentations (mantra.tips, yoga-vidya.de) — identical wording. "
        "SCOPE (matters for the app): classical Yoga means the MEDITATIVE SEAT, "
        "not the modern postural repertoire — Maas shows 2.46-47 form one "
        "sentence and that the phrase is not a definition of posture practice in "
        "general. So `asana x S2` anchors 'a steady meditative seat', never 'do "
        "these 9 postures for this planet'. The app's per-graha asana "
        "assignments remain modern-compilation (S6)."
    ),
)

YS_2_49_PRANAYAMA_CLAIM = SourceClaim(
    claim_id="YS_2_49_PRANAYAMA",
    source_id="YOGASUTRA",
    locator=SourceLocator(
        book="Pātañjalayogaśāstra (Yoga-sūtra)",
        chapter="2 (sādhana-pāda)",
        verse="49-51",
        edition="GRETIL TEI XML (sa_pataJjali-yogasUtra.xml), IAST",
        translation="none consulted verbatim — read from the Sanskrit",
    ),
    claim_text_or_summary=(
        "2.49 'tasmin sati śvāsapraśvāsayor gativicchedaḥ prāṇāyāmaḥ' — once "
        "that [āsana] is achieved, prāṇāyāma is the cessation of the movement of "
        "inhalation and exhalation. 2.50 'bāhyābhyantarastambhavṛttir "
        "deśakālasaṃkhyābhiḥ paridṛṣṭo dīrghasūkṣmaḥ' — its three movements "
        "(outward, inward, held) are measured by place, time and count, and are "
        "long or subtle. 2.51 'bāhyābhyantaraviṣayākṣepī caturthaḥ' — the fourth "
        "goes beyond the objects of the outward and inward."
    ),
    language="Sanskrit",
    translation=None,
    claim_type=ClaimType.PROCEDURE,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "sanskrit-single: GRETIL TEI only — no second Devanagari witness for "
        "2.49-51 was obtainable this session (mantra.tips 404, sanskritdocuments "
        "406, GRETIL legacy paths 404). The wording above is transcribed from the "
        "GRETIL file itself. 2.50 gives the measurement basis (deśa, kāla, "
        "saṃkhyā) but prescribes NO ratio and NO per-planet assignment; the "
        "app's per-graha prāṇāyāma rows remain modern-compilation (S6). "
        "Not a medical or breathing-disorder instruction."
    ),
)

YS_2_44_SVADHYAYA_CLAIM = SourceClaim(
    claim_id="YS_2_44_SVADHYAYA",
    source_id="YOGASUTRA",
    locator=SourceLocator(
        book="Pātañjalayogaśāstra (Yoga-sūtra)",
        chapter="2 (sādhana-pāda)",
        verse="44 (within niyama 2.43-45)",
        edition="GRETIL TEI XML (sa_pataJjali-yogasUtra.xml), IAST",
        translation="none consulted verbatim — read from the Sanskrit",
    ),
    claim_text_or_summary=(
        "2.44 'svādhyāyād iṣṭadevatāsaṃprayogaḥ' — from svādhyāya [comes] "
        "contact/communion with one's iṣṭa-devatā. Sūtra context: 2.43 "
        "'kāyendriyasiddhir aśuddhikṣayāt tapasaḥ' (tapas → perfection of body "
        "and senses through the destruction of impurity); 2.45 "
        "'samādhisiddhir īśvarapraṇidhānāt' (īśvara-praṇidhāna → perfection of "
        "samādhi)."
    ),
    language="Sanskrit",
    translation=None,
    claim_type=ClaimType.OBSERVANCE,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "sanskrit-single (GRETIL TEI only). Anchors `svadhyaya` at S2: study/"
        "recitation as a niyama whose stated fruit is communion with one's "
        "iṣṭa-devatā. IMPORTANT FOR ITEM #19: this is the classical *use of the "
        "term* iṣṭa-devatā — but the sūtra says the deity is reached THROUGH "
        "svādhyāya; it gives no method for determining WHICH deity. So it "
        "confirms the concept is classical while leaving the 12th-from-"
        "kārakāṃśa derivation a paddhati convention (deity.py keeps ishta refs "
        "at RECEPTION)."
    ),
)

YAJ_3_313_NIYAMAS_CLAIM = SourceClaim(
    claim_id="YAJ_3_313_NIYAMAS",
    source_id="YAJNAVALKYA",
    locator=SourceLocator(
        book="Yājñavalkyasmṛti",
        chapter="3",
        verse="313",
        edition="GRETIL TEI XML (sa_yAjJavalkyasmRti.xml), xml:id YajñS_3.313",
        translation="none consulted verbatim — read from the Sanskrit",
    ),
    claim_text_or_summary=(
        "'snānaṃ maunopavāsejyā svādhyāyopasthanigrāhāḥ | niyamā guruśuśrūṣā "
        "śaucākrodhāpramādatā ||' — the niyamas are: snāna (bathing), mauna "
        "(silence), upavāsa (fasting), ijyā (worship), svādhyāya (study), "
        "upastha-nigraha (sexual restraint), guruśuśrūṣā (service to the guru), "
        "śauca (purity), akrodha (freedom from anger), apramāda "
        "(non-carelessness)."
    ),
    language="Sanskrit",
    translation=None,
    claim_type=ClaimType.OBSERVANCE,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "sanskrit-single (GRETIL TEI only). ONE VERSE, FIVE PARAMETERS: it "
        "classifies snāna, upavāsa, ijyā (=pūjā), svādhyāya and guruśuśrūṣā "
        "(=seva) as niyamas, so it anchors five cells. SCOPE: it is a "
        "CLASSIFICATION — it says these are niyamas; it prescribes no method, no "
        "count, no time, no deity, and no guru-lineage requirement (guruśuśrūṣā "
        "is service to one's own teacher, not initiation). Note that `seva` here "
        "is specifically service to the guru — narrower than BG_9_27_SEVA's "
        "'all action as offering'."
    ),
)

MANU_11_212_UPAVASA_CLAIM = SourceClaim(
    claim_id="MANU_11_212_UPAVASA",
    source_id="MANU",
    locator=SourceLocator(
        book="Manusmṛti",
        chapter="11",
        verse="212 (Olivelle: 11.211)",
        edition="GRETIL TEI XML (sa_manusmRti.xml), xml:id Manu_11.212",
        translation="none consulted verbatim — read from the Sanskrit",
    ),
    claim_text_or_summary=(
        "'gomūtraṃ gomayaṃ kṣīraṃ dadhi sarpiḥ kuśodakam | ekarātropavāśaś ca "
        "kṛcchraṃ sāṃtapanaṃ smṛtam ||' — the sāṃtapana kṛcchra consists of "
        "cow-urine, cow-dung, milk, curd, ghee and kuśa-water, together with a "
        "one-night fast (ekarātra-upavāsa)."
    ),
    language="Sanskrit",
    translation=None,
    claim_type=ClaimType.PROCEDURE,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "sanskrit-single (GRETIL TEI only). Anchors upavāsa in its PRĀYAŚCITTA "
        "sense (a one-night fast inside a penance), and prayashchitta at S2. "
        "SAFETY/SAFETY-SCOPE: the verse prescribes ingesting cow-urine and "
        "cow-dung as part of a penance. This is recorded as textual evidence "
        "only — it must NOT be rendered as an instruction, and any user-facing "
        "text must carry the citation plus an explicit not-for-practice note. "
        "It is not a devotional vrata and not a health measure."
    ),
)

MANU_2_189_VRATA_CLAIM = SourceClaim(
    claim_id="MANU_2_189_VRATA",
    source_id="MANU",
    locator=SourceLocator(
        book="Manusmṛti",
        chapter="2",
        verse="189",
        edition="GRETIL TEI XML (sa_manusmRti.xml), xml:id Manu_2.189",
        translation="none consulted verbatim — read from the Sanskrit",
    ),
    claim_text_or_summary=(
        "'vratavad devadaivatye pitrye karmaṇy atha ṛṣivat | kāmam abhyarthito "
        "'śnīyād vratam asya na lupyate ||' — when invited, one may eat as one "
        "wishes at a rite for the gods or for the ancestors, as at a ṛṣi-rite; "
        "one's vow is not thereby broken."
    ),
    language="Sanskrit",
    translation=None,
    claim_type=ClaimType.PROCEDURE,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "sanskrit-single (GRETIL TEI only). Anchors `vrata` at S2 — but strictly "
        "as a rule ABOUT vows (the exemption when invited to a deva/pitṛ rite), "
        "not a prescription to undertake one and not a list of vow-types. No "
        "deity, duration, day or count is given. An Ekādaśī-style vrata cannot "
        "be cited to this verse; that material is purāṇic and still "
        "blocked-witness."
    ),
)

AGNI_109_TIRTHA_CLAIM = SourceClaim(
    claim_id="AGNI_109_TIRTHA",
    source_id="AGNI",
    locator=SourceLocator(
        book="Agni Purāṇa",
        chapter="109 (tīrthamāhātmya)",
        verse="1-11",
        edition="GRETIL TEI XML (sa_agnipurANa.xml) — AP_109.001ab … AP_109.011ab",
        translation="none consulted verbatim — read from the Sanskrit",
    ),
    claim_text_or_summary=(
        "'māhātmyaṃ sarvatīrthānāṃ vakṣye yad bhaktimuktidam' (109.1) — the "
        "greatness of all tīrthas, which gives devotion and liberation. The "
        "pilgrim's qualifications (109.2-3): hands, feet and mind well "
        "restrained; knowledge, austerity and renown; free of accepting gifts, "
        "light in food, senses controlled, sinless — such a tīrthayātrī obtains "
        "the fruit of all sacrifices. Reproach (109.3cd-4ab): not fasting three "
        "nights, not visiting tīrthas, not giving gold and cows — that is what "
        "makes one poor. Puṣkara is named the supreme tīrtha (109.5), with the "
        "fruit of the aśvamedha and brahma-loka for those who bathe there "
        "(109.6-7), followed by a list of tīrthas (109.9-11)."
    ),
    language="Sanskrit",
    translation=None,
    claim_type=ClaimType.OBSERVANCE,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "sanskrit-single (GRETIL TEI only). Anchors `tirtha` at S2 — the first "
        "pilgrimage cell; tīrtha does not occur in dharmaśāstra in the "
        "pilgrimage sense (Manu 4× ford-only, Yājñavalkya 0×), which is why this "
        "had to come from a purāṇa. SCOPE: the chapter states qualifications, "
        "fruits and a tīrtha list; it prescribes no itinerary, no duration and "
        "no travel rule. The three-night fast in 109.3cd is recorded here as a "
        "pilgrimage qualification, NOT registered as a separate upavāsa claim."
    ),
)

GARUDA_1_68_RATNA_CLAIM = SourceClaim(
    claim_id="GARUDA_1_68_RATNA",
    source_id="GARUDA",
    locator=SourceLocator(
        book="Garuḍa Purāṇa, pūrva-khaṇḍa (ācāra-kāṇḍa)",
        chapter="68 (ratna-tadviśeṣa-vajra-parīkṣaṇa)",
        verse="49-52",
        edition="GRETIL TEI XML (sa_garuDapurANa.xml) — GarP_1,68.49-52",
        translation="none consulted verbatim — read from the Sanskrit",
    ),
    claim_text_or_summary=(
        "Diamond-examination block, closing the chapter: a diamond is scratched "
        "by diamonds only, not by anything else (68.49); pearls and other gems, "
        "when bound, do not let their light go upward, and the light is "
        "obstructed at the sides (68.50); and — the operative line for the "
        "remedy domain — 'yady api viśīrṇakoṭiḥ sabindurekhānvito vivarṇo vā | "
        "tad api dhanadhānyaputrān karoti sendrāyudho vajraḥ' (68.51): even a "
        "diamond with a broken tip, flaws/lines or discoloured still makes "
        "wealth, grain and sons; its wearer enjoys the whole circle of "
        "neighbouring kings (68.52)."
    ),
    language="Sanskrit",
    translation=None,
    claim_type=ClaimType.ASSOCIATION,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "sanskrit-single (GRETIL TEI only). Anchors `ratna` at S2 with the "
        "chapter the purāṇa itself titles ratna/vajra-parīkṣā. SCOPE — this is "
        "important: the text gives GEM QUALITIES and a stated FRUIT of the "
        "diamond; it does NOT assign gems to planets, and it never says 'wear X "
        "for Śani'. The app's planet→gemstone rows therefore stay "
        "classical-remedial/modern as before; this claim may be cited only as "
        "'the purāṇa on gems says a flawed diamond still yields wealth, grain "
        "and sons'. Claims of guaranteed outcome are exactly what the output "
        "rules forbid — the verse is recorded, not promised."
    ),
)

HYP_3_6_9_MUDRAS_CLAIM = SourceClaim(
    claim_id="HYP_3_6_9_MUDRAS",
    source_id="HYP",
    locator=SourceLocator(
        book="Haṭhayogapradīpikā",
        chapter="3 (tṛtīyopadeśa — mudrā)",
        verse="6-9",
        edition="GRETIL TEI XML (sa_svAtmArAma-haThayogapradIpikA.xml), HYP_3.6-3.9",
        translation="none consulted verbatim — read from the Sanskrit",
    ),
    claim_text_or_summary=(
        "'mahāmudrā mahābandho mahāvedhaś ca khecarī | uḍḍīyānaṃ mūlabandhaś "
        "ca bandho jālandharābhidhaḥ || karaṇī viparītākhyā vajrolī "
        "śakti-cālanam | idaṃ hi mudrā-daśakaṃ jarā-maraṇa-nāśanam ||' — the "
        "ten mudrās are mahāmudrā, mahābandha, mahāvedha, khecarī, uḍḍīyāna, "
        "mūlabandha, jālandhara-bandha, viparītakaraṇī, vajrolī and "
        "śakti-cālana, called the mudrā-daśaka and 'destruction of old age and "
        "death'. 3.8-9: taught by Ādinātha, giving the eight siddhis; 'guarded "
        "with effort like a jewel-box, never to be told to anyone'."
    ),
    language="Sanskrit",
    translation=None,
    claim_type=ClaimType.PROCEDURE,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "sanskrit-single (GRETIL TEI only). Anchors `mudra` at S6. SCOPE, and "
        "it matters: every one of the ten is a WHOLE-BODY lock or seal "
        "(mahāmudrā, the three bandhas, khecarī, viparītakaraṇī, vajrolī) — NOT "
        "a finger gesture. The app's planet→finger-seal rows (see "
        "graha_reference._MUDRA_SOURCE) therefore cannot be cited to this verse; "
        "hand-mudrā (aṅguli-mudrā) belongs to pūjā/āgama paddhati and stays "
        "unanchored. The 'jarā-maraṇa-nāśanam' and 'aṣṭaiśvarya' lines are "
        "stated fruits, recorded as text, never rendered as promises. 3.9 is a "
        "transmission restriction, see CLAIM_ADHIKARA."
    ),
)

GHERANDA_3_MUDRAS_CLAIM = SourceClaim(
    claim_id="GHERANDA_3_MUDRAS",
    source_id="GHERANDA",
    locator=SourceLocator(
        book="Gheraṇḍasaṃhitā",
        chapter="3 (mudrā-paṭala)",
        verse="3.1-3.5 (catalogue); 3.94-3.96 (transmission rule)",
        edition="GRETIL TEI XML (sa_gheraNDasaMhitA.xml), xml:id GhS_3.1-3.5, 3.94-3.96",
        translation="none consulted verbatim — read from the Sanskrit",
    ),
    claim_text_or_summary=(
        "'mahāmudrā nabhomudrā uḍḍīyānaṃ jalaṃdharam | mūlabandhaṃ mahābandhaṃ "
        "mahāvedhaś ca khecarī || viparītakaraṇī yonir vajrolī śakticālanī | "
        "taḍāgī māṇḍukī mudrā śāṃbhavī pañcadhāraṇā || aśvinī pāśinī kākī "
        "mātaṅgī ca bhujaṃginī | pañcaviṃśatimudrāś ca siddhidā iha yoginām ||' "
        "— the mudrā-paṭala: twenty-five mudrās, 'givers of siddhi'. 3.4: "
        "'known, all siddhi arises'. 3.5: 'to be guarded with effort, not to be "
        "given to anyone at random'. Closing 3.94-3.96: not for the deceitful "
        "or the faithless, not for just anyone, but for the straightforward, "
        "the calm-minded and the guru-devoted."
    ),
    language="Sanskrit",
    translation=None,
    claim_type=ClaimType.PROCEDURE,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "sanskrit-single (GRETIL TEI only). Anchors `mudra` at S6 as a second, "
        "INDEPENDENT witness alongside HYP — and it disagrees on the count: "
        "twenty-five here, ten in HYP 3.6-7. Both are recorded and the "
        "disagreement is left standing (a school/text variant, not an error to "
        "resolve). The list totals 21 names over 3.1-3.3, reaching 25 only if "
        "`pañcadhāraṇā` counts as the five dhāraṇās it names later in the same "
        "chapter — recorded as an arithmetic observation about the transcription, "
        "not as an emendation. SCOPE: again whole-body seals and locks, not "
        "finger gestures; see HYP_3_6_9_MUDRAS. The stated fruits (sarvavyādhi-"
        "vināśana, 'no death, no old age') are text, not promises. 3.95-3.96 is "
        "the only explicit adhikāra statement found in either text, see "
        "CLAIM_ADHIKARA."
    ),
)

HYP_1_19_36_ASANA_CLAIM = SourceClaim(
    claim_id="HYP_1_19_36_ASANA",
    source_id="HYP",
    locator=SourceLocator(
        book="Haṭhayogapradīpikā",
        chapter="1 (prathamopadeśa — āsana)",
        verse="19, 35-36, 40",
        edition="GRETIL TEI XML (sa_svAtmArAma-haThayogapradIpikA.xml), HYP_1.19, 1.35-1.36, 1.40",
        translation="none consulted verbatim — read from the Sanskrit",
    ),
    claim_text_or_summary=(
        "1.19: 'haṭhasya prathamāṅgatvād āsanaṃ pūrvam ucyate | kuryāt tad "
        "āsanaṃ sthairyam ārogyaṃ cāṅga-lāghavam ||' — āsana is taught first "
        "because it is the first limb of haṭha; it yields steadiness, health and "
        "lightness of limb. 1.35-36: 'caturaśīty āsanāni śivena kathitāni ca | "
        "tebhyaś catuṣkam ādāya sārabhūtaṃ bravīmy aham || siddhaṃ padmaṃ tathā "
        "siṃhaṃ bhadraṃ ...' — eighty-four āsanas taught by Śiva, of which four "
        "are the essence: siddha, padma, siṃha, bhadra. 1.40: siddhāsana is to "
        "the āsanas what mitāhāra is to the yamas."
    ),
    language="Sanskrit",
    translation=None,
    claim_type=ClaimType.PROCEDURE,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "sanskrit-single (GRETIL TEI only). Anchors `asana` at S6 alongside the "
        "S2 Yoga-sūtra cell, and the two answer different questions: YS 2.46 "
        "DEFINES āsana ('sthira-sukham'), HYP gives the limb's place in haṭha, "
        "its fruit and the traditional count. SCOPE: no posture is described as "
        "a remedy for a graha, and no duration, count or sequence is prescribed "
        "beyond 1.41-42 (siddhāsana for twelve years) — which is recorded in the "
        "verse range, not turned into a user instruction. The 'eighty-four' here "
        "is a total, whereas Gheraṇḍa 2.1 gives eighty-four LAKH; read together "
        "they are compatible (84 lakh ⊃ 84 distinguished ⊃ 32 taught), so this is "
        "not registered as a conflict."
    ),
)

GHERANDA_2_1_6_ASANA_CLAIM = SourceClaim(
    claim_id="GHERANDA_2_1_6_ASANA",
    source_id="GHERANDA",
    locator=SourceLocator(
        book="Gheraṇḍasaṃhitā",
        chapter="2 (āsana)",
        verse="2.1-2.6",
        edition="GRETIL TEI XML (sa_gheraNDasaMhitA.xml), xml:id GhS_2.1-2.6",
        translation="none consulted verbatim — read from the Sanskrit",
    ),
    claim_text_or_summary=(
        "'āsanāni samastāni yāvanto jīvajantavaḥ | caturaśīti-lakṣāṇi śivena "
        "kathitaṃ purā ||' — as many āsanas as there are living beings, "
        "eighty-four lakh, taught by Śiva of old. Of these eighty-four are "
        "distinguished (2.2), and thirty-two are taught here in the mortal world "
        "(2.2-2.6): siddha, padma, bhadra, mukta, vajra, svastika, siṃha, gomukha, "
        "vīra, dhanur, mṛta, gupta, mātsya, matsyendra, gorakṣa, paścimottāna, "
        "utkaṭa, saṃkaṭa, mayūra, kukkuṭa, kūrma, uttānakūrma, uttānamaṇḍuka, "
        "vṛkṣa, maṇḍūka, garuḍa, vṛṣa, śalabha, makara, uṣṭra, bhujaṃga, yogāsana "
        "— 'thirty-two āsanas in the mortal world, givers of siddhi'."
    ),
    language="Sanskrit",
    translation=None,
    claim_type=ClaimType.PROCEDURE,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "sanskrit-single (GRETIL TEI only). Second, independent S6 witness for "
        "`asana`; the two haṭha texts agree on the number that matters (84 at the "
        "distinguished tier, 32 taught) while Gheraṇḍa adds the 84-lakh frame from "
        "2.1. The 32-name list is transcribed from 2.3-2.6 and totals 32 as "
        "claimed — no defect. `uṣṭra` appears as 'coṣṭra' at 2.6 in this e-text "
        "(sandhi/typographic); the normalised seg gives 'uṣṭra', so the reading is "
        "recoverable from the same file. SCOPE: the list is a catalogue of postures "
        "with their stated fruits; no graha, no remedy assignment, no promise."
    ),
)

# ---------------------------------------------------------------------------
# Claims — Mahāmṛtyuñjaya mantra (audit item #10, 2026-10-23)
# ---------------------------------------------------------------------------

RV_7_59_12_CLAIM = SourceClaim(
    claim_id="RV_7_59_12",
    source_id="RV",
    locator=SourceLocator(
        book="Ṛgveda",
        chapter="7.59",
        verse="12",
        translation="Jamison-Brereton (Oxford, 2014); Griffith (SBE, 1897)",
    ),
    claim_text_or_summary=(
        "Mantra (Sanskrit, unaccented saṃhitāpāṭha): tryambakaṃ yajāmahe "
        "sugandhim puṣṭivardhanam | urvārukam iva bandhanān mṛtyor mukṣīya "
        "māmṛtāt ||"
    ),
    language="Sanskrit",
    translation=(
        "Jamison-Brereton: 'We sacrifice to Tryambaka the fragrant, "
        "increaser of prosperity. Like a cucumber from its stem, might I "
        "be freed from death, not from deathlessness.'"
    ),
    claim_type=ClaimType.DOCTRINE,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "Sanskrit-verified: dual śākhā witness of the shared span — ṚV "
        "7.59.12 (GRETIL, Sākala, word-for-word: tryambakaṃ yajāmahe "
        "sugandhim puṣṭivardhanam | urvārukam iva bandhanān mṛtyor mukṣīya "
        "māmṛtāt) and VS 3.60 first half (vedapath.app, Mādhyandina, "
        "accented Devanagari; padapatha: tryambakam | yajāmahe | "
        "sugandhim | puṣṭi-vardhanam | urvārukam-iva | bandhanāt | "
        "mṛtyoḥ | mukṣīya | mā | amṛtāt). The shared span is "
        "word-for-word identical; no substantive variance. Śākhā-variant "
        "scope note (data, not conflict): the VS 3.60 witness carries the "
        "mantra as the FIRST HALF of a two-part yajuṣ — a second half "
        "follows (sugandhiṃ pativedanam | urvārukam iva bandhanād ito "
        "mukṣīya māmutaḥ) which the ṚV witness does not have; the "
        "chanting tradition uses the full two-part form. TS 1.8.6.i "
        "parallel referenced by the tradition; TS text NOT separately "
        "verified here (TITUS-locked) — do not cite TS at verse level "
        "until separately audited. Sāyaṇa metadata (wisdomlib RV 7.59.12 "
        "page, verbatim): ṛṣi vasiṣṭha, devatā rudraḥ, chandas anuṣṭup; "
        "Sāyaṇa gloss keeps Tryambaka = triocular Rudra "
        "AND an interpretive triple-deity (Brahma-Visnu-Rudra) reading — "
        "commentary-level data, never promotive. Independent English "
        "translations captured verbatim: Jamison-Brereton 2014 (see "
        "translation field) + Griffith 1897 (SBE 32): 'We sacrifice to "
        "Tryambaka, the sweet-scented, wealth-increasing (Rudra). May I "
        "be detached from death, like a gourd from its stem, but not "
        "from the immortal.' Scope (Jamison-Brereton summary, scholarly "
        "data): ṚV 7.59 is a composite sūkta attributed to Vasiṣṭha "
        "Maitrāvaruṇi; last four verses incl. this one are late additions "
        "referencing the Sākamedha rite, which ends with an oblation to "
        "Rudra Tryambaka. Engine relevance: this is the mantra "
        "practice-parameter anchor cell — the 'Mahamrityunjaya' mantra "
        "listed in remedies.py (Rahu mantras; graha-śānti chanting "
        "tradition) grounds HERE at S1; verse says nothing about "
        "graha-śānti specifically (that linkage is tradition-level, not "
        "verse-level)."
    ),
)

# ---------------------------------------------------------------------------
# Claims — BG 7.20 / 7.22 (four-part-audited 2026-10-23, Phase 2)
# ---------------------------------------------------------------------------


SBH_2_3_10_CLAIM = SourceClaim(
    claim_id="SBH_2_3_10",
    source_id="SBH",
    locator=SourceLocator(
        book="Śrīmad-Bhāgavatam",
        chapter="2.3",
        verse="10",
        translation="Tagare, AITM Vol. 7 (Motilal 1976; base: Venkateswar Press w/ Śrīdhara)",
    ),
    claim_text_or_summary=(
        "akāmaḥ sarva-kāmo vā mokṣa-kāma udāra-dhīḥ | tīvreṇa bhakti-yogena "
        "yajeta puruṣaṁ param"
    ),
    language="Sanskrit",
    translation=(
        "He who wishes to have no desire at all, or aspiring after all kinds "
        "of enjoyments or longing to have Liberation due to the exaltedness "
        "of his intelligence, should intensely propitiate, by the path of "
        "devotion, the Perfect Man beyond limitations. (Tagare)"
    ),
    claim_type=ClaimType.DOCTRINE,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "Sanskrit-verified: Devanagari byte-identical across vedabase.io / "
        "gitabase.com / vedabase.cc / vedapath.app. Translation-verified-"
        "independent vs the favoured lineage (Tagare, AITM Vol. 7; the "
        "citation base sits outside the engine's favoured lineages; Gaudiya "
        "Book-10 lineage NOT independent). Prescriptive verse-level anchor: "
        "all three desire-classes (akāma | sarva-kāma | mokṣa-kāma, "
        "enumerated natively in the verse) should worship the Supreme → "
        "permission_status resolved-prescriptive. The verse text says "
        "nothing against demigods (vv. 2–9 are the desire→deity catalog; "
        "v. 9 already folds in the exception clause to the Supreme Man)."
    ),
)

SBH_2_3_10_PURPORT_CLAIM = SourceClaim(
    claim_id="SBH_2_3_10_PURPORT",
    source_id="SBH",
    locator=SourceLocator(
        book="Śrīmad-Bhāgavatam",
        chapter="2.3",
        verse="10 (purport)",
        translation="favoured lineage (vedabase / vanisource)",
    ),
    claim_text_or_summary=(
        "'Demigods grant nothing without sanction of the Supreme' — the "
        "sanction rule lives in the favoured lineage's commentary (purport) "
        "on 2.3.10, NOT in the verse text."
    ),
    claim_type=ClaimType.DOCTRINE,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "Commentary-level (S6, never strata-promotive — audit item #4 "
        "verdict 2). Demoted from verse-level on 2026-10-23; see "
        "CONF_SANCTION_VS_TEXT."
    ),
)

SBH_2_3_11_CLAIM = SourceClaim(
    claim_id="SBH_2_3_11",
    source_id="SBH",
    locator=SourceLocator(
        book="Śrīmad-Bhāgavatam",
        chapter="2.3",
        verse="11",
        translation="Tagare, AITM Vol. 7 (Motilal 1976)",
    ),
    claim_text_or_summary=(
        "etāvān eva yajatām iha niḥśreyasodayaḥ | bhagavaty acalo bhāvo yad "
        "bhāgavata-saṅgataḥ"
    ),
    language="Sanskrit",
    translation=(
        "The attainment of the highest good is this much, in the case of the "
        "worshippers (of Indra etc.) in this world, but it is in the "
        "association of the devotees of the Supreme Lord that unswerving "
        "devotion unto the Lord is generated (that leads to Final "
        "Beatitude). (Tagare)"
    ),
    claim_type=ClaimType.DOCTRINE,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "Sanskrit-verified (see SBH_2_3_10 witness set); translation-"
        "verified-independent (two converging lineages). Verse-level "
        "conditional-attainment anchor: niḥśreyasodayaḥ for every "
        "worshippers-class (explicitly including the vv. 2–9 demigod "
        "worshippers) arises only via bhāgavata-saṅgat."
    ),
)

# ---------------------------------------------------------------------------
# Claims — ŚB 2.3.2–9 desire→deity catalog (audit item #9, 2026-10-23)
# ---------------------------------------------------------------------------

SBH_2_3_2_9_CLAIM = SourceClaim(
    claim_id="SBH_2_3_2_9",
    source_id="SBH",
    locator=SourceLocator(
        book="Śrīmad-Bhāgavatam",
        chapter="2.3",
        verse="2-9",
        translation="Tagare, AITM Vol. 7 (Motilal 1976)",
    ),
    claim_text_or_summary=(
        "Desire→deity catalog (prescriptive, verse-level): "
        "2.3.2: brahma-varcasa→Brahmā (brahmaṇaḥ patim; Bṛhaspati gloss); "
        "indriya-kāma→Indra; prajā-kāma→Prajāpatis; "
        "2.3.3: śrī-kāma→Māyā (Durgā); "
        "tejas-kāma→fire (vibhāvasu); vasu-kāma→Vasus; vīrya-kāma→Rudras; "
        "2.3.4: annādya-kāma→Aditi; svarga-kāma→Aditi's sons (12 Ādityas); "
        "rājya-kāma→Viśvedevas; viśām-saṃsādhaka (popularity)→Sādhyas; "
        "2.3.5: āyuṣ-kāma→Aśvins; puṣṭi-kāma→Ilā (earth); "
        "pratiṣṭhā-kāma→(Sky and) Earth (rodasī lokamātarau); "
        "2.3.6: rūpābhi-kāma→Gandharvas; strī-kāma→Apsaras Urvaśī; "
        "ādhipatya-kāma→Parameṣṭhin (Brahmā); "
        "2.3.7: yaśas-kāma→Yajña (Viṣṇu); "
        "kośa-kāma→Pracetas (both lineages gloss: Varuṇa); "
        "vidyā-kāma→Giriśa (Śiva); dāmpatya-artha→Umā (satīm); "
        "2.3.8: dharma-ārtha→Uttamaśloka (Viṣṇu), tantuḥ tanvan (race "
        "continuity)→pitṛs, rakṣā-kāma→Punyajana (Yakṣas), "
        "ojas-kāma→Maruts; 2.3.9: (manu-)rājya-kāma→Manus, "
        "abhi-caraṇa/vijaya-kāma→Nirṛti (BBT gloss: the demons), "
        "kāma-kāma→Soma (the moon); 2.3.9 close: akāmaḥ→Puruṣaṃ Param "
        "(verse-level link into SBH_2_3_10)."
    ),
    language="Sanskrit",
    translation=None,
    claim_type=ClaimType.DOCTRINE,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "Sanskrit-verified: dual Devanagari witness vedabase.io vs "
        "vedabase.cc for the whole block; differences orthographic-only "
        "(visarga ः vs :; ॥ न ॥ vs ॥न॥ verse-number spacing; vasūn+rudrān "
        "boundary/conjunct rendering; Nirṛti cluster-order निऋर्तिं vs "
        "निरृतिं; vedabase.cc drops the ृ vowel sign at 2.3.8 पितृन् — "
        "corroborated by both translations and vedabase.io). Verse-number "
        "agreement Tagare↔BBT vv 2–9 confirmed (BBT site merges vv 2–7 "
        "into one page for a shared purport; the Devanagari carries "
        "individual numbers). Translation-class divergences recorded, "
        "scholarly data not conflicts: brahma-varcasa = 'glory of Vedic "
        "studies' (Tagare) vs 'impersonal brahmajyoti effulgence' (BBT); "
        "indriya-kāma = 'power/skill of sense-organs' (Tagare) vs "
        "'powerful sex' (BBT); BBT 2.3.8 paraphrases dharma-ārtha as "
        "'spiritual advancement' while Tagare keeps literal 'for the sake "
        "of righteousness' — the one mapping set converges. Standing "
        "correction RESOLVED (item #5 Corrections): 'Praceta/Varuṇa = "
        "translation-variant pair' — the TEXT reads kośa-kāmaḥ pracetam; "
        "Varuṇa is a translation-level identification (both lineages "
        "agree), never to be cited as verse text. Prescriptive status "
        "scope: one desire→one deity assignment per pair; the akāma "
        "exception (worship of the Supreme) is 2.3.9's close linking into "
        "2.3.10 (audited, SBH_2_3_10)."
    ),
)

BG_7_20_CLAIM = SourceClaim(
    claim_id="BG_7_20",
    source_id="BG",
    locator=SourceLocator(
        book="Bhagavad Gita",
        chapter="7",
        verse="20",
        edition="vedabase.io; shlokam.org; bhagavadgita.com",
    ),
    claim_text_or_summary=(
        "kāmais tais tair hṛta-jñānāḥ prapadyante 'nya-devatāḥ | taṁ taṁ "
        "niyamam āsthāya prakṛtyā niyatāḥ svayā"
    ),
    language="Sanskrit",
    translation=(
        "Those whose wisdom has been looted away by this or that desire, go "
        "to other gods, following this or that rite, led by their own "
        "nature. (Swami Sivananda) — Favored lineage: 'Those whose "
        "intelligence has been stolen by material desires surrender unto "
        "demigods and follow the particular rules and regulations of "
        "worship according to their own natures.'"
    ),
    claim_type=ClaimType.DOCTRINE,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "Translation-verified-independent. Four-part audit completed "
        "2026-10-23; i.e. dual Devanagari witness: vedabase.io + "
        "shlokam.org (Advaita lineage) + bhagavadgita.com — identical "
        "verse text. Descriptive verse only (the hṛta-jñāna class); it "
        "makes NO statement about the validity of demigod worship itself — "
        "any such evaluative claim must be sourced to commentary, never to "
        "this verse."
    ),
)

BG_7_22_CLAIM = SourceClaim(
    claim_id="BG_7_22",
    source_id="BG",
    locator=SourceLocator(
        book="Bhagavad Gita",
        chapter="7",
        verse="22",
        edition="vedabase.io; shlokam.org; bhagavadgita.com (dual witness confirmed)",
    ),
    claim_text_or_summary=(
        "sa tayā śraddhayā yuktas tasyārādhanam īhate | labhate ca tataḥ "
        "kāmān mayaiva vihitān hi tān"
    ),
    language="Sanskrit",
    translation=(
        "'Endued with that faith, he engages in the worship of that DEVATA "
        "and from it he obtains his desire-fulfilments; all these being "
        "ordained, indeed, by Me (alone).' (Swami Sivananda) — Favored "
        "lineage: 'Endowed with such a faith, he endeavors to worship a "
        "particular demigod and obtains his desires. But in actuality "
        "these benefits are bestowed by Me alone.'"
    ),
    claim_type=ClaimType.DOCTRINE,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "Translation-verified-independent. Four-part audit completed "
        "2026-10-23; i.e. dual Devanagari witness: vedabase.io + "
        "shlokam.org + bhagavadgita.com + gitabhashya.com — identical "
        "verse text. S2 grant-allocation re-anchor (audit item #4 "
        "verdict 3): the fruit accrues by (the Supreme) alone. Scope "
        "discipline: the verse text states only WHERE the fruit comes "
        "from; the 'cannot award benedictions without permission of the "
        "Supreme Lord' phrasing is purport/commentary (demote any such "
        "claim to commentary level, never cite verse-level). Śrīdhara "
        "Swāmi: 'All forms are forms of the One Supreme; their worship "
        "is the worship of the Supreme; the giver of all rewards is the "
        "Supreme.'"
    ),
)


# ---------------------------------------------------------------------------
# Claims — Matsya Purāṇa 93.13-16 (audit item #33): graha → Adhidevatā
# ---------------------------------------------------------------------------

MATSYA_93_13_ADHIDEVATA_SUN_CLAIM = SourceClaim(
    claim_id="MATSYA_93_13_ADHIDEVATA_SUN",
    source_id="MATSYA",
    locator=SourceLocator(
        book="Matsya Purāṇa",
        chapter="93",
        verse="13",
        edition="GRETIL TEI XML (Michio Yano transcription): sa_matsyapurANa1-176.xml",
        translation="none consulted — read from Sanskrit",
    ),
    claim_text_or_summary=(
        "Matsya Purāṇa 93.13: 'bhāskarasyeśvaraṃ vidyād' — for the Sun "
        "(bhāskara), know Īśvara (Śiva) as the Adhidevatā. "
        "Sanskrit: bhāskarasyeśvaraṃ vidyād umāṃ ca śaśinastathā "
        "skandamaṅgārakasyāpi budhasya ca tathā harim //"
    ),
    language="Sanskrit",
    translation=None,
    claim_type=ClaimType.ASSOCIATION,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "sanskrit-single (single GRETIL witness, no second transcription "
        "available). graha_link_status = direct: the verse explicitly names "
        "bhāskara (Sun) → Īśvara (Śiva). Matsya Purāṇa 93.13."
    ),
)

MATSYA_93_13_ADHIDEVATA_MOON_CLAIM = SourceClaim(
    claim_id="MATSYA_93_13_ADHIDEVATA_MOON",
    source_id="MATSYA",
    locator=SourceLocator(
        book="Matsya Purāṇa",
        chapter="93",
        verse="13",
        edition="GRETIL TEI XML (Michio Yano transcription): sa_matsyapurANa1-176.xml",
        translation="none consulted — read from Sanskrit",
    ),
    claim_text_or_summary=(
        "Matsya Purāṇa 93.13: 'umāṃ ca śaśinaḥ' — for the Moon (śaśin), "
        "Umā as the Adhidevatā. "
        "Sanskrit: bhāskarasyeśvaraṃ vidyād umāṃ ca śaśinastathā "
        "skandamaṅgārakasyāpi budhasya ca tathā harim //"
    ),
    language="Sanskrit",
    translation=None,
    claim_type=ClaimType.ASSOCIATION,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "sanskrit-single (single GRETIL witness). graha_link_status = direct: "
        "the verse explicitly names śaśin (Moon) → Umā. Matsya Purāṇa 93.13."
    ),
)

MATSYA_93_13_ADHIDEVATA_MARS_CLAIM = SourceClaim(
    claim_id="MATSYA_93_13_ADHIDEVATA_MARS",
    source_id="MATSYA",
    locator=SourceLocator(
        book="Matsya Purāṇa",
        chapter="93",
        verse="13",
        edition="GRETIL TEI XML (Michio Yano transcription): sa_matsyapurANa1-176.xml",
        translation="none consulted — read from Sanskrit",
    ),
    claim_text_or_summary=(
        "Matsya Purāṇa 93.13: 'skandaṃ aṅgārakasya api' — for Mars "
        "(aṅgāraka), Skanda (Kārttikeya) as the Adhidevatā. "
        "Sanskrit: bhāskarasyeśvaraṃ vidyād umāṃ ca śaśinastathā "
        "skandamaṅgārakasyāpi budhasya ca tathā harim //"
    ),
    language="Sanskrit",
    translation=None,
    claim_type=ClaimType.ASSOCIATION,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "sanskrit-single (single GRETIL witness). graha_link_status = direct: "
        "the verse explicitly names aṅgāraka (Mars) → Skanda. "
        "Matsya Purāṇa 93.13."
    ),
)

MATSYA_93_13_ADHIDEVATA_MERCURY_CLAIM = SourceClaim(
    claim_id="MATSYA_93_13_ADHIDEVATA_MERCURY",
    source_id="MATSYA",
    locator=SourceLocator(
        book="Matsya Purāṇa",
        chapter="93",
        verse="13",
        edition="GRETIL TEI XML (Michio Yano transcription): sa_matsyapurANa1-176.xml",
        translation="none consulted — read from Sanskrit",
    ),
    claim_text_or_summary=(
        "Matsya Purāṇa 93.13: 'budhasya ca tathā harim' — for Mercury "
        "(budha), Hari (Viṣṇu) as the Adhidevatā. "
        "Sanskrit: bhāskarasyeśvaraṃ vidyād umāṃ ca śaśinastathā "
        "skandamaṅgārakasyāpi budhasya ca tathā harim //"
    ),
    language="Sanskrit",
    translation=None,
    claim_type=ClaimType.ASSOCIATION,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "sanskrit-single (single GRETIL witness). graha_link_status = direct: "
        "the verse explicitly names budha (Mercury) → Hari (Viṣṇu). "
        "Matsya Purāṇa 93.13."
    ),
)

MATSYA_93_14_ADHIDEVATA_JUPITER_CLAIM = SourceClaim(
    claim_id="MATSYA_93_14_ADHIDEVATA_JUPITER",
    source_id="MATSYA",
    locator=SourceLocator(
        book="Matsya Purāṇa",
        chapter="93",
        verse="14",
        edition="GRETIL TEI XML (Michio Yano transcription): sa_matsyapurANa1-176.xml",
        translation="none consulted — read from Sanskrit",
    ),
    claim_text_or_summary=(
        "Matsya Purāṇa 93.14: 'brahmāṇaṃ ca guror vidyāt' — for Jupiter "
        "(guru), Brahmā as the Adhidevatā. "
        "Sanskrit: brahmāṇaṃ ca gurorvidyāc chukrasyāpi śacīpatim "
        "śanaiścarasya tu yamaṃ rāhoḥ kālaṃ tathaiva ca //"
    ),
    language="Sanskrit",
    translation=None,
    claim_type=ClaimType.ASSOCIATION,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "sanskrit-single (single GRETIL witness). graha_link_status = direct: "
        "the verse explicitly names guru (Jupiter) → Brahmā. "
        "Matsya Purāṇa 93.14."
    ),
)

MATSYA_93_14_ADHIDEVATA_VENUS_CLAIM = SourceClaim(
    claim_id="MATSYA_93_14_ADHIDEVATA_VENUS",
    source_id="MATSYA",
    locator=SourceLocator(
        book="Matsya Purāṇa",
        chapter="93",
        verse="14",
        edition="GRETIL TEI XML (Michio Yano transcription): sa_matsyapurANa1-176.xml",
        translation="none consulted — read from Sanskrit",
    ),
    claim_text_or_summary=(
        "Matsya Purāṇa 93.14: 'śukrasyāpi śacīpatim' — for Venus "
        "(śukra), Śacīpati (Indra) as the Adhidevatā. "
        "Sanskrit: brahmāṇaṃ ca gurorvidyāc chukrasyāpi śacīpatim "
        "śanaiścarasya tu yamaṃ rāhoḥ kālaṃ tathaiva ca //"
    ),
    language="Sanskrit",
    translation=None,
    claim_type=ClaimType.ASSOCIATION,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "sanskrit-single (single GRETIL witness). graha_link_status = direct: "
        "the verse explicitly names śukra (Venus) → Śacīpati (Indra). "
        "Matsya Purāṇa 93.14."
    ),
)

MATSYA_93_14_ADHIDEVATA_SATURN_CLAIM = SourceClaim(
    claim_id="MATSYA_93_14_ADHIDEVATA_SATURN",
    source_id="MATSYA",
    locator=SourceLocator(
        book="Matsya Purāṇa",
        chapter="93",
        verse="14",
        edition="GRETIL TEI XML (Michio Yano transcription): sa_matsyapurANa1-176.xml",
        translation="none consulted — read from Sanskrit",
    ),
    claim_text_or_summary=(
        "Matsya Purāṇa 93.14: 'śanaiścarasya tu yamaṃ' — for Saturn "
        "(śanaiścara), Yama as the Adhidevatā. "
        "Sanskrit: brahmāṇaṃ ca gurorvidyāc chukrasyāpi śacīpatim "
        "śanaiścarasya tu yamaṃ rāhoḥ kālaṃ tathaiva ca //"
    ),
    language="Sanskrit",
    translation=None,
    claim_type=ClaimType.ASSOCIATION,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "sanskrit-single (single GRETIL witness). graha_link_status = direct: "
        "the verse explicitly names śanaiścara (Saturn) → Yama. "
        "Matsya Purāṇa 93.14."
    ),
)

MATSYA_93_14_ADHIDEVATA_RAHU_CLAIM = SourceClaim(
    claim_id="MATSYA_93_14_ADHIDEVATA_RAHU",
    source_id="MATSYA",
    locator=SourceLocator(
        book="Matsya Purāṇa",
        chapter="93",
        verse="14",
        edition="GRETIL TEI XML (Michio Yano transcription): sa_matsyapurANa1-176.xml",
        translation="none consulted — read from Sanskrit",
    ),
    claim_text_or_summary=(
        "Matsya Purāṇa 93.14: 'rāhoḥ kālaṃ tathaiva ca' — for Rāhu, "
        "Kāla as the Adhidevatā. "
        "Sanskrit: brahmāṇaṃ ca gurorvidyāc chukrasyāpi śacīpatim "
        "śanaiścarasya tu yamaṃ rāhoḥ kālaṃ tathaiva ca //"
    ),
    language="Sanskrit",
    translation=None,
    claim_type=ClaimType.ASSOCIATION,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "sanskrit-single (single GRETIL witness). graha_link_status = direct: "
        "the verse explicitly names rāhu → Kāla. "
        "Matsya Purāṇa 93.14."
    ),
)

MATSYA_93_15_ADHIDEVATA_KETU_CLAIM = SourceClaim(
    claim_id="MATSYA_93_15_ADHIDEVATA_KETU",
    source_id="MATSYA",
    locator=SourceLocator(
        book="Matsya Purāṇa",
        chapter="93",
        verse="15",
        edition="GRETIL TEI XML (Michio Yano transcription): sa_matsyapurANa1-176.xml",
        translation="none consulted — read from Sanskrit",
    ),
    claim_text_or_summary=(
        "Matsya Purāṇa 93.15: 'ketor vai citraguptaṃ ca' — for Ketu, "
        "Citragupta as the Adhidevatā. "
        "Sanskrit: ketorvai citraguptaṃ ca sarveṣāmadhidevatāḥ "
        "agnirāpaḥ kṣitirviṣṇur indra aindrī ca devatāḥ //"
    ),
    language="Sanskrit",
    translation=None,
    claim_type=ClaimType.ASSOCIATION,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "sanskrit-single (single GRETIL witness). graha_link_status = direct: "
        "the verse explicitly names ketu → Citragupta. "
        "Matsya Purāṇa 93.15."
    ),
)

MATSYA_93_15_16_PRATYADHIDEVATA_GROUP_CLAIM = SourceClaim(
    claim_id="MATSYA_93_15_16_PRATYADHIDEVATA_GROUP",
    source_id="MATSYA",
    locator=SourceLocator(
        book="Matsya Purāṇa",
        chapter="93",
        verse="15-16",
        edition="GRETIL TEI XML (Michio Yano transcription): sa_matsyapurANa1-176.xml",
        translation="none consulted — read from Sanskrit",
    ),
    claim_text_or_summary=(
        "Matsya Purāṇa 93.15-16: 'sarveṣām adhidevatāḥ' — 'these are the "
        "adhidevatās of all.' Then 93.16: 'prajāpatiś ca sarpāś ca brahmā "
        "pratyadhidevatāḥ vināyakaṃ tathā durgāṃ vāyur ākāśam eva ca "
        "āvāhayed vyāhṛtibhis tathaivāśvikumārakau' — Prajāpati, sarpas, "
        "Brahmā are pratyadhidevatās; Vināyaka, Durgā, Vāyu, Ākāśa, and "
        "Aśvikumāra are also pratyadhidevatās; invoke them with vyāhṛtis. "
        "Sanskrit: ketorvai citraguptaṃ ca sarveṣāmadhidevatāḥ "
        "agnirāpaḥ kṣitirviṣṇur indra aindrī ca devatāḥ // prajāpatiśca "
        "sarpāśca brahmā pratyadhidevatāḥ vināyakaṃ tathā durgāṃ "
        "vāyurākāśameva ca āvāhayedvyāhṛtibhis tathaivāśvikumārakau //"
    ),
    language="Sanskrit",
    translation=None,
    claim_type=ClaimType.ASSOCIATION,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "sanskrit-single (single GRETIL witness). This is a GROUP claim, "
        "not a one-to-one graha mapping. graha = null. The text gives a "
        "deity group (Prajāpati, sarpas, Brahmā, Vināyaka, Durgā, Vāyu, "
        "Ākāśa, Aśvikumāra) as pratyadhidevatās, not individual graha "
        "assignments. Matsya Purāṇa 93.15-16."
    ),
)

# ---------------------------------------------------------------------------
# Claims — Śiva Purāṇa 1,18 and 1,25 (audit item #32): rudraksha and bhasma
# ---------------------------------------------------------------------------

SHIVA_1_25_RUDRAKSHA_CLAIM = SourceClaim(
    claim_id="SHIVA_1_25_RUDRAKSHA",
    source_id="SHIVA_PURANA",
    locator=SourceLocator(
        book="Śiva Purāṇa (Vidyeśvara-saṃhitā)",
        chapter="1.25 (Rudrākṣa-māhātmya)",
        verse="25.67, 25.73, 25.77, 25.78, 25.80, 25.81",
        edition="GRETIL TEI XML: sa_zivapurANabooks-1-and-7.xml (Michio Yano transcription)",
        translation="none consulted — read from Sanskrit",
    ),
    claim_text_or_summary=(
        "Śiva Purāṇa 1,25 (Rudrākṣa-māhātmya): mukhi→form mapping — "
        "3-mukhi (25.67), 8-mukhi = Vasu/Bhairava (25.73), 11-mukhi (25.77), "
        "12-mukhi (25.78), 14-mukhi = Paramaśiva (25.80). Classification of "
        "rudrākṣa by mukhi count stated at 25.81. Colophon: "
        "'prathamāyāṃ vidyeśvarasaṃhitāyāṃ ... pañcaviṃśo'dhyāyaḥ'. "
        "Zero 'graha' hits in the chapter — no graha-rudrākṣa mapping in the source."
    ),
    language="Sanskrit",
    translation=None,
    claim_type=ClaimType.ASSOCIATION,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "sanskrit-single (single GRETIL witness, no second transcription "
        "available). The mukhi→form mapping is stated explicitly. "
        "No graha link is present in the source — rudraksha is a general "
        "practice, not per-graha. Śiva Purāṇa 1,25."
    ),
)

SHIVA_1_18_BHASMA_CLAIM = SourceClaim(
    claim_id="SHIVA_1_18_BHASMA",
    source_id="SHIVA_PURANA",
    locator=SourceLocator(
        book="Śiva Purāṇa (Vidyeśvara-saṃhitā)",
        chapter="1.18",
        verse="18.58-82",
        edition="GRETIL TEI XML: sa_zivapurANabooks-1-and-7.xml (Michio Yano transcription)",
        translation="none consulted — read from Sanskrit",
    ),
    claim_text_or_summary=(
        "Śiva Purāṇa 1,18.58-82: bhasma (vibhūti) preparation and practice — "
        "'karmānteṣu dhārayet' (wear during rites, 18.58), "
        "'pūjārthaṃ sajalaṃ bhasma tripuṇḍreṇaiva dhārayet' (for worship, "
        "wear moist bhasma as tripuṇḍra, 18.79), "
        "'bhasma vai śiva-mantreṇa dhṛtvā' (wear bhasma with Śiva mantra, 18.81). "
        "Preparation, application, and mantra specified."
    ),
    language="Sanskrit",
    translation=None,
    claim_type=ClaimType.PROCEDURE,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "sanskrit-single (single GRETIL witness, no second transcription "
        "available). Preparation, application method (tripuṇḍra), and mantra "
        "(Śiva mantra) are all stated. No graha link in the source. "
        "Śiva Purāṇa 1,18.58-82."
    ),
)

CARAKA_SU_22_LANGHANA_CLAIM = SourceClaim(
    claim_id="CARAKA_SU_22_LANGHANA",
    source_id="CARAKA",
    locator=SourceLocator(
        book="Caraka Saṃhitā",
        chapter="Sūtra Sthāna 22 (Laṅghanabṛṁhaṇīya Adhyāya)",
        verse="20-24",
        edition="carakasamhitaonline.com (online edition)",
        translation="English translation on carakasamhitaonline.com",
    ),
    claim_text_or_summary=(
        "Caraka Sūtra Sthāna 22: Laṅghana (fasting/reducing) therapy. "
        "Indications: kapha/pitta/rakta vitiation, obstructed vāta, strong bodies "
        "(v.20). Mitigation by restraint from food and drink (upavāsa) for mild "
        "cases (v.22). Contraindication: 'Laṅghana is contraindicated in "
        "diseases/disorders caused purely by vāta' (Vidhi Vimarsha). When vāta "
        "is associated with provoked kapha/pitta/rakta, shodhana (purificatory) "
        "method should be used instead. Seasonal rule: in winter (śiśira), "
        "laṅghana is suitable even for vāta disorders. Signs of excessive "
        "laṅghana: joint pain, body aches, cough, dryness, loss of hunger, "
        "thirst, weakness, confusion, fainting (v.35)."
    ),
    language="Sanskrit",
    translation=None,
    claim_type=ClaimType.PROHIBITION,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "sanskrit-single (single online witness: carakasamhitaonline.com). "
        "Provides the mandatory safety gate for upavāsa: reject strict fasting "
        "when vāta is predominant. Demographic contraindications (pregnant, "
        "elderly, children) are NOT confirmed in this chapter's summary — they "
        "may be in a different chapter. Caraka is an Upaveda (Āyurveda) → "
        "canonical S4 (Upaveda). First S4 claim in the matrix."
    ),
)

AGNI_195_VARA_VRATA_CLAIM = SourceClaim(
    claim_id="AGNI_195_VARA_VRATA",
    source_id="AGNI",
    locator=SourceLocator(
        book="Agni Purāṇa",
        chapter="195 (vāravratāni)",
        verse="1-6",
        edition="GRETIL TEI XML (Jun Takashima transcription of Rajendralal Mitra edition)",
        translation=None,
    ),
    claim_text_or_summary=(
        "Agni Purāṇa 195.1-6: weekday vratas (vāra-vrata) with graha→vrata "
        "mapping and nakṣatra triggers: "
        "(1) Sunday (Ravivāra) + Hasta or Punarvasu nakṣatra → Sūrya vrata, "
        "freedom from disease for seven births (saptajanmasvarogabhāk); "
        "(2) Monday (Somavāra) + Citrā nakṣatra → Candra vrata, happiness "
        "(sukhī bhavet); "
        "(3) Tuesday (Maṃgalavāra) + Svāti nakṣatra → Maṃgala vrata, freedom "
        "from all hardships (grahārtinut); "
        "(4) Wednesday (Budhavāra) + Viśākhā nakṣatra → Budha vrata, relief "
        "from Mercury affliction (grahārtinut); "
        "(5) Thursday (Guruvāra) + Anurādhā nakṣatra → Bṛhaspati vrata, "
        "relief from Jupiter affliction (grahārtinut); "
        "(6) Friday (Śukravāra) + Jyeṣṭhā nakṣatra → Śukra vrata, relief "
        "from Venus affliction (grahārtinut); "
        "(7) Saturday (Śanivāra) + Mūla nakṣatra → Śani vrata, relief from "
        "Saturn affliction (grahārtinut). "
        "Mūla: 'vāravratāni vakṣyāmi bhuktimuktipradāni hi | karaṃ "
        "punarvasuḥ sūrye snāne sarvauṣadhī śubhā || śrāddhau cādityavāre tu "
        "saptajanmasvarogabhāk | saṅkrāntau sūryavāro yaḥ so 'rkasya hṛdayaḥ "
        "śubhaḥ || kṛtvā haste sūryavāraṃ naktenābdaṃ sa sarvabhāk | "
        "citrābhasomavārāṇi sapta kṛtvā sukhī bhavet || svātyāṃ gṛhītvā "
        "cāṅgāraṃ saptanaktyārtivarjitaḥ | viśākhāyāṃ budhaṃ gṛhya "
        "saptanaktī grahārtinut || anurādhe devaguruṃ saptanaktī grahārtinut | "
        "śukraṃ jyeṣṭhāsu saṅgṛhya saptanaktī grahārtinut || mūle śanaiś "
        "caraṃ gṛhya saptanaktī grahārtinut ||'"
    ),
    language="Sanskrit",
    translation=None,
    claim_type=ClaimType.OBSERVANCE,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "sanskrit-single (GRETIL single witness: Jun Takashima transcription "
        "of Rajendralal Mitra edition). Graha→vrata mapping via weekday + "
        "nakṣatra trigger. The trigger (weekday + nakṣatra) is computable from "
        "the chart (birth weekday + Moon's nakṣatra). Seven vratas, one per "
        "graha (Sun→Saturday? No: Sun→Sunday, Moon→Monday, Mars→Tuesday, "
        "Mercury→Wednesday, Jupiter→Thursday, Venus→Friday, Saturn→Saturday). "
        "Rāhu and Ketu are not covered. Translation field deliberately None: "
        "the vedicpeople.com summary is a secondary source, not Sanskrit mūla."
    ),
)

JP_2_15_VEDA_LORDS_CLAIM = SourceClaim(
    claim_id="JP_2_15_VEDA_LORDS",
    source_id="JATAKA_PARIJATA",
    locator=SourceLocator(
        book="Jātaka Pārijāta",
        chapter="2 (grahasvarūpaguṇādhyāya)",
        verse="15",
        edition="V. Subramanya Sastri translation (1932) via archive.org",
        translation="V. Subramanya Sastri (1932)",
    ),
    claim_text_or_summary=(
        "Jātaka Pārijāta 2.15: 'Jupiter, Venus, Mars and Mercury are lords of "
        "the four Vedas viz. Rig, Yajus, Saman and Atharvana.' Mapping: "
        "Jupiter → Rigveda, Venus → Yajurveda, Mars → Sāmaveda, "
        "Mercury → Atharvaveda. Also: 'Mars and the Sun are planets of the "
        "nature of minerals. The Moon and Saturn mainly partake of the "
        "character of a root. Venus and Jupiter represent the animal kingdom. "
        "Mercury represents a mixture.'"
    ),
    language="Sanskrit",
    translation=(
        "V. Subramanya Sastri (1932): 'Jupiter, Venus, Mars and Mercury are "
        "lords of the four Vedas viz. Rige, Yajus, Saman and Atharvana. Mars "
        "and the Sun are planets of the nature of minerals. The Moon and "
        "Saturn mainly partake of the character of a root. Venus and Jupiter "
        "represent the animal kingdom. Mercury represents a mixture.'"
    ),
    claim_type=ClaimType.ASSOCIATION,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "translation-verified-single: the Sanskrit mūla in the archive.org OCR "
        "is garbled ('^ruwr?n?'^r'7 ftsroft 1 ...'), so the claim relies on "
        "V. Subramanya Sastri's 1932 English translation. The TOC confirms "
        "Sloka 15 = 'The lords of the four Vedas.' The mapping is: Jupiter→"
        "Rigveda, Venus→Yajurveda, Mars→Sāmaveda, Mercury→Atharvaveda. "
        "Saturn, Sun, Moon, Rāhu, Ketu are NOT covered by this verse. The "
        "note's additional claims (Sun→Vedāṅga Jyotiṣa, Jupiter→Vedānta, "
        "Mercury→Vyākaraṇa+Math, Venus→Kāvya, Mars→Nyāya+Dhanurveda) are "
        "NOT in this verse and remain unverified."
    ),
)

SIVASVARODAYA_NADI_GRAHA_CLAIM = SourceClaim(
    claim_id="SIVASVARODAYA_NADI_GRAHA",
    source_id="SIVASVARODAYA",
    locator=SourceLocator(
        book="Śiva Svarodaya",
        chapter="verses 183-185 (nāḍī-graha mapping)",
        verse="183-185",
        edition="shaktanand.blogspot.com English translation (2012)",
        translation="shaktanand.blogspot.com English translation (2012)",
    ),
    claim_text_or_summary=(
        "Śiva Svarodaya 183-185: nāḍī→graha mapping. Right nadi "
        "(Sūrya/Piṅgalā): Mars→Fire, Sun→Earth, Saturn→Water, Rāhu→Air. "
        "Left nadi (Candra/Iḍā): Moon→Water, Mercury→Earth, Jupiter→Air, "
        "Venus→Fire. Verse 183: 'In the right Solar Swara Mars, Sun, Saturn "
        "and Rahu reside respectively in Fire, Earth, water and Air elements.' "
        "Verse 184: 'In the lunar swara Moon, Mercury, Jupiter and Venus dwell, "
        "respectively, in water, Earth, Air and Fire elements.' "
        "Verse 185: 'As per this science, Earth signifies Mercury, Water is "
        "Moon, Fire is Sun and Mars is Saturn and Air is Rahu.' "
        "The prāṇāyāma assignment (Sūrya Bhedana for right-nadi grahas, "
        "Candra Bhedana/Śītalī for left-nadi grahas) is DERIVED from this "
        "mapping, not directly stated."
    ),
    language="Sanskrit",
    translation=(
        "shaktanand.blogspot.com (2012): 'In the right Solar Swara Mars, Sun, "
        "Saturn and Rahu reside respectively in Fire, Earth, water and Air "
        "elements. In the lunar swara Moon, Mercury, Jupiter and Venus dwell, "
        "respectively, in water, Earth, Air and Fire elements. As per this "
        "science, Earth signifies Mercury, Water is Moon, Fire is Sun and Mars "
        "is Saturn and Air is Rahu.'"
    ),
    claim_type=ClaimType.ASSOCIATION,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "translation-verified-single: English translation of an OCR'd text, "
        "no Sanskrit mūla accessible. The nāḍī→graha mapping is readable and "
        "internally consistent. The prāṇāyāma assignment (which breath practice "
        "for which graha) is DERIVED from the nāḍī mapping, not directly stated "
        "in the verse. HYP 2.16 contraindications (forced prāṇāyāma damages "
        "health) are a separate claim, not yet registered. S5 (Āgama-Tantra) "
        "stratum. First S5 claim in the matrix."
    ),
)

# ---------------------------------------------------------------------------
# Claims — BPHS 84.6-14 and 84.17-18 (audit item #34): dhyana and mantra incipits
# ---------------------------------------------------------------------------

BPHS_84_DHYANA_CLAIM = SourceClaim(
    claim_id="BPHS_84_DHYANA",
    source_id="BPHS",
    locator=SourceLocator(
        book="Bṛhat-Pārāśara-Horā-Śāstra",
        chapter="84, grahaśānti",
        verse="6-14",
        edition="enjoylearningsanskrit.com Devanagari + transliteration + anvaya",
        translation=None,
    ),
    claim_text_or_summary=(
        "BPHS 84.6-14: per-graha dhyāna (visualization) forms for graha-śānti, "
        "in graha order: Sun — padmāsana, padmahasta, padmapatra-samadyuti, "
        "saptāśva-ratha, dvibhuja (6); Moon — śveta, śvetāmbara, daśāśva, "
        "śvetabhūṣaṇa, gadāhasta, dvibāhu (7); Mars — raktamālya, "
        "śakti-śūla-gadādhara, varada, caturbāhu, meṣavāhana (8); Mercury — "
        "pītamālya, karṇikāra-samadyuti, khaḍga-carma-gadāpāṇi, siṃhastha, "
        "varada (9); Jupiter — pīta, caturbāhu, daṇḍin, varada, "
        "sākṣasūtra-kamaṇḍalu (10); Venus — śveta, caturbāhu, daṇḍin, "
        "varada, sākṣasūtra-kamaṇḍalu (10); Saturn — indranīla-dyuti, śūlī, "
        "varada, gṛdhravāhana, vāṇa-vāṇāsana-dhara (11); Rāhu — karālavadana, "
        "khaḍga-carma-śūlī, varaprada, siṃhastha, nīlavarṇa (12); Ketu — "
        "dhūmra, dvibāhu, gadinaḥ, vikṛtānana, gṛdhrāsana, varapradāḥ (13). "
        "All grahas crowned (kirīṭin), height 108 finger-units (14)."
    ),
    language="Sanskrit",
    translation=None,
    claim_type=ClaimType.PROCEDURE,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "sanskrit-single (single witness: enjoylearningsanskrit.com Devanagari + "
        "IAST; the Miśra OCR lacked verses 6-14 entirely). Per-graha dhyāna "
        "forms are explicitly listed in graha order (Sun→Ketu). BPHS 84.6-14. "
        "This fills dhyana x S3 (previously backlog). `translation` is "
        "deliberately None: the site's English is machine-generated and "
        "self-contradictory at v.19 (see RESEARCH_TASK_BPHS_84.md §5), so it must "
        "not sit in a provenance field. The summary above is read from the mūla."
    ),
)

BPHS_84_MANTRA_INCIPITS_CLAIM = SourceClaim(
    claim_id="BPHS_84_MANTRA_INCIPITS",
    source_id="BPHS",
    locator=SourceLocator(
        book="Bṛhat-Pārāśara-Horā-Śāstra",
        chapter="84, grahaśānti",
        verse="17-18",
        edition="enjoylearningsanskrit.com Devanagari + transliteration + anvaya",
        translation=None,
    ),
    claim_text_or_summary=(
        "BPHS 84.17-18: mantra incipits for graha-śānti, listed in graha "
        "order (Sun→Ketu): 'ākṛṣṇena' (Sun), 'imaṃ devā' (Moon), "
        "'agnir mūrdhā divaḥ kakut' (Mars), 'udbudhyasva' (Mercury), "
        "'bṛhaspate' (Jupiter), 'annāt pariśrutaḥ' (Venus), "
        "'śam no devīḥ abhiṣṭaye' (Saturn), 'kayā naś citraḥ' (Rāhu), "
        "'ketu kṛṇvan' (Ketu). Verse 17: 'ākṛṣṇena imaṃ devā agnirmūrdhā "
        "divaḥ kakut. udbudhyasveti mantrāṃśca japedatha bṛhaspate.' "
        "Verse 18: 'annāt pariśrutaśceti śanno devīrabhīṣṭaye. kayā naścitra "
        "ityevaṃ ketu kṛṇvannimāṃstathā.'"
    ),
    language="Sanskrit",
    translation=None,
    claim_type=ClaimType.PROCEDURE,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "sanskrit-single (single witness: enjoylearningsanskrit.com Devanagari + "
        "IAST; the Miśra OCR lacked verses 17-18 entirely). The incipits are "
        "listed in order; the standard reading (Santhanam, etc.) assigns them to "
        "grahas in order (Sun→Ketu). The text does not explicitly say 'in order' "
        "for the mantra incipits (it says 'kramād' for japa counts in v.19-20). "
        "Ordering is interpretation, not direct textual statement. BPHS 84.17-18. "
        "This fills mantra x S3 (previously blocked-witness). `translation` is "
        "deliberately None: the site's English is machine-generated (see "
        "RESEARCH_TASK_BPHS_84.md §5). The summary above is read from the mūla."
    ),
)

# ---------------------------------------------------------------------------
# Claim — Yājñavalkya Smṛti 1.293-311 (audit item #35): Graha-Śānti
# Parallel witness to BPHS 84. Same content, S2 layer (Smṛti-Śāstra).
# ---------------------------------------------------------------------------

YAJ_1_293_311_GRAHA_SHANTI_CLAIM = SourceClaim(
    claim_id="YAJ_1_293_311_GRAHA_SHANTI",
    source_id="YAJNAVALKYA",
    locator=SourceLocator(
        book="Yājñavalkyasmṛti",
        chapter="1",
        verse="293-311",
        edition="GRETIL TEI XML: sa_yAjJavalkyasmRti.xml (xml:id YajñS_1.293-311)",
        translation="none consulted verbatim — read from the Sanskrit",
    ),
    claim_text_or_summary=(
        "Yājñavalkya Smṛti 1.293-311: Graha-Śānti chapter (Rājadharma "
        "Prakaraṇa). Parallel witness to BPHS 84. Contents: 1.293 — worship "
        "Vināyaka and grahas according to procedure, obtain fruits of actions "
        "and supreme prosperity; 1.294 — daily worship of Sun, master, "
        "Gaṇapati; 1.295 — purpose: śrī, śānti, vṛṣṭi, āyus, puṣṭi; 1.296 — "
        "graha list (Sun, Moon, Mars, Mercury, Jupiter, Venus, Saturn, Rāhu, "
        "Ketu); 1.297 — materials (copper, crystal, gold, silver, iron, lead, "
        "bell metal); 1.298 — colors on cloth/maṇḍala; 1.299 — fragrances, "
        "bali, incense, guggulu, mantra, caru per deity; 1.300-301 — mantra "
        "incipits (ākṛṣṇena, imaṃ devā, agnir mūrdhā, udbudhyasva, "
        "bṛhaspate, annāt pariśrutaḥ, śam no devīḥ, kayā naś citraḥ, ketu "
        "kṛṇvan); 1.302 — samidh (arka, palāśa, khadira, apāmārga, pippala, "
        "udumbara, śamī, durvā, kuśa); 1.303 — japa counts (108 or 28 per "
        "graha); 1.304 — food offerings (guḍa-odana, pāyasa, haviṣya, "
        "kṣīra-ṣāṣṭika, dadhy-odana, havis-cūrṇa, māṃsa, citra-anna); "
        "1.305 — food to Brahmins in graha order; 1.306 — dāna items (cow, "
        "conch, ox, gold, garment, horse, black cow, iron, goat); 1.307 — "
        "'yaś ca yasya yadā duḥsthaḥ sa taṃ yatnena pūjayet' (when ill-placed, "
        "worship diligently) + 'brahmaṇaiḥ varo dattaḥ' (boon granted by "
        "Brahmā); 1.308 — perform for a year, live 100 years."
    ),
    language="Sanskrit",
    translation=None,
    claim_type=ClaimType.PROCEDURE,
    evidence_status=EvidenceStatus.SOURCED,
    verification_status=VerificationStatus.CLAIM_VERIFIED,
    notes=(
        "sanskrit-single (single GRETIL witness: sa_yAjJavalkyasmRti.xml). "
        "PARALLEL WITNESS to BPHS 84: the same graha-śānti content appears in "
        "both texts with minor wording variations (e.g., BPHS 84.26 'eṣāṃ "
        "dhātrā varo dattaḥ' vs Yāj 1.307 'brahmaṇaiḥ varo dattaḥ'). "
        "This upgrades the BPHS 84 claims' confidence in principle, but the "
        "matrix confidence is per-claim, not per-parameter. "
        "CHART TRIGGER: Yāj 1.307 says 'yaś ca yasya yadā duḥsthaḥ' — "
        "'when [a planet] is ill-placed (duḥstha) for [someone].' The trigger "
        "'duḥstha' is still undefined as a specific chart condition. "
        "This is a parallel witness, not a new trigger definition."
    ),
)

GROUNDING_CLAIMS: Tuple[SourceClaim, ...] = (
    BAU_64_CLAIM,
    SB_14_9_1_CLAIM,
    CHU_5_3_10_CLAIM,
    RV_7_59_12_CLAIM,
    MBH_13_135_CLAIM,
    NAVAGRAHA_BIJA_CLAIM,
    RAM_6_105_CLAIM,
    NAVAGRAHA_STOTRA_CLAIM,
    BPHS_84_HOMA_CLAIM,
    BPHS_84_JAPA_WITNESSED_CLAIM,
    BPHS_84_JAPA_CIPHER_DECODED_CLAIM,
    BPHS_84_JAPA_UNRESOLVED_DECODE_CLAIM,
    BPHS_32_KARAKAS_CLAIM,
    BPHS_33_KARAKAMSA_PHALA_CLAIM,
    BPHS_84_DANA_CLAIM,
    BG_6_DHYANA_CLAIM,
    BG_17_DANA_CLAIM,
    BG_9_27_SEVA_CLAIM,
    YS_2_46_ASANA_CLAIM,
    YS_2_49_PRANAYAMA_CLAIM,
    YS_2_44_SVADHYAYA_CLAIM,
    YAJ_3_313_NIYAMAS_CLAIM,
    MANU_11_212_UPAVASA_CLAIM,
    MANU_2_189_VRATA_CLAIM,
    AGNI_109_TIRTHA_CLAIM,
    GARUDA_1_68_RATNA_CLAIM,
    HYP_3_6_9_MUDRAS_CLAIM,
    GHERANDA_3_MUDRAS_CLAIM,
    HYP_1_19_36_ASANA_CLAIM,
    GHERANDA_2_1_6_ASANA_CLAIM,
    SBH_2_3_2_9_CLAIM,
    SBH_2_3_10_CLAIM,
    SBH_2_3_10_PURPORT_CLAIM,
    SBH_2_3_11_CLAIM,
    BG_7_20_CLAIM,
    BG_7_22_CLAIM,
    BPHS_84_DHYANA_CLAIM,
    BPHS_84_MANTRA_INCIPITS_CLAIM,
    YAJ_1_293_311_GRAHA_SHANTI_CLAIM,
    MATSYA_93_13_ADHIDEVATA_SUN_CLAIM,
    MATSYA_93_13_ADHIDEVATA_MOON_CLAIM,
    MATSYA_93_13_ADHIDEVATA_MARS_CLAIM,
    MATSYA_93_13_ADHIDEVATA_MERCURY_CLAIM,
    MATSYA_93_14_ADHIDEVATA_JUPITER_CLAIM,
    MATSYA_93_14_ADHIDEVATA_VENUS_CLAIM,
    MATSYA_93_14_ADHIDEVATA_SATURN_CLAIM,
    MATSYA_93_14_ADHIDEVATA_RAHU_CLAIM,
    MATSYA_93_15_ADHIDEVATA_KETU_CLAIM,
    MATSYA_93_15_16_PRATYADHIDEVATA_GROUP_CLAIM,
    SHIVA_1_25_RUDRAKSHA_CLAIM,
    SHIVA_1_18_BHASMA_CLAIM,
    JP_2_15_VEDA_LORDS_CLAIM,
    AGNI_195_VARA_VRATA_CLAIM,
    CARAKA_SU_22_LANGHANA_CLAIM,
    SIVASVARODAYA_NADI_GRAHA_CLAIM,
)

# Verifications for the audited claims (statuses assigned, never inferred).
GROUNDING_VERIFICATIONS: Tuple[SourceVerification, ...] = (
    SourceVerification(
        verification_id="V_BAU_6_4_13_21",
        claim_id="BAU_6_4_13_21",
        status=VerificationStatus.CLAIM_VERIFIED,
        verified_by="chant audit item #2 (2026-10)",
        verification_method=VerificationMethod.EDITION_COMPARISON,
        verification_date="2026-10-23",
        verification_notes="Dual recension M/K captured side-by-side; block-local offset rule verified.",
    ),
    SourceVerification(
        verification_id="V_SBH_2_3_2_9",
        claim_id="SBH_2_3_2_9",
        status=VerificationStatus.CLAIM_VERIFIED,
        verified_by="chant audit item #9 (2026-10-23)",
        verification_method=VerificationMethod.EDITION_COMPARISON,
        verification_date="2026-10-23",
        verification_notes=(
            "ŚB 2.3.2–9 audit: dual Devanagari witness (vedabase.io vs "
            "vedabase.cc) with orthographic-only differences — visarga "
            "ः vs :, ॥ न ॥ vs ॥न॥ verse-number spacing, vasūn+rudrān "
            "boundary/conjunct rendering, Nirṛti cluster-order "
            "(निऋर्तिं vs निरृतिं), and a vedabase.cc vowel-sign omission "
            "at 2.3.8 पितृन् — no phonological/semantic variance. "
            "Independent translation captured verbatim (Tagare AITM Vol. "
            "7); Tagare↔BBT verse-number agreement confirmed for vv 2–9. "
            "Translation-class divergences recorded as scholarly data in "
            "claim notes (brahma-varcasa; indriya-kāma; dharma-ārtha "
            "paraphrase). Item #5 standing correction resolved: "
            "'Praceta/Varuṇa' = translation-level identification."
        ),
    ),
    SourceVerification(
        verification_id="V_SB_14_9_1",
        claim_id="SB_14_9_1",
        status=VerificationStatus.CLAIM_VERIFIED,
        verified_by="chant audit item #3 (2026-10)",
        verification_method=VerificationMethod.EDITION_COMPARISON,
        verification_date="2026-10-23",
        verification_notes="GRETIL vs TITUS dual-stream check on verified spans.",
    ),
    SourceVerification(
        verification_id="V_CHU_5_3_10",
        claim_id="CHU_5_3_10",
        status=VerificationStatus.CLAIM_VERIFIED,
        verified_by="chant audit item #11 (2026-10-23)",
        verification_method=VerificationMethod.EDITION_COMPARISON,
        verification_date="2026-10-23",
        verification_notes=(
            "ChU 5.3–5.10 audit: GRETIL mūla span (chup___u.htm, "
            "5.3.1–5.10.10 extracted) vs wisdomlib Motilal/"
            "Lokeswarananda Devanagari per-verse pages; verbatim "
            "Lokeswarananda translation captured (5.4.1 / 5.7.1 / "
            "5.10.1-2). Normalized probes confirm all five "
            "fire-passages, the fifth-offering verse, the devāyāna + "
            "pitṛyāṇa chains and the pañcāgni result verse in the "
            "GRETIL span. Khaṇḍa-numbering split-variance vs "
            "commentary-based numbering recorded as data (offset +1 "
            "from GRETIL 5.6.2); no substantive text variance."
        ),
    ),
    SourceVerification(
        verification_id="V_MBH_13_135",
        claim_id="MBH_13_135",
        status=VerificationStatus.CLAIM_VERIFIED,
        verified_by="cell audit item #12 (2026-10-24)",
        verification_method=VerificationMethod.EDITION_COMPARISON,
        verification_date="2026-10-24",
        verification_notes=(
            "Viṣṇusahasranāma audit: GRETIL MBh 13 mūla span (mbh_13_u.htm; "
            "chapter 13,135.001-142 extracted to mbh135_span.txt) vs "
            "VedKosh Devanagari+IAST full 108-shloka pāṭha. Normalized "
            "probes confirm the frame (Yudhiṣṭhira Q&A 13,135.002-003 + "
            "Bhīṣma reply 13,135.004), the names-run opening (viśvaṃ "
            "viṣṇur vaṣaṭkāro, 13,135.014) and the phala close (ākāśāt "
            "patitaṃ toyaṃ … / jitaṃ te puṇḍarīkākṣa, 13,135.142) in "
            "both witnesses. Letter-identical core across the names run "
            "with pada-level recension variants recorded as claim-note "
            "data (virato/virajo; samdha/sandha; paramahspaṣṭa/"
            "paramaspaṣṭa; framing viśvarūpadhṛk/devakīsutaḥ at "
            "014*0631/0632). GRETIL @018 apparatus block ('kiṃ japyaṃ' "
            "Sāvitrī digression at 26d) recorded as variant material, "
            "not mūla. Independent translation captured verbatim "
            "(Ganguli, public domain, sacred-texts/wisdomlib Section "
            "CXLIX). Numbering variance as data: GRETIL 13,135 = printed "
            "vulgate Anuśāsana 149."
        ),
    ),
    SourceVerification(
        verification_id="V_RV_7_59_12",
        claim_id="RV_7_59_12",
        status=VerificationStatus.CLAIM_VERIFIED,
        verified_by="chant audit item #10 (2026-10-23)",
        verification_method=VerificationMethod.EDITION_COMPARISON,
        verification_date="2026-10-23",
        verification_notes=(
            "Mahāmṛtyuñjaya audit: dual śākhā witness of the shared span "
            "— ṚV 7.59.12 via GRETIL (Sākala, unaccented saṃhitāpāṭha, "
            "Van Nooten-Holland; byte-verified Unicode) and VS 3.60 via "
            "vedapath.app (Mādhyandina, accented Devanagari + padapatha; "
            "word-for-word identical to the ṚV half). No substantive "
            "variance. Śākhā-scope difference recorded as data: the VS "
            "witness carries an added second yajuṣ half (sugandhiṃ "
            "pativedanam … māmutaḥ). Independent translations captured "
            "verbatim (Jamison-Brereton 2014 + Griffith 1897/SBE). Sāyaṇa "
            "metadata recorded; TS 1.8.6.i parallel NOT separately "
            "verified (TITUS-locked) — cites-at-verse-level deferred."
        ),
    ),
    SourceVerification(
        verification_id="V_SBH_2_3_10",
        claim_id="SBH_2_3_10",
        status=VerificationStatus.CLAIM_VERIFIED,
        verified_by="chant audit item #4, part 1+3 (2026-10-23)",
        verification_method=VerificationMethod.EDITION_COMPARISON,
        verification_date="2026-10-23",
        verification_notes=(
            "Devanagari byte-identical across vedabase.io / gitabase.com / "
            "vedabase.cc / vedapath.app; independent translation: Tagare "
            "AITM Vol. 7 (local dump aitm7.txt, ch. 'CHAPTER THREE')."
        ),
    ),
    SourceVerification(
        verification_id="V_BG_7_20",
        claim_id="BG_7_20",
        status=VerificationStatus.CLAIM_VERIFIED,
        verified_by="phase-2 BG audit (2026-10-23)",
        verification_method=VerificationMethod.EDITION_COMPARISON,
        verification_date="2026-10-23",
        verification_notes=(
            "Four-part audit: dual Devanagari witness (vedabase.io vs "
            "shlokam.org Advaita lineage; bhagavadgita.com agrees) with no "
            "substantive variant; independent translation captured verbatim "
            "(Swami Sivananda). Orthographic-only differences: visarga "
            "transcription (ः vs :) and verse-number bracketing — no "
            "phonological/semantic variance."
        ),
    ),
    SourceVerification(
        verification_id="V_BG_7_22",
        claim_id="BG_7_22",
        status=VerificationStatus.CLAIM_VERIFIED,
        verified_by="phase-2 BG audit (2026-10-23)",
        verification_method=VerificationMethod.EDITION_COMPARISON,
        verification_date="2026-10-23",
        verification_notes=(
            "Four-part audit: dual Devanagari witness (vedabase.io vs "
            "shlokam.org Advaita lineage; bhagavadgita.com + "
            "gitabhashya.com agree) with no substantive variant; "
            "independent translation captured verbatim (Swami Sivananda). "
            "Named-source commentary anchors: Śrīdhara Swāmi and "
            "Śaṅkarācārya bhāṣya; Śaṅkara's hi_tan/hitan reading-note "
            "recorded, kept commentary-level."
        ),
    ),
    SourceVerification(
        verification_id="V_NAVAGRAHA_BIJA",
        claim_id="NAVAGRAHA_BIJA",
        status=VerificationStatus.CLAIM_VERIFIED,
        verified_by="phase-2 navagraha bīja audit (2026-10-24)",
        verification_method=VerificationMethod.CROSS_REFERENCE,
        verification_date="2026-10-24",
        verification_notes=(
            "Cross-reference across two independent compilations "
            "(AstroJanamPatrika 'Purohit Darpan' line; AstroBhava) — all "
            "nine forms agree. No primary-text witness exists: GRETIL has "
            "no navagraha-bīja text; Śāradātilaka (Avalon) scan is "
            "image-only (zero extractable chars); Mantra Mahodadhi "
            "Devanagari OCR is unusable; BPHS graha-śānti carries Vedic "
            "verses + counts, not these bījas. Engine divergence table in "
            "claim notes (Mars form unattested)."
        ),
    ),
    SourceVerification(
        verification_id="V_RAM_6_105",
        claim_id="RAM_6_105",
        status=VerificationStatus.CLAIM_VERIFIED,
        verified_by="phase-2 Āditya-hṛdayam audit (2026-10-24)",
        verification_method=VerificationMethod.EDITION_COMPARISON,
        verification_date="2026-10-24",
        verification_notes=(
            "Dual Sanskrit witness across Southern/vulgate editions "
            "(valmikiramayan.net Sarga 105 IAST vs shlokam.org Devanagari+"
            "IAST 31-verse pāṭha) + GRETIL ram_06_u.htm (Baroda Critical "
            "Edition constituted mūla) checked confirming Appendix I No. "
            "65 status in the Northern-weighted CE. Ten pada-level "
            "Southern-edition variants and K. M. K. Murthy independent "
            "translation captured verbatim."
        ),
    ),
    SourceVerification(
        verification_id="V_NAVAGRAHA_STOTRA",
        claim_id="NAVAGRAHA_STOTRA",
        status=VerificationStatus.CLAIM_VERIFIED,
        verified_by="cell audit item #15 (2026-10-24)",
        verification_method=VerificationMethod.EDITION_COMPARISON,
        verification_date="2026-10-24",
        verification_notes=(
            "Navagraha-stotra audit: sanskritdocuments.org navanew.itx vs "
            "sa.wikisource.org नवग्रहस्तोत्रम्, whole 12-verse span "
            "compared (9 dhyāna verses + 3 phala). Differences orthographic "
            "only (anusvāra vs nasal conjunct: संकाश/सङ्काश, संभव/सम्भव, "
            "संभूत/सम्भूत, सन्निभ/संनिभ; नीलांजन/नीलाञ्जन) — no "
            "phonological or semantic variance. Independent translation "
            "captured verbatim (Vidhyanath Rao & Srinivas Kalyanaraman). "
            "Manuscript witnesses NGMCP A 1117/15 + A 1173/28(2) (both "
            "attributed to Vyāsa) confirm the 12-verse count but carry a "
            "divergent, visibly corrupt popular recension (v.1 praṇamāmi; "
            "v.4 śaśinaḥ sutam; v.7 samākāraṃ; v.9 parāladhūma°; phala "
            "mukhodbhūtaṃ … śāntis teṣāṃ prajāyate) — recorded as data, not "
            "adopted. Verse-count split recorded both ways: 12-verse pāṭha "
            "vs 11-verse printings that drop the 'grahanakṣatrajāḥ' phala "
            "verse. S6 reception stratum: not strata-promotive, no purāṇa "
            "locus for this hymn (the purāṇa-attributed navagraha hymns are "
            "different texts — Bṛhaddharma Purāṇa UK 11; Brahmāṇḍa Purāṇa "
            "navagrahapīḍāharastotra)."
        ),
    ),
    SourceVerification(
        verification_id="V_BPHS_84_HOMA",
        claim_id="BPHS_84_HOMA",
        status=VerificationStatus.CLAIM_VERIFIED,
        verified_by="cell audit item #18 (2026-10-24)",
        verification_method=VerificationMethod.MANUAL_REVIEW,
        verification_date="2026-10-24",
        verification_notes=(
            "graha-śānti homa block (ch. 84 transcription = printed 85, "
            "vv.21-22) read in both encodings of the same transcription "
            "(.itx ITRANS + .html Devanagari). Nine samidh in graha order "
            "(arka, palāśa, khadira, apāmārga, pippala, udumbara, śamī, dūrvā, "
            "kuśa) and '108 or 28 āhutis' per graha both probed and confirmed "
            "in the span. SINGLE witness: two encodings of one transcription "
            "do not constitute a dual Sanskrit witness, so confidence is "
            "`sanskrit-single` and no independence is claimed. Other lists in "
            "the same chapter are short by one or three items (iconography 8, "
            "naivedya 8, dakṣiṇā 6, japa-count cipher-words 8) and were NOT "
            "registered."
        ),
    ),
)


# ---------------------------------------------------------------------------
# Adopted evidence — BPHS claims that already existed in source_evidence.py
# (SPEC 8) but were invisible to the coverage matrix. Audit item #18.
# They are registered into the SourceRegistry by register_evidence(); they are
# deliberately NOT added to GROUNDING_CLAIMS, or add_claim would raise.
# ---------------------------------------------------------------------------

from .source_evidence import (  # noqa: E402  (adoption block, kept beside PRIORITY users)
    BPHS_84_GRHA_SHANTI_CLAIM as _BPHS_84_CLAIM,
    BPHS_86_AMAVASYA_CLAIM as _BPHS_86_CLAIM,
    BPHS_87_1_3_CLAIM as _BPHS_87_TRIGGER_CLAIM,
    BPHS_87_4_13_PROCEDURE_CLAIM as _BPHS_87_PROCEDURE_CLAIM,
)

ADOPTED_CLAIMS: Tuple[SourceClaim, ...] = (
    _BPHS_84_CLAIM,
    _BPHS_86_CLAIM,
    _BPHS_87_TRIGGER_CLAIM,
    _BPHS_87_PROCEDURE_CLAIM,
)

# ---------------------------------------------------------------------------
# Dual-rank priority policy (audit item #5, user decision 2026-10-23)
# ---------------------------------------------------------------------------
# Explicit priority assignments per claim: (stratum, confidence).
# Rank 1 gate: dual sanskrit witness (sanskrit-verified) — all S1 seeds meet it.

PRIORITY: Dict[str, Tuple[Stratum, Optional[ScripturalConfidence]]] = {
    "BAU_6_4_13_21": (Stratum.SRUTI, ScripturalConfidence.SANSKRIT_VERIFIED),
    "SB_14_9_1": (Stratum.SRUTI, ScripturalConfidence.SANSKRIT_VERIFIED),
    "CHU_5_3_10": (Stratum.SRUTI, ScripturalConfidence.SANSKRIT_VERIFIED),
    "MBH_13_135": (Stratum.ITIHASA_PURANA, ScripturalConfidence.SANSKRIT_VERIFIED),
    "NAVAGRAHA_BIJA": (Stratum.RECEPTION, ScripturalConfidence.MODERN_COMPILATION),
    "NAVAGRAHA_STOTRA": (Stratum.RECEPTION, ScripturalConfidence.SANSKRIT_VERIFIED),
    "BPHS_84_HOMA": (Stratum.VEDANGA, ScripturalConfidence.SANSKRIT_VERIFIED),
    "BPHS_84_JAPA_WITNESSED": (Stratum.VEDANGA, ScripturalConfidence.SANSKRIT_VERIFIED),
    # Five of the nine counts are decoded from the cipher, not stated by any
    # witness — so they cannot inherit the witnessed claim's confidence.
    "BPHS_84_JAPA_CIPHER_DECODED": (Stratum.VEDANGA, ScripturalConfidence.SANSKRIT_SINGLE),
    "BPHS_84_JAPA_UNRESOLVED_DECODE": (Stratum.VEDANGA, ScripturalConfidence.SANSKRIT_SINGLE),
    "BPHS_32_KARAKAS": (Stratum.VEDANGA, ScripturalConfidence.SANSKRIT_SINGLE),
    "BPHS_33_KARAKAMSA_PHALA": (Stratum.VEDANGA, ScripturalConfidence.SANSKRIT_SINGLE),
    "BPHS_84_DANA": (Stratum.VEDANGA, ScripturalConfidence.SANSKRIT_VERIFIED),
    "BG_6_DHYANA": (Stratum.SMRTI, ScripturalConfidence.TRANSLATION_VERIFIED_SINGLE),
    "BG_17_DANA": (Stratum.SMRTI, ScripturalConfidence.TRANSLATION_VERIFIED_SINGLE),
    "BG_9_27_SEVA": (Stratum.SMRTI, ScripturalConfidence.TRANSLATION_VERIFIED_SINGLE),
    "YS_2_46_ASANA": (Stratum.SMRTI, ScripturalConfidence.SANSKRIT_VERIFIED),
    "YS_2_49_PRANAYAMA": (Stratum.SMRTI, ScripturalConfidence.SANSKRIT_SINGLE),
    "YS_2_44_SVADHYAYA": (Stratum.SMRTI, ScripturalConfidence.SANSKRIT_SINGLE),
    "YAJ_3_313_NIYAMAS": (Stratum.SMRTI, ScripturalConfidence.SANSKRIT_SINGLE),
    "MANU_11_212_UPAVASA": (Stratum.SMRTI, ScripturalConfidence.SANSKRIT_SINGLE),
    "MANU_2_189_VRATA": (Stratum.SMRTI, ScripturalConfidence.SANSKRIT_SINGLE),
    "AGNI_109_TIRTHA": (Stratum.ITIHASA_PURANA, ScripturalConfidence.SANSKRIT_SINGLE),
    "GARUDA_1_68_RATNA": (Stratum.ITIHASA_PURANA, ScripturalConfidence.SANSKRIT_SINGLE),
    "HYP_3_6_9_MUDRAS": (Stratum.RECEPTION, ScripturalConfidence.SANSKRIT_SINGLE),
    "GHERANDA_3_MUDRAS": (Stratum.RECEPTION, ScripturalConfidence.SANSKRIT_SINGLE),
    "HYP_1_19_36_ASANA": (Stratum.RECEPTION, ScripturalConfidence.SANSKRIT_SINGLE),
    "GHERANDA_2_1_6_ASANA": (Stratum.RECEPTION, ScripturalConfidence.SANSKRIT_SINGLE),
    # Adopted from source_evidence.py (Santhanam translation + cross-reference)
    "BPHS_84_26_27": (Stratum.VEDANGA, ScripturalConfidence.TRANSLATION_VERIFIED_SINGLE),
    "BPHS_86_1_9": (Stratum.VEDANGA, ScripturalConfidence.TRANSLATION_VERIFIED_SINGLE),
    "BPHS_87_1_3": (Stratum.VEDANGA, ScripturalConfidence.TRANSLATION_VERIFIED_SINGLE),
    "BPHS_87_4_13_PROCEDURE": (Stratum.VEDANGA, ScripturalConfidence.TRANSLATION_VERIFIED_SINGLE),
    "RAM_6_105": (Stratum.ITIHASA_PURANA, ScripturalConfidence.SANSKRIT_VERIFIED),
    "RV_7_59_12": (Stratum.SRUTI, ScripturalConfidence.SANSKRIT_VERIFIED),
    "SBH_2_3_2_9": (Stratum.ITIHASA_PURANA, ScripturalConfidence.SANSKRIT_VERIFIED),
    "SBH_2_3_10": (Stratum.ITIHASA_PURANA, ScripturalConfidence.SANSKRIT_VERIFIED),
    "SBH_2_3_10_PURPORT": (Stratum.RECEPTION, ScripturalConfidence.COMMENTARY_LEVEL),
    "SBH_2_3_11": (Stratum.ITIHASA_PURANA, ScripturalConfidence.SANSKRIT_VERIFIED),
    "BG_7_20": (Stratum.SMRTI, ScripturalConfidence.TRANSLATION_VERIFIED_INDEPENDENT),
    "BG_7_22": (Stratum.SMRTI, ScripturalConfidence.TRANSLATION_VERIFIED_INDEPENDENT),
    "MATSYA_93_13_ADHIDEVATA_SUN": (Stratum.ITIHASA_PURANA, ScripturalConfidence.SANSKRIT_SINGLE),
    "MATSYA_93_13_ADHIDEVATA_MOON": (Stratum.ITIHASA_PURANA, ScripturalConfidence.SANSKRIT_SINGLE),
    "MATSYA_93_13_ADHIDEVATA_MARS": (Stratum.ITIHASA_PURANA, ScripturalConfidence.SANSKRIT_SINGLE),
    "MATSYA_93_13_ADHIDEVATA_MERCURY": (Stratum.ITIHASA_PURANA, ScripturalConfidence.SANSKRIT_SINGLE),
    "MATSYA_93_14_ADHIDEVATA_JUPITER": (Stratum.ITIHASA_PURANA, ScripturalConfidence.SANSKRIT_SINGLE),
    "MATSYA_93_14_ADHIDEVATA_VENUS": (Stratum.ITIHASA_PURANA, ScripturalConfidence.SANSKRIT_SINGLE),
    "MATSYA_93_14_ADHIDEVATA_SATURN": (Stratum.ITIHASA_PURANA, ScripturalConfidence.SANSKRIT_SINGLE),
    "MATSYA_93_14_ADHIDEVATA_RAHU": (Stratum.ITIHASA_PURANA, ScripturalConfidence.SANSKRIT_SINGLE),
    "MATSYA_93_15_ADHIDEVATA_KETU": (Stratum.ITIHASA_PURANA, ScripturalConfidence.SANSKRIT_SINGLE),
    "MATSYA_93_15_16_PRATYADHIDEVATA_GROUP": (Stratum.ITIHASA_PURANA, ScripturalConfidence.SANSKRIT_SINGLE),
    "SHIVA_1_25_RUDRAKSHA": (Stratum.ITIHASA_PURANA, ScripturalConfidence.SANSKRIT_SINGLE),
    "SHIVA_1_18_BHASMA": (Stratum.ITIHASA_PURANA, ScripturalConfidence.SANSKRIT_SINGLE),
    "JP_2_15_VEDA_LORDS": (Stratum.VEDANGA, ScripturalConfidence.TRANSLATION_VERIFIED_SINGLE),
    "AGNI_195_VARA_VRATA": (Stratum.ITIHASA_PURANA, ScripturalConfidence.SANSKRIT_SINGLE),
    "CARAKA_SU_22_LANGHANA": (Stratum.UPAVEDA, ScripturalConfidence.SANSKRIT_SINGLE),
    "SIVASVARODAYA_NADI_GRAHA": (Stratum.AGAMA_TANTRA, ScripturalConfidence.TRANSLATION_VERIFIED_SINGLE),
    "BPHS_84_DHYANA": (Stratum.VEDANGA, ScripturalConfidence.SANSKRIT_SINGLE),
    "BPHS_84_MANTRA_INCIPITS": (Stratum.VEDANGA, ScripturalConfidence.SANSKRIT_SINGLE),
    "YAJ_1_293_311_GRAHA_SHANTI": (Stratum.SMRTI, ScripturalConfidence.SANSKRIT_SINGLE),
}


def rank_claims(claim_ids: Sequence[str]) -> List[str]:
    """Dual-rank ordering: hard strata order first, the confidence enum only
    WITHIN a stratum. Highest rank comes first.

    Raises ValueError on any claim id without an explicit PRIORITY entry
    (statuses are assigned, never inferred).
    """
    missing = [cid for cid in claim_ids if cid not in PRIORITY]
    if missing:
        raise ValueError("no priority assigned for claim(s): {}".format(missing))

    def key(cid: str) -> Tuple[int, int]:
        stratum, confidence = PRIORITY[cid]
        conf = _CONF_ORDER[confidence] if confidence is not None else -1
        return (_STRATUM_RANK[stratum], -conf)

    return sorted(claim_ids, key=key)


# ---------------------------------------------------------------------------
# Conflict registry — surface-conflict + override (audit item #6)
# ---------------------------------------------------------------------------

CONFLICT_TYPES: Set[str] = {"recension-variant", "lineage-vs-text"}

# Conflict-handling policy (user correction 2026-10-23): variants are
# scholarly data, not failures. Manual resolution exists ONLY for
# load-bearing conflicts; everything else is preserved and scoped
# automatically — never merged, never pre-selected.
RESOLUTION_POLICIES: Set[str] = {"preserve-both", "auto-separated", "review-required"}


@dataclass(frozen=True)
class SourceConflict:
    """A TEXT-level conflict the engine never silently resolves."""

    conflict_id: str
    conflict_type: str
    claim_ids: Tuple[str, ...]
    subject: str
    note: str
    policy: str  # explicit per conflict — assigned, never inferred

    def __post_init__(self) -> None:
        if self.conflict_type not in CONFLICT_TYPES:
            raise ValueError(
                "unknown conflict_type: {} (registry: {})".format(
                    self.conflict_type, sorted(CONFLICT_TYPES)
                )
            )
        if self.policy not in RESOLUTION_POLICIES:
            raise ValueError(
                "unknown policy: {} (registry: {})".format(
                    self.policy, sorted(RESOLUTION_POLICIES)
                )
            )


CONFLICTS: Dict[str, SourceConflict] = {
    "CONF_BAU_64_GAURA": SourceConflict(
        conflict_id="CONF_BAU_64_GAURA",
        conflict_type="recension-variant",
        claim_ids=("BAU_6_4_13_21",),
        subject="BAU 6.4.13 closing-hymn word: M 'gaurāḥ' vs K 'śuklaḥ'",
        note=(
            "Load-bearing recension variant (M vs K); first recension-variant "
            "record. Surface both renderings; recension-scoped citing only."
        ),
        policy="preserve-both",
    ),
    "CONF_SB_14_9_1_ATTR": SourceConflict(
        conflict_id="CONF_SB_14_9_1_ATTR",
        conflict_type="recension-variant",
        claim_ids=("SB_14_9_1",),
        subject=(
            "SB 14.9.1 attribute-swap: 'candramā' vs 'diśo 'ṅgārā' in the "
            "svarga fire; K-only loop-closure line; K-add 'rājānam'"
        ),
        note="M/K attribute differences within the five-fires chain.",
        policy="preserve-both",
    ),
    "CONF_SANCTION_VS_TEXT": SourceConflict(
        conflict_id="CONF_SANCTION_VS_TEXT",
        conflict_type="lineage-vs-text",
        claim_ids=("SBH_2_3_10", "SBH_2_3_10_PURPORT", "BG_7_22"),
        subject="demigod-worship grant allocation (verse text vs commentary vs S2 re-anchor)",
        note=(
            "Worked instance from audit item #6: verse 2.3.10 is silent on "
            "demigods; the sanction rule is commentary-level; BG 7.22 is the "
            "S2 grant-allocation re-anchor (once text-audited). Resolution "
            "on record 2026-10-23: demote sanction-rule to commentary-level; "
            "keep 2.3.10 prescriptive (resolved-prescriptive)."
        ),
        policy="review-required",
    ),
}

# Resolution cache (audit item #6: "resolve manually" records an override pair
# and updates the verdict cache). Keys: conflict_id → user resolution text.
VERDICT_OVERRIDES: Dict[str, str] = {
    "CONF_SANCTION_VS_TEXT": (
        "Demote sanction-rule to commentary-level; adopt BG 7.22 as S2 "
        "grant-allocation anchor. (audit item #6, user decision 2026-10-23)"
    ),
}


def add_verdict_override(conflict_id: str, resolution: str) -> str:
    """Record a user override for a KNOWN, review-required conflict.

    Preserve-both / auto-separated conflicts are scoped automatically
    (variants are scholarly data, never pre-selected) — manual resolution
    is reserved for conflicts whose decision changes a user-facing action,
    authority scope, or safety. Raises ValueError otherwise.
    """
    if conflict_id not in CONFLICTS:
        raise ValueError("unknown conflict_id: {}".format(conflict_id))
    if CONFLICTS[conflict_id].policy != "review-required":
        raise ValueError(
            "conflict {} has policy '{}': readings are preserved and "
            "scoped automatically; manual resolution reserved for "
            "review-required conflicts".format(conflict_id, CONFLICTS[conflict_id].policy)
        )
    VERDICT_OVERRIDES[conflict_id] = resolution
    return resolution


def override_applied(conflict_id: str) -> bool:
    return conflict_id in VERDICT_OVERRIDES


# ---------------------------------------------------------------------------
# Registry wiring
# ---------------------------------------------------------------------------

def register_grounding(registry: SourceRegistry) -> SourceRegistry:
    """Register the scripture-grounding sources + claims.

    BG-source records live in ``source_evidence.py`` (frozen); grounding
    claims that cite source_id "BG" need that source registered first, so it
    is pulled in (once) if absent — never duplicated.
    """
    if registry.get_source("BG") is None:
        from .source_evidence import register_evidence

        register_evidence(registry)
    for source in (BAU, SB, CHU, RV, SBH, MBH, GRAHABIJA, RAM, NAVAGRAHASTOTRA, YOGASUTRA, MANU, YAJNAVALKYA, GARUDA, AGNI, CARAKA, JATAKA_PARIJATA, SIVASVARODAYA):
        registry.add_source(source)
    for claim in GROUNDING_CLAIMS:
        registry.add_claim(claim)
    # Verifications stay module-local data (SourceRegistry stores claims only).
    return registry


# ---------------------------------------------------------------------------
# Anchored-cell inventory (audit item #7)
# ---------------------------------------------------------------------------
# The 168-cell matrix is a hypothesis map: cells NOT registered here are
# research-backlog and are never presented to users as supported. Phase 2
# grows this mapping only (data, not code change).

ANCHORED_CELLS: Dict[str, Tuple[str, ...]] = {
    "bau6.4.13-21": ("BAU_6_4_13_21",),
    "sb14.9.1": ("SB_14_9_1", "CHU_5_3_10"),
    "mantra-mahamrityunjaya": ("RV_7_59_12",),
    "mantra-vishnu-sahasranama": ("MBH_13_135",),
    "remedy-navagraha-bija": ("NAVAGRAHA_BIJA",),
    "remedy-graha-shanti-homa": ("BPHS_84_HOMA",),
    "remedy-graha-shanti-japa": (
        "BPHS_84_JAPA_WITNESSED",
        "BPHS_84_JAPA_CIPHER_DECODED",
        "BPHS_84_JAPA_UNRESOLVED_DECODE",
    ),
    "remedy-graha-shanti-dana": ("BPHS_84_DANA",),
    "remedy-chaturdashi-abhisheka": ("BPHS_87_4_13_PROCEDURE",),
    "practice-dhyana-bg6": ("BG_6_DHYANA",),
    "practice-dana-bg17": ("BG_17_DANA",),
    "practice-seva-bg9": ("BG_9_27_SEVA", "YAJ_3_313_NIYAMAS"),
    "practice-asana-ys246": ("YS_2_46_ASANA",),
    "practice-pranayama-ys249": ("YS_2_49_PRANAYAMA",),
    "pranayama-sivasvarodaya": ("SIVASVARODAYA_NADI_GRAHA",),
    "practice-svadhyaya-ys244": ("YS_2_44_SVADHYAYA", "YAJ_3_313_NIYAMAS"),
    "svadhyaya-jp215": ("JP_2_15_VEDA_LORDS",),
    "practice-snana-yaj3313": ("YAJ_3_313_NIYAMAS",),
    "practice-puja-yaj3313": ("YAJ_3_313_NIYAMAS",),
    "practice-upavasa-s2": ("YAJ_3_313_NIYAMAS", "MANU_11_212_UPAVASA"),
    "upavasa-caraka-su22": ("CARAKA_SU_22_LANGHANA",),
    "practice-prayashchitta-s2": ("MANU_11_212_UPAVASA",),
    "practice-vrata-s2": ("MANU_2_189_VRATA",),
    "vrata-agni195": ("AGNI_195_VARA_VRATA",),
    "practice-tirtha-agni109": ("AGNI_109_TIRTHA",),
    "practice-mudra-hatha": ("HYP_3_6_9_MUDRAS", "GHERANDA_3_MUDRAS"),
    "practice-asana-hatha": ("HYP_1_19_36_ASANA", "GHERANDA_2_1_6_ASANA"),
    "remedy-ratna-garu168": ("GARUDA_1_68_RATNA",),
    "remedy-graha-shanti-puja": ("BPHS_84_26_27",),
    "remedy-amavasya-shanti": ("BPHS_86_1_9",),
    "remedy-chaturdashi-shanti": ("BPHS_87_1_3",),
    "remedy-chaturdashi-procedure": ("BPHS_87_4_13_PROCEDURE",),
    "mantra-aditya-hridayam": ("RAM_6_105",),
    "mantra-navagraha-stotra": ("NAVAGRAHA_STOTRA",),
    "sb2.3.2-9-catalog": ("SBH_2_3_2_9",),
    "sb2.3.10": ("SBH_2_3_10",),
    "sb2.3.10-purport": ("SBH_2_3_10_PURPORT",),
    "sb2.3.11": ("SBH_2_3_11",),
    "bg7.20/7.22": ("BG_7_20", "BG_7_22"),
    "jyotisha-chara-karakas": ("BPHS_32_KARAKAS",),
    "jyotisha-karakamsa-phala": ("BPHS_33_KARAKAMSA_PHALA",),
    "devata-matsya-adhidevata": (
        "MATSYA_93_13_ADHIDEVATA_SUN",
        "MATSYA_93_13_ADHIDEVATA_MOON",
        "MATSYA_93_13_ADHIDEVATA_MARS",
        "MATSYA_93_13_ADHIDEVATA_MERCURY",
        "MATSYA_93_14_ADHIDEVATA_JUPITER",
        "MATSYA_93_14_ADHIDEVATA_VENUS",
        "MATSYA_93_14_ADHIDEVATA_SATURN",
        "MATSYA_93_14_ADHIDEVATA_RAHU",
        "MATSYA_93_15_ADHIDEVATA_KETU",
        "MATSYA_93_15_16_PRATYADHIDEVATA_GROUP",
    ),
    "rudraksha-shiva-1-25": ("SHIVA_1_25_RUDRAKSHA",),
    "bhasma-shiva-1-18": ("SHIVA_1_18_BHASMA",),
    "dhyana-bphs84": ("BPHS_84_DHYANA",),
    "mantra-bphs84-incipts": ("BPHS_84_MANTRA_INCIPITS",),
    "mantra-yaj1-grahashanti": ("YAJ_1_293_311_GRAHA_SHANTI",),
    "japa-yaj1-grahashanti": ("YAJ_1_293_311_GRAHA_SHANTI",),
    "homa-yaj1-grahashanti": ("YAJ_1_293_311_GRAHA_SHANTI",),
    "dana-yaj1-grahashanti": ("YAJ_1_293_311_GRAHA_SHANTI",),
    "puja-yaj1-grahashanti": ("YAJ_1_293_311_GRAHA_SHANTI",),
    "snana-yaj1-grahashanti": ("YAJ_1_293_311_GRAHA_SHANTI",),
}


def cell_status(cell_id: str) -> Tuple[str, Tuple[str, ...]]:
    """'anchored' with its claim ids, or 'research-backlog' (never supported)."""
    if cell_id in ANCHORED_CELLS:
        return "anchored", ANCHORED_CELLS[cell_id]
    return "research-backlog", ()


# ---------------------------------------------------------------------------
# Coverage matrix - 23 practice parameters x 6 canonical layers (audit item #16)
# ---------------------------------------------------------------------------
# 16 core parameters (audited vocabulary as first agreed) + 7 practices that
# the app already serves but the vocabulary omitted: ratna, rudraksha, bhasma,
# snana, pranayama, asana, mudra. Grounding a PRACTICE and grounding its
# per-graha assignment are different claims: Yoga-sutra 2.46 anchors asana, and
# says nothing about Saturn.
# Read-only projection of the evidence registry. Nothing here creates a rule,
# remedy or recommendation, and nothing here is a request path.

PRACTICE_PARAMETERS: Tuple[str, ...] = (
    "devata", "mantra", "japa", "puja", "homa", "abhisheka", "dana", "seva",
    "vrata", "upavasa", "tirtha", "snana", "dhyana", "svadhyaya",
    "prayashchitta", "ratna", "rudraksha", "bhasma", "pranayama",
    "asana", "mudra", "cakra", "music",
)
# `muhurta` removed 2026-10-25 (item #30): no text was ever read for it.
# `yantra` and `ausadha` removed 2026-10-26 (item #31): the only source for
# yantra is image-only, and a herb row must never render as advice.

NOT_PARAMETER_SCOPED = "not-parameter-scoped"

# Explicit for every anchored cell: 7 doctrine anchors have no practice
# parameter and must never be forced into a row (audit item #16).
CELL_PARAMETER_MAP: Dict[str, str] = {
    "mantra-mahamrityunjaya": "mantra",
    "mantra-vishnu-sahasranama": "mantra",
    "mantra-aditya-hridayam": "mantra",
    "mantra-navagraha-stotra": "mantra",
    "remedy-navagraha-bija": "japa",
    "remedy-graha-shanti-homa": "homa",
    "remedy-graha-shanti-japa": "japa",
    "remedy-graha-shanti-dana": "dana",
    "remedy-chaturdashi-abhisheka": "abhisheka",
    "practice-dhyana-bg6": "dhyana",
    "practice-dana-bg17": "dana",
    "practice-seva-bg9": "seva",
    "practice-asana-ys246": "asana",
    "practice-pranayama-ys249": "pranayama",
    "pranayama-sivasvarodaya": "pranayama",
    "practice-svadhyaya-ys244": "svadhyaya",
    "svadhyaya-jp215": "svadhyaya",
    "practice-snana-yaj3313": "snana",
    "practice-puja-yaj3313": "puja",
    "practice-upavasa-s2": "upavasa",
    "upavasa-caraka-su22": "upavasa",
    "practice-prayashchitta-s2": "prayashchitta",
    "practice-vrata-s2": "vrata",
    "vrata-agni195": "vrata",
    "practice-tirtha-agni109": "tirtha",
    "practice-mudra-hatha": "mudra",
    "practice-asana-hatha": "asana",
    "remedy-ratna-garu168": "ratna",
    "remedy-graha-shanti-puja": "puja",
    "remedy-amavasya-shanti": "prayashchitta",
    "remedy-chaturdashi-shanti": "prayashchitta",
    "remedy-chaturdashi-procedure": "homa",
    "bau6.4.13-21": NOT_PARAMETER_SCOPED,
    "sb14.9.1": NOT_PARAMETER_SCOPED,
    "sb2.3.2-9-catalog": NOT_PARAMETER_SCOPED,
    "sb2.3.10": NOT_PARAMETER_SCOPED,
    "sb2.3.10-purport": NOT_PARAMETER_SCOPED,
    "sb2.3.11": NOT_PARAMETER_SCOPED,
    "bg7.20/7.22": NOT_PARAMETER_SCOPED,
    "jyotisha-chara-karakas": NOT_PARAMETER_SCOPED,
    "jyotisha-karakamsa-phala": NOT_PARAMETER_SCOPED,
    "devata-matsya-adhidevata": "devata",
    "rudraksha-shiva-1-25": "rudraksha",
    "bhasma-shiva-1-18": "bhasma",
    "dhyana-bphs84": "dhyana",
    "mantra-bphs84-incipts": "mantra",
    "mantra-yaj1-grahashanti": "mantra",
    "japa-yaj1-grahashanti": "japa",
    "homa-yaj1-grahashanti": "homa",
    "dana-yaj1-grahashanti": "dana",
    "puja-yaj1-grahashanti": "puja",
    "snana-yaj1-grahashanti": "snana",
}

CANONICAL_LAYERS: Tuple[str, ...] = (
    "S1 Śruti",
    "S2 Smṛti-Śāstra",
    "S3 Vedāṅga",
    "S4 Upaveda",
    "S5 Āgama-Tantra-Nigama",
    "S6 Reception",
)

# Internal stratum -> user-facing canonical layer (7 -> 6; S2 carries two tiers).
CANONICAL_LAYER_OF: Dict[Stratum, str] = {
    Stratum.SRUTI: "S1 Śruti",
    Stratum.SMRTI: "S2 Smṛti-Śāstra",
    Stratum.ITIHASA_PURANA: "S2 Smṛti-Śāstra",
    Stratum.VEDANGA: "S3 Vedāṅga",
    Stratum.UPAVEDA: "S4 Upaveda",
    Stratum.AGAMA_TANTRA: "S5 Āgama-Tantra-Nigama",
    Stratum.RECEPTION: "S6 Reception",
}

# Per-claim domain override (audit item #16). Empty on purpose: no claim is
# jyotiṣa-tagged yet, so the override is inert — and it must never be applied
# per request, only to claims that carry domain="jyotisha".
CLAIM_DOMAIN: Dict[str, str] = {}
JYOTISHA_DOMAIN_RANK_OVERRIDE: Dict[Stratum, int] = {
    Stratum.SRUTI: 1,
    Stratum.VEDANGA: 2,
    Stratum.SMRTI: 3,
    Stratum.ITIHASA_PURANA: 4,
    Stratum.UPAVEDA: 5,
    Stratum.AGAMA_TANTRA: 6,
    Stratum.RECEPTION: 7,
}


def rank_of(stratum: Stratum, domain: Optional[str] = None) -> int:
    """Rank for a claim's stratum. The jyotiṣa override applies ONLY when the
    claim itself carries domain="jyotisha" (never per request)."""
    if domain == "jyotisha":
        return JYOTISHA_DOMAIN_RANK_OVERRIDE[stratum]
    return _STRATUM_RANK[stratum]


class AdhikaraStatus(str, Enum):
    """Eligibility/authorisation — a different question from verification.

    UNKNOWN is a real state, not a synonym for OPEN: silence about eligibility
    must never be displayed as universal openness.
    """

    OPEN = "open"
    CONDITIONED = "conditioned"
    UNKNOWN = "unknown"
    INITIATION_REQUIRED = "initiation_required"
    GURU_REQUIRED = "guru_required"
    TEMPLE_SPECIFIC = "temple_specific"
    NOT_SUPPORTED = "not_supported"


_ADHIKARA_RANK: Dict[AdhikaraStatus, int] = {
    AdhikaraStatus.OPEN: 0,
    AdhikaraStatus.CONDITIONED: 1,
    AdhikaraStatus.UNKNOWN: 2,
    AdhikaraStatus.INITIATION_REQUIRED: 3,
    AdhikaraStatus.GURU_REQUIRED: 4,
    AdhikaraStatus.TEMPLE_SPECIFIC: 5,
    AdhikaraStatus.NOT_SUPPORTED: 6,
}

# Absent adhikāra = UNKNOWN, never OPEN (audit item #16 follow-up): silence
# about eligibility must not understate restriction.
CLAIM_ADHIKARA: Dict[str, AdhikaraStatus] = {
    # Both haṭha texts restrict transmission, in their own words. HYP 3.9:
    # "gopanīyaṃ prayatnena ... kasyacin naiva vaktavyam" (guard it with effort,
    # never to be spoken to anyone). Gheraṇḍa 3.5 + 3.95-96: not to the
    # deceitful, the faithless, or anyone at random — but to the straightforward,
    # the calm-minded and the guru-devoted. Neither is an open self-serve text,
    # so GURU_REQUIRED rather than CONDITIONED.
    "HYP_3_6_9_MUDRAS": AdhikaraStatus.GURU_REQUIRED,
    "GHERANDA_3_MUDRAS": AdhikaraStatus.GURU_REQUIRED,
}

# Display cap: UNKNOWN may never render as more permissive than CONDITIONED.
_ADHIKARA_DISPLAY_CAP: Dict[AdhikaraStatus, AdhikaraStatus] = {
    AdhikaraStatus.UNKNOWN: AdhikaraStatus.CONDITIONED,
}


def adhikara_of(claim_id: str) -> AdhikaraStatus:
    return CLAIM_ADHIKARA.get(claim_id, AdhikaraStatus.UNKNOWN)


def adhikara_display(status: Optional[AdhikaraStatus]) -> Optional[str]:
    """Rendered label; conservative where the state is unknown. State is never
    mutated — `adhikara_status` keeps the true value."""
    if status is None:
        return None
    return _ADHIKARA_DISPLAY_CAP.get(status, status).value


def claim_metadata(claim_id: str) -> Dict[str, Optional[str]]:
    """Render-time metadata for a claim id: stratum, confidence, adhikara.

    Confidence lives in PRIORITY, not on SourceClaim, so renderers must read it
    from here instead of inferring authority from claim presence.
    """
    priority = PRIORITY.get(claim_id)
    return {
        "claim": claim_id,
        "stratum": priority[0].value if priority else None,
        "confidence": (priority[1].value if priority and priority[1] else None),
        "adhikara": adhikara_display(adhikara_of(claim_id)),
    }


def most_restrictive(statuses: Sequence[AdhikaraStatus]) -> Optional[AdhikaraStatus]:
    """Cell join = the most restrictive adhikāra among its claims; None for an
    empty cell (adhikāra is moot when nothing is surfaced)."""
    if not statuses:
        return None
    return max(statuses, key=lambda s: _ADHIKARA_RANK[s])


_VERIFICATION_RANK: Dict[VerificationStatus, int] = {
    VerificationStatus.REJECTED: -1,
    VerificationStatus.UNVERIFIED: 0,
    VerificationStatus.SOURCE_IDENTIFIED: 1,
    VerificationStatus.LOCATOR_VERIFIED: 2,
    VerificationStatus.CLAIM_VERIFIED: 3,
    VerificationStatus.INDEPENDENTLY_VERIFIED: 4,
}


def _claim_conflicts(claim_ids: Sequence[str]) -> List[str]:
    return [
        conflict.conflict_id
        for conflict in CONFLICTS.values()
        if any(cid in conflict.claim_ids for cid in claim_ids)
    ]


def _primary(claim_ids: Sequence[str]) -> str:
    """Deterministic: lowest rank, then highest confidence, then lexical id."""
    def key(cid: str) -> Tuple[int, int, str]:
        stratum, confidence = PRIORITY[cid]
        conf = _CONF_ORDER[confidence] if confidence is not None else -1
        return (rank_of(stratum, CLAIM_DOMAIN.get(cid)), -conf, cid)

    return min(claim_ids, key=key)


def _cell_status(claim_ids: Sequence[str]) -> str:
    """Cell status rule (audit item #16): conflict first, else the weakest
    VerificationStatus among the cell's claims, else 'no-material-found'."""
    if _claim_conflicts(claim_ids):
        return "conflicting-material"
    if not claim_ids:
        return "no-material-found"
    return min(_verification_of(claim_ids), key=lambda s: _VERIFICATION_RANK[s]).value


# ---------------------------------------------------------------------------
# Cell classification (audit item #21) — every empty cell carries a reason.
#   audited          the cell holds at least one claim
#   no-material      the stratum's corpus does not carry this practice at all
#   blocked-witness  a text family is known but no usable witness is in hand
#   backlog          not yet researched (the honest default)
# ---------------------------------------------------------------------------

NO_MATERIAL_CELLS: Dict[Tuple[str, str], str] = {
    ("cakra", "S2 Smṛti-Śāstra"): "ṣaṭcakra doctrine is tantric/haṭha, not smṛti",
    ("cakra", "S3 Vedāṅga"): "no jyotiṣa-śāstra source for cakra",
    ("cakra", "S4 Upaveda"): "not an upaveda subject",
    ("tirtha", "S1 Śruti"): "pilgrimage is purāṇic/dharmaśāstra, not śruti",
    ("tirtha", "S3 Vedāṅga"): "not a jyotiṣa subject",
    ("bhasma", "S1 Śruti"): "vibhūti doctrine is śaiva āgama/purāṇa",
    ("bhasma", "S4 Upaveda"): "not an upaveda subject",
    ("mudra", "S1 Śruti"): "mudrā as finger-seal is tantric/haṭha, absent from śruti",
    ("asana", "S1 Śruti"): "āsana as a fixed posture is not a śruti subject",
}

# (parameter, canonical layer) -> the text family that would have to be audited.
BLOCKED_WITNESS_CELLS: Dict[Tuple[str, str], str] = {
    ("devata", "S3 Vedāṅga"): "BPHS 3.18 — text defective in every witness so far (item #17)",
    ("mantra", "S5 Āgama-Tantra-Nigama"): "āgama mantra corpus — no edition obtained",
    ("japa", "S1 Śruti"): "Gāyatrī / sandhyā japa (RV 3.62.10)",
    ("japa", "S2 Smṛti-Śāstra"): "purāṇic japa-vidhi",
    ("puja", "S5 Āgama-Tantra-Nigama"): "āgama pūjā paddhati — no edition obtained",
    ("homa", "S1 Śruti"): "Śatapatha-Brāhmaṇa yajña material (SB_14_9_1 is already anchored as doctrine)",
    ("homa", "S2 Smṛti-Śāstra"): "purāṇic homa-vidhi",
    ("abhisheka", "S5 Āgama-Tantra-Nigama"): "kalaśa-abhiṣeka paddhati — no edition obtained",
    ("mudra", "S5 Āgama-Tantra-Nigama"): "aṅguli-mudrā / nyāsa paddhati — no edition obtained (the haṭha cells hold whole-body seals only)",
    ("seva", "S1 Śruti"): "no śruti source for sevā as a practice",
    ("upavasa", "S4 Upaveda"): "Caraka — laṅghana/upavāsa",
    ("tirtha", "S6 Reception"): "regional māhātmya / paddhati",
    ("dhyana", "S1 Śruti"): "upāsana/dhyāna in the Upaniṣads",
    ("svadhyaya", "S1 Śruti"): "svādhyāya in śruti",
    ("ratna", "S6 Reception"): "ratna-śāstra / ratna-parīkṣā literature",
    ("rudraksha", "S1 Śruti"): "Rudrākṣa-jābāla Upaniṣad (minor upaniṣad)",
    ("bhasma", "S5 Āgama-Tantra-Nigama"): "śaiva āgama — no edition obtained",
    ("snana", "S3 Vedāṅga"): "gṛhya/kalpa snāna-vidhi",
    ("pranayama", "S6 Reception"): "HYP / Gheraṇḍa prāṇāyāma chapters",
    ("cakra", "S5 Āgama-Tantra-Nigama"): "ṣaṭcakra sources — no edition obtained",
    ("cakra", "S6 Reception"): "later haṭha/yoga corpus",
    ("music", "S1 Śruti"): "Sāmaveda svarūpa (practice text, not per-graha)",
    ("music", "S4 Upaveda"): "Gāndharvaveda",
    ("music", "S6 Reception"): "graha→rāga assignment (modern reception)",
}


def _classify(parameter: str, layer: str, has_claims: bool) -> Tuple[str, Optional[str]]:
    if has_claims:
        return "audited", None
    key = (parameter, layer)
    if key in NO_MATERIAL_CELLS:
        return "no-material", NO_MATERIAL_CELLS[key]
    if key in BLOCKED_WITNESS_CELLS:
        return "blocked-witness", BLOCKED_WITNESS_CELLS[key]
    return "backlog", "not yet researched"


def coverage_matrix() -> Dict[str, object]:
    """Generate the 23 x 6 coverage grid from the registry (read-only).

    Cell status rule (audit item #16): conflict first, else the weakest
    VerificationStatus among the cell's claims, else 'no-material-found'.
    """
    missing = [cid for cid in ANCHORED_CELLS if cid not in CELL_PARAMETER_MAP]
    extra = [cid for cid in CELL_PARAMETER_MAP if cid not in ANCHORED_CELLS]
    if missing or extra:
        raise ValueError(
            "CELL_PARAMETER_MAP out of sync with ANCHORED_CELLS: missing={} extra={}".format(
                missing, extra
            )
        )

    filled: Dict[Tuple[str, str], List[str]] = {}
    doctrine: List[str] = []
    for cell_id, claim_ids in ANCHORED_CELLS.items():
        parameter = CELL_PARAMETER_MAP[cell_id]
        strata = {PRIORITY[cid][0] for cid in claim_ids}
        if len(strata) != 1:
            raise ValueError(
                "cell {} mixes strata {}: one cell = one stratum".format(
                    cell_id, sorted(s.value for s in strata)
                )
            )
        if parameter == NOT_PARAMETER_SCOPED:
            doctrine.append(cell_id)
            continue
        if parameter not in PRACTICE_PARAMETERS:
            raise ValueError("unknown practice parameter: {}".format(parameter))
        key = (parameter, CANONICAL_LAYER_OF[strata.pop()])
        filled.setdefault(key, []).extend(claim_ids)

    cells: List[Dict[str, object]] = []
    for parameter in PRACTICE_PARAMETERS:
        for layer in CANONICAL_LAYERS:
            claim_ids = filled.get((parameter, layer), [])
            conflicts = _claim_conflicts(claim_ids)
            status = _cell_status(claim_ids)
            strata_present = sorted(
                {PRIORITY[cid][0].value for cid in claim_ids}
            )
            adhikara = most_restrictive([adhikara_of(cid) for cid in claim_ids])
            classification, reason = _classify(parameter, layer, bool(claim_ids))
            cells.append(
                {
                    "parameter": parameter,
                    "canonical_layer": layer,
                    "claims": list(claim_ids),
                    "primary_claim": _primary(claim_ids) if claim_ids else None,
                    "status": status,
                    "adhikara_status": adhikara.value if adhikara else None,
                    "adhikara_display": adhikara_display(adhikara),
                    "classification": classification,
                    "classification_reason": reason,
                    # single field -> list: canonical S2 carries two internal
                    # tiers and the cell must not hide which one filled it
                    "internal_strata": strata_present,
                    "conflicts": conflicts,
                }
            )

    return {
        "parameters": list(PRACTICE_PARAMETERS),
        "canonical_layers": list(CANONICAL_LAYERS),
        "cells": cells,
        "doctrine_anchors": sorted(doctrine),
        "counts": {
            "cells": len(cells),
            "filled": sum(1 for c in cells if c["claims"]),
            "claims": sum(len(c["claims"]) for c in cells),
            "empty": sum(1 for c in cells if not c["claims"]),
            "doctrine_anchors": len(doctrine),
            "distinct_claims": len({cid for c in cells for cid in c["claims"]}),
            "by_classification": {
                name: sum(1 for c in cells if c["classification"] == name)
                for name in ("audited", "no-material", "blocked-witness", "backlog")
            },
        },
    }


def _verification_of(claim_ids: Sequence[str]) -> List[VerificationStatus]:
    by_id = {c.claim_id: c for c in GROUNDING_CLAIMS + ADOPTED_CLAIMS}
    return [by_id[cid].verification_status for cid in claim_ids]


def query(parameter: str, canonical_layer: Optional[str] = None) -> List[Dict[str, object]]:
    """Read-only lookup: which cells hold claims for one practice parameter?

    Returns only cells that actually hold claims — an empty list means 'no
    material found', never 'unsupported but let us suggest something'. No route
    is composed and no status vocabulary is invented here; the caller reads
    each cell's `status`, `adhikara_status` and `conflicts`.
    """
    if parameter not in PRACTICE_PARAMETERS:
        raise ValueError(
            "unknown practice parameter: {} (vocabulary: {})".format(
                parameter, list(PRACTICE_PARAMETERS)
            )
        )
    if canonical_layer is not None and canonical_layer not in CANONICAL_LAYERS:
        raise ValueError(
            "unknown canonical layer: {} (layers: {})".format(
                canonical_layer, list(CANONICAL_LAYERS)
            )
        )
    return [
        cell
        for cell in coverage_matrix()["cells"]
        if cell["parameter"] == parameter
        and cell["claims"]
        and (canonical_layer is None or cell["canonical_layer"] == canonical_layer)
    ]


# ---------------------------------------------------------------------------
# Conflict surfacing (audit item #6: side-by-side, never silently resolved)
# ---------------------------------------------------------------------------

def surface_conflict(conflict_id: str, registry: SourceRegistry) -> List[dict]:
    """Side-by-side payload for a TEXT-level conflict: each competing claim
    with locator-independent policy tags. User override beats computed rank
    and is appended when recorded. Claims themselves are never mutated."""
    if conflict_id not in CONFLICTS:
        raise ValueError("unknown conflict_id: {}".format(conflict_id))
    conflict = CONFLICTS[conflict_id]

    sides = []
    for cid in conflict.claim_ids:
        claim = registry.get_claim(cid)
        if claim is None:
            raise ValueError("conflict cites unregistered claim: {}".format(cid))
        stratum, confidence = PRIORITY[cid]
        sides.append(
            {
                "claim_id": cid,
                "source": claim.source_id,
                "conflict_type": conflict.conflict_type,
                "stratum": stratum.value,
                "confidence": confidence.value if confidence is not None else None,
                "summary": claim.claim_text_or_summary,
                "translation": claim.translation,
                "notes": claim.notes,
                "evidence_status": claim.evidence_status.value,
                "verification_status": claim.verification_status.value,
            }
        )
    if override_applied(conflict_id):
        sides.append({"override": True, "resolution": VERDICT_OVERRIDES[conflict_id]})
    return sides


# ---------------------------------------------------------------------------
# Runnable check (the smallest thing that fails if the logic breaks)
# ---------------------------------------------------------------------------

if __name__ == "__main__":  # self-check, run: py -m vedic_astrology.scripture_grounding
    _reg = register_grounding(SourceRegistry())

    assert _reg.get_source("BG") is not None and _reg.get_source("SBH") is not None
    assert _reg.get_claim("SBH_2_3_11") is not None and _reg.get_claim("BG_7_22") is not None

    _worked = ["SBH_2_3_11", "SBH_2_3_10_PURPORT", "BG_7_22"]
    assert rank_claims(_worked) == ["BG_7_22", "SBH_2_3_11", "SBH_2_3_10_PURPORT"]

    try:
        rank_claims(["NOT_A_CLAIM"])
    except ValueError:
        pass
    else:
        raise AssertionError("assigned-only priority not enforced")

    _sides = surface_conflict("CONF_SANCTION_VS_TEXT", _reg)
    assert [side["claim_id"] for side in _sides[:3]] == [
        "SBH_2_3_10",
        "SBH_2_3_10_PURPORT",
        "BG_7_22",
    ]
    assert _sides[-1] == {
        "override": True,
        "resolution": VERDICT_OVERRIDES["CONF_SANCTION_VS_TEXT"],
    }
    assert _sides[0]["confidence"] == "sanskrit-verified"
    assert _sides[2]["confidence"] == "translation-verified-independent"

    assert surface_conflict("CONF_BAU_64_GAURA", _reg)[0]["conflict_type"] == "recension-variant"
    assert surface_conflict("CONF_BAU_64_GAURA", _reg)[0]["notes"] is not None

    assert CONFLICTS["CONF_BAU_64_GAURA"].policy == "preserve-both"
    assert CONFLICTS["CONF_SB_14_9_1_ATTR"].policy == "preserve-both"
    assert CONFLICTS["CONF_SANCTION_VS_TEXT"].policy == "review-required"
    try:
        add_verdict_override("CONF_BAU_64_GAURA", "pick a winner")
    except ValueError:
        pass
    else:
        raise AssertionError("manual resolution allowed on a preserve-both conflict")
    try:
        SourceConflict(conflict_id="X", conflict_type="bogus", claim_ids=(), subject="", note="", policy="preserve-both")
    except ValueError:
        pass
    else:
        raise AssertionError("conflict_type registry not enforced")
    try:
        SourceConflict(conflict_id="X", conflict_type="recension-variant", claim_ids=(), subject="", note="", policy="bogus")
    except ValueError:
        pass
    else:
        raise AssertionError("resolution-policy registry not enforced")

    _res = add_verdict_override("CONF_SANCTION_VS_TEXT", "sans rule demoted to commentary-level; BG 7.22 = S2 re-anchor")
    assert override_applied("CONF_SANCTION_VS_TEXT") and _res in surface_conflict(
        "CONF_SANCTION_VS_TEXT", _reg
    )[-1]["resolution"]

    try:
        surface_conflict("MISSING", _reg)
    except ValueError:
        pass
    else:
        raise AssertionError("unknown conflict surfaced instead of raising")

    assert cell_status("sb2.3.11") == ("anchored", ("SBH_2_3_11",))
    assert cell_status("cell-not-yet-audited") == ("research-backlog", ())
    assert cell_status("sb2.3.2-9-catalog") == ("anchored", ("SBH_2_3_2_9",))
    assert cell_status("mantra-mahamrityunjaya") == ("anchored", ("RV_7_59_12",))
    assert _reg.get_source("RV") is not None
    assert _reg.get_claim("RV_7_59_12") is not None
    assert rank_claims(["RV_7_59_12", "SBH_2_3_2_9"]) == ["RV_7_59_12", "SBH_2_3_2_9"]
    assert next(v for v in GROUNDING_VERIFICATIONS if v.claim_id == "SBH_2_3_2_9") is not None
    assert next(v for v in GROUNDING_VERIFICATIONS if v.claim_id == "RV_7_59_12") is not None
    assert _reg.get_source("CHU") is not None
    assert _reg.get_claim("CHU_5_3_10") is not None
    assert cell_status("sb14.9.1") == ("anchored", ("SB_14_9_1", "CHU_5_3_10"))
    assert next(v for v in GROUNDING_VERIFICATIONS if v.claim_id == "CHU_5_3_10") is not None
    assert rank_claims(["SB_14_9_1", "CHU_5_3_10"])[0] == "SB_14_9_1"
    assert _reg.get_source("MBH") is not None
    assert _reg.get_claim("MBH_13_135") is not None
    assert cell_status("mantra-vishnu-sahasranama") == ("anchored", ("MBH_13_135",))
    assert next(v for v in GROUNDING_VERIFICATIONS if v.claim_id == "MBH_13_135") is not None
    assert rank_claims(["RV_7_59_12", "MBH_13_135"])[0] == "RV_7_59_12"
    assert _reg.get_source("GRAHABIJA") is not None
    assert _reg.get_claim("NAVAGRAHA_BIJA") is not None
    assert cell_status("remedy-navagraha-bija") == ("anchored", ("NAVAGRAHA_BIJA",))
    assert next(v for v in GROUNDING_VERIFICATIONS if v.claim_id == "NAVAGRAHA_BIJA") is not None
    assert rank_claims(["RV_7_59_12", "NAVAGRAHA_BIJA"])[0] == "RV_7_59_12"
    assert _reg.get_source("RAM") is not None
    assert _reg.get_claim("RAM_6_105") is not None
    assert cell_status("mantra-aditya-hridayam") == ("anchored", ("RAM_6_105",))
    assert next(v for v in GROUNDING_VERIFICATIONS if v.claim_id == "RAM_6_105") is not None
    assert rank_claims(["RV_7_59_12", "RAM_6_105", "NAVAGRAHA_BIJA"]) == [
        "RV_7_59_12",
        "RAM_6_105",
        "NAVAGRAHA_BIJA",
    ]

    assert _reg.get_source("NAVAGRAHASTOTRA") is not None
    assert _reg.get_claim("NAVAGRAHA_STOTRA") is not None
    assert cell_status("mantra-navagraha-stotra") == ("anchored", ("NAVAGRAHA_STOTRA",))
    assert next(v for v in GROUNDING_VERIFICATIONS if v.claim_id == "NAVAGRAHA_STOTRA") is not None
    # S6 caps the rank even at sanskrit-verified: never above an S3/S1 anchor.
    assert rank_claims(["NAVAGRAHA_STOTRA", "RAM_6_105"]) == ["RAM_6_105", "NAVAGRAHA_STOTRA"]

    assert rank_claims(["NAVAGRAHA_STOTRA", "RAM_6_105"]) == ["RAM_6_105", "NAVAGRAHA_STOTRA"]

    # --- coverage matrix (audit item #16) --------------------------------
    assert [s.value for s in Stratum] == [
        "sruti", "smrti_shastra", "itihasa_purana", "vedanga",
        "upaveda", "agama_tantra", "reception",
    ]
    # 7 internal strata -> 6 canonical layers, S2 carrying two tiers
    assert len({CANONICAL_LAYER_OF[s] for s in Stratum}) == 6
    assert CANONICAL_LAYER_OF[Stratum.ITIHASA_PURANA] == CANONICAL_LAYER_OF[Stratum.SMRTI]
    assert set(CELL_PARAMETER_MAP) == set(ANCHORED_CELLS)
    assert len(PRACTICE_PARAMETERS) == 23 and "saṅkalpa" not in PRACTICE_PARAMETERS

    # domain override is per-claim and inert while no claim carries a domain
    assert rank_of(Stratum.VEDANGA, "jyotisha") == 2 and rank_of(Stratum.SMRTI, "jyotisha") == 3
    assert rank_of(Stratum.SMRTI) == 2 and rank_of(Stratum.ITIHASA_PURANA) == 3
    assert CLAIM_DOMAIN == {}

    _m = coverage_matrix()
    assert _m["counts"] == {
        "cells": 138, "filled": 35, "claims": 59, "empty": 103,
        "doctrine_anchors": 9, "distinct_claims": 48,
        "by_classification": {
            "audited": 35, "no-material": 9, "blocked-witness": 21, "backlog": 73,
        },
    }, _m["counts"]

    _by_key = {(c["parameter"], c["canonical_layer"]): c for c in _m["cells"]}
    _s2 = _by_key[("mantra", "S2 Smṛti-Śāstra")]
    assert sorted(_s2["claims"]) == ["MBH_13_135", "RAM_6_105", "YAJ_1_293_311_GRAHA_SHANTI"]
    assert _s2["primary_claim"] == "YAJ_1_293_311_GRAHA_SHANTI"  # smrti outranks itihasa_purana
    assert _s2["internal_strata"] == ["itihasa_purana", "smrti_shastra"]  # tier preserved
    assert _by_key[("japa", "S6 Reception")]["claims"] == ["NAVAGRAHA_BIJA"]
    assert _by_key[("mantra", "S6 Reception")]["claims"] == ["NAVAGRAHA_STOTRA"]
    # first S3 evidence: BPHS graha-śānti homa block
    assert _by_key[("homa", "S3 Vedāṅga")]["claims"] == ["BPHS_84_HOMA", "BPHS_87_4_13_PROCEDURE"]
    assert _by_key[("puja", "S3 Vedāṅga")]["claims"] == ["BPHS_84_26_27"]
    assert _by_key[("prayashchitta", "S3 Vedāṅga")]["claims"] == ["BPHS_86_1_9", "BPHS_87_1_3"]
    assert _by_key[("japa", "S3 Vedāṅga")]["claims"] == [
        "BPHS_84_JAPA_WITNESSED",
        "BPHS_84_JAPA_CIPHER_DECODED",
        "BPHS_84_JAPA_UNRESOLVED_DECODE",
    ]
    # a decoded count must never wear the witnessed claim's confidence
    assert _by_key[("japa", "S3 Vedāṅga")]["status"] == "locator_verified"
    assert _by_key[("dana", "S3 Vedāṅga")]["claims"] == ["BPHS_84_DANA"]
    assert _by_key[("abhisheka", "S3 Vedāṅga")]["claims"] == ["BPHS_87_4_13_PROCEDURE"]
    assert _by_key[("dhyana", "S2 Smṛti-Śāstra")]["claims"] == ["BG_6_DHYANA"]
    assert _by_key[("dana", "S2 Smṛti-Śāstra")]["claims"] == ["BG_17_DANA", "YAJ_1_293_311_GRAHA_SHANTI"]
    assert _by_key[("seva", "S2 Smṛti-Śāstra")]["claims"] == ["BG_9_27_SEVA", "YAJ_3_313_NIYAMAS"]
    assert _by_key[("asana", "S2 Smṛti-Śāstra")]["claims"] == ["YS_2_46_ASANA"]
    assert _by_key[("pranayama", "S2 Smṛti-Śāstra")]["claims"] == ["YS_2_49_PRANAYAMA"]
    assert _by_key[("svadhyaya", "S2 Smṛti-Śāstra")]["claims"] == ["YS_2_44_SVADHYAYA", "YAJ_3_313_NIYAMAS"]
    assert PRIORITY["YS_2_46_ASANA"][1] is ScripturalConfidence.SANSKRIT_VERIFIED
    # one dharmaśāstra verse (Yāj 3.313) anchors five params at once
    assert _by_key[("upavasa", "S2 Smṛti-Śāstra")]["claims"] == [
        "YAJ_3_313_NIYAMAS", "MANU_11_212_UPAVASA",
    ]
    for _param in ("snana", "puja", "vrata", "prayashchitta"):
        assert _by_key[(_param, "S2 Smṛti-Śāstra")]["classification"] == "audited"
    assert _by_key[("tirtha", "S2 Smṛti-Śāstra")]["claims"] == ["AGNI_109_TIRTHA"]
    assert _by_key[("ratna", "S2 Smṛti-Śāstra")]["claims"] == ["GARUDA_1_68_RATNA"]
    assert _reg.get_source("MANU") is not None and _reg.get_source("YAJNAVALKYA") is not None
    assert _reg.get_source("YOGASUTRA") is not None
    assert PRIORITY["BPHS_84_JAPA_WITNESSED"][1] is ScripturalConfidence.SANSKRIT_VERIFIED
    assert PRIORITY["BPHS_84_JAPA_CIPHER_DECODED"][1] is ScripturalConfidence.SANSKRIT_SINGLE
    assert PRIORITY["BPHS_84_JAPA_UNRESOLVED_DECODE"][1] is ScripturalConfidence.SANSKRIT_SINGLE
    assert PRIORITY["BPHS_84_DANA"][1] is ScripturalConfidence.SANSKRIT_VERIFIED
    assert rank_claims(["BPHS_84_HOMA"])[0] == "BPHS_84_HOMA"
    assert PRIORITY["BPHS_84_HOMA"][1] is ScripturalConfidence.SANSKRIT_VERIFIED
    # adopted claims resolve for status, and are not double-registered
    assert _reg.get_claim("BPHS_84_26_27") is not None
    assert _reg.get_claim("BPHS_84_HOMA") is not None
    assert _by_key[("mantra", "S1 Śruti")]["status"] == "claim_verified"
    # weakest-claim rule: an empty cell is honestly empty, never 'verified'
    assert _by_key[("vrata", "S1 Śruti")]["status"] == "no-material-found"
    assert all(c["primary_claim"] is None for c in _m["cells"] if not c["claims"])
    # conflict-first rule, with a doctrine claim that carries one
    assert _claim_conflicts(["SBH_2_3_10"]) == ["CONF_SANCTION_VS_TEXT"]
    # most-restrictive adhikāra join: never understate eligibility
    assert most_restrictive(
        [AdhikaraStatus.OPEN, AdhikaraStatus.GURU_REQUIRED]
    ) == AdhikaraStatus.GURU_REQUIRED
    assert most_restrictive([AdhikaraStatus.OPEN, AdhikaraStatus.UNKNOWN]) == AdhikaraStatus.UNKNOWN
    assert most_restrictive([]) is None
    # absent adhikāra is UNKNOWN, and UNKNOWN never renders as open
    assert adhikara_of("RAM_6_105") == AdhikaraStatus.UNKNOWN
    assert adhikara_display(AdhikaraStatus.UNKNOWN) == "conditioned"
    assert adhikara_display(AdhikaraStatus.OPEN) == "open"
    assert all(
        c["adhikara_display"] != "open" and c["adhikara_display"] is not None
        for c in _m["cells"] if c["claims"]
    ), "a surfaced claim must never display as universally open"
    assert adhikara_of("GHERANDA_3_MUDRAS") == AdhikaraStatus.GURU_REQUIRED
    assert all(
        c["adhikara_status"] is None and c["adhikara_display"] is None
        for c in _m["cells"] if not c["claims"]
    )
    # doctrine anchors stay out of the grid
    assert "sb2.3.10" in _m["doctrine_anchors"] and len(_m["doctrine_anchors"]) == 9

    # --- classification (audit item #21) ---------------------------------
    _cls = _m["counts"]["by_classification"]
    assert _cls == {"audited": 35, "no-material": 9, "blocked-witness": 21, "backlog": 73}
    assert sum(_cls.values()) == 138
    # one claim may serve two parameters (the Chaturdashi procedure: homa + abhiṣeka)
    assert _m["counts"]["distinct_claims"] < _m["counts"]["claims"]
    assert all(c["classification"] for c in _m["cells"])
    assert all(
        c["classification_reason"] for c in _m["cells"] if not c["claims"]
    ), "every empty cell must state a reason"
    assert all(c["classification"] == "audited" for c in _m["cells"] if c["claims"])
    _by_key_c = {(c["parameter"], c["canonical_layer"]): c for c in _m["cells"]}
    assert _by_key_c[("devata", "S3 Vedāṅga")]["classification"] == "blocked-witness"
    assert _by_key_c[("cakra", "S1 Śruti")]["classification"] == "backlog"

    # --- query() (audit item #16 follow-up) ------------------------------
    assert len(query("mantra")) == 4
    assert query("mantra", "S1 Śruti")[0]["claims"] == ["RV_7_59_12"]
    assert query("japa")[0]["parameter"] == "japa"
    assert query("cakra") == []                       # no cakra material registered
    assert len(query("bhasma")) == 1                 # rudraksha/bhasma now sourced (item #32)
    assert len(query("mantra", "S3 Vedāṅga")) == 1   # BPHS 84.17-18 mantra incipits now sourced
    try:
        query("sankalpa")
    except ValueError:
        pass
    else:
        raise AssertionError("unknown parameter accepted by query()")

    print("scripture_grounding self-check: PASS")
