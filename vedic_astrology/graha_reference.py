"""Graha reference grid — 9 grahas × 30 correspondence columns.

Data, not code (vedic_astrology/AGENTS.md §4). Every cell carries a source
stratum + confidence from a primary-source cross-check:

- BPHS 3.18 (deities), 3.20 (tattvas), 3.16-17 (complexions) — Santhanam
  translation via archive.org; translator question-marks preserved.
- BPHS 2.5-7 (avatars) — verbatim from two independent archive.org copies.
- Navagrahastotra (Vyasa-attributed) verse order — verified against the
  Navagraha Suktam (sanskritdocuments.org): Sun = verse 1.
- Savitr/Surya kala split — Sayana commentary on the Rig Veda.
- Mudra/chakra/abhisheka/rudraksha — labelled modern or temple-practice:
  the per-planet finger-mudra grid is NOT attested in HYP ch.3 or
  Gheranda ch.3 (classical mudras are whole-body: Mahamudra, Khechari,
  Vajroli); the chakra-graha mapping is 20th-century synthesis whose
  modern sources disagree with each other.

App-backed columns import from constants/remedies at runtime — no data
duplication. Stratum vocabulary: vedic | jyotish-bphs | smriti | puranic |
tantric | hatha-classical | stotra | modern | temple-practice | sangeeta.
"""
from typing import Dict, List, Tuple

from .constants import (NAKSHATRA_LORDS, NAKSHATRA_NAMES, PLANET_GEMSTONES,
                        PLANET_MANTRAS, PLANET_NAMES, Planet)
from .remedies import RemediesDatabase

CELL_KEYS = ("value", "stratum", "confidence", "source")


def _cell(value: str, stratum: str, confidence: str, source: str) -> Dict[str, str]:
    return {"value": value, "stratum": stratum, "confidence": confidence, "source": source}


COLUMN_ORDER: List[Tuple[str, str]] = [
    ("planet", "Graha"),
    ("graha_devata", "Graha Devata (BPHS 3.18)"),
    ("adhi_devata", "Adhi Devata"),
    ("pratyadhidevata", "Pratyadhidevata"),
    ("avatar", "Avatar (BPHS 2.5-7)"),
    ("prakriti_kala", "Prakriti / Kala Form"),
    ("tattva", "Tattva (BPHS 3.20)"),
    ("complexion", "Complexion (BPHS 3.16-17)"),
    ("graha_bija", "Graha Bīja"),
    ("tattva_bija", "Tattva Bīja"),
    ("graha_chant", "Graha Chant"),
    ("devata_chant", "Devata Chant"),
    ("ista_fulfillment", "Desire Granted (karaka domain)"),
    ("raga_aroha", "Rāga / Āroha / Avaroha"),
    ("raga_music", "Rāga (music)"),
    ("special_aspect", "Special Aspect (dṛṣṭi)"),
    ("vara", "Vara (weekday)"),
    ("hora", "Hora"),
    ("pranayama", "Pranayama"),
    ("mudra", "Mudra"),
    ("chakra", "Chakra"),
    ("gemstone", "Gemstone"),
    ("metal", "Metal"),
    ("food", "Food"),
    ("donation", "Donation"),
    ("seva", "Seva"),
    ("temple_visit", "Temple Visit"),
    ("yantra", "Yantra"),
    ("rudraksha", "Rudraksha"),
    ("abhisheka", "Abhisheka"),
    ("stotra_verse", "Navagrahastotra Verse"),
]

_BPHS_DEITY: Dict[Planet, str] = {
    Planet.SUN: "Agni (Fire) — translator-flagged uncertain",
    Planet.MOON: "Varuna (Water)",
    Planet.MARS: "Subrahmanya (Kartikeya)",
    Planet.MERCURY: "Maha Vishnu",
    Planet.JUPITER: "Indra",
    Planet.VENUS: "Shachi Devi",
    Planet.SATURN: "Brahma — translator-flagged uncertain",
    Planet.RAHU: "not in BPHS 3.18 (7 visible planets only)",
    Planet.KETU: "not in BPHS 3.18 (7 visible planets only)",
}

_AVATAR: Dict[Planet, str] = {
    Planet.SUN: "Rama",
    Planet.MOON: "Krishna",
    Planet.MARS: "Narasimha",
    Planet.MERCURY: "Buddha",
    Planet.JUPITER: "Vamana",
    Planet.VENUS: "Parashurama",
    Planet.SATURN: "Kurma",
    Planet.RAHU: "Varaha",
    Planet.KETU: "Matsya",
}

# BPHS 3.20 assigns tattvas to FIVE planets only; the other four are later
# extensions (vedicrishi-style 9-planet table) and must not cite BPHS 3.20.
_TATTVA_BPHS: Dict[Planet, str] = {
    Planet.JUPITER: "space (ākāśa)",
    Planet.SATURN: "air (vāyu)",
    Planet.MARS: "fire (agni)",
    Planet.VENUS: "water (āpas)",
    Planet.MERCURY: "earth (pṛthvi)",
}
_TATTVA_EXT: Dict[Planet, str] = {
    Planet.SUN: "fire (agni) — later extension, not in BPHS 3.20",
    Planet.MOON: "water (āpas) — later extension, not in BPHS 3.20",
    Planet.RAHU: "air (vāyu) — later extension, not in BPHS 3.20",
    Planet.KETU: "fire (agni) — later extension, not in BPHS 3.20",
}

_COMPLEXION: Dict[Planet, str] = {
    Planet.SUN: "blood-red",
    Planet.MOON: "tawny",
    Planet.MARS: "blood-red",
    Planet.MERCURY: "green grass",
    Planet.JUPITER: "tawny",
    Planet.VENUS: "variegated",
    Planet.SATURN: "dark",
    Planet.RAHU: "smoky blue-black",
    Planet.KETU: "smoky",
}

_GRAHA_BIJA: Dict[Planet, str] = {
    Planet.SUN: "Hram (Hrām)",
    Planet.MOON: "Shram (Śrām)",
    Planet.MARS: "Krām (Purohit Darpan / tantric triad) · Kliṃ (kāma-bīja tantric variant)",
    Planet.MERCURY: "Bram (Brām)",
    Planet.JUPITER: "Gram (Grām)",
    Planet.VENUS: "Dram (Drām)",
    Planet.SATURN: "Pram (Prām)",
    Planet.RAHU: "Bhrām (Purohit Darpan / tantric triad) · Rām (short compilation)",
    Planet.KETU: "Srām (Purohit Darpan / tantric triad) · Kem (short compilation)",
}

_TATTVA_BIJA: Dict[Planet, str] = {
    Planet.SUN: "Rām (fire)",
    Planet.MOON: "Yam (air)",
    Planet.MARS: "Rām (fire)",
    Planet.MERCURY: "Lam (earth)",
    Planet.JUPITER: "Om / Ksham (space)",
    Planet.VENUS: "Vam (water)",
    Planet.SATURN: "Kham (space)",
    Planet.RAHU: "Om (space)",
    Planet.KETU: "Ksham (space)",
}

_ADHI: Dict[Planet, str] = {
    Planet.SUN: "Agni",
    Planet.MOON: "not verified this session — modern 3-level scheme varies by source",
    Planet.MARS: "not verified this session — modern 3-level scheme varies by source",
    Planet.MERCURY: "not verified this session — modern 3-level scheme varies by source",
    Planet.JUPITER: "not verified this session — modern 3-level scheme varies by source",
    Planet.VENUS: "not verified this session — modern 3-level scheme varies by source",
    Planet.SATURN: "not verified this session — modern 3-level scheme varies by source",
    Planet.RAHU: "not in the scheme (later addition)",
    Planet.KETU: "not in the scheme (later addition)",
}

_PRATYADHI: Dict[Planet, str] = {
    Planet.SUN: "Shiva — Om Śivāya Namaḥ",
    Planet.MOON: "Gauri/Devi — Om Gauryai Namaḥ",
    Planet.MARS: "Subrahmanya (Kartikeya) — Om Skandāya Namaḥ",
    Planet.MERCURY: "Vishnu — Om Viṣṇave Namaḥ",
    Planet.JUPITER: "Brihaspati — Om Bṛhaspataye Namaḥ",
    Planet.VENUS: "Lakshmi — Om Lakṣmyai Namaḥ",
    Planet.SATURN: "Vishnu — Om Viṣṇave Namaḥ (Brahma variant in some sources)",
    Planet.RAHU: "Durga — Om Durgāyai Namaḥ",
    Planet.KETU: "Ganesha — Om Gaṇeśāya Namaḥ",
}

# Only the solar forms were verified this session (Sayana on Rig Veda;
# 12-names tradition). Other planets carry honest unverified labels.
_KALA: Dict[Planet, str] = {
    Planet.SUN: "Savitr (pre-sunrise) · Surya (sunrise→sunset); forms: Arka (N & E India) · Mitra (Gujarat). Trikāla junction deities: dawn→Savitṛ (Gayatri, RV 3.62.10) · noon→Sūrya (RV 1.115) · dusk→Mitra/Bhaga (RV 3.59) — dusk link interpretive, medium. Process (sandhyāvandana): dawn—bathe around Brahma muhurta (~96 min pre-sunrise), face East, offer arghya as the sun's limb rises, Gayatri 108; noon—face the zenith sun, arghya + short Gayatri; dusk—face West at setting, arghya, close with shanti. Missed the window → offer Prayashchitta Arghya first, then the delayed sandhya. Sources: Apastamba / Āśvalāyana / Baudhāyana Grhya-sutras, Manu ch.2, Parāśara Smriti",
    Planet.MOON: "Soma / Sandhya forms — not verified this session",
    Planet.MARS: "standard name-form — not verified this session",
    Planet.MERCURY: "standard name-form — not verified this session",
    Planet.JUPITER: "standard name-form — not verified this session",
    Planet.VENUS: "standard name-form — not verified this session",
    Planet.SATURN: "standard name-form — not verified this session",
    Planet.RAHU: "standard name-form — not verified this session",
    Planet.KETU: "standard name-form — not verified this session",
}

_SPECIAL_ASPECT: Dict[Planet, str] = {
    Planet.SUN: "none",
    Planet.MOON: "none",
    Planet.MARS: "4th & 8th",
    Planet.MERCURY: "none",
    Planet.JUPITER: "5th & 9th",
    Planet.VENUS: "none",
    Planet.SATURN: "3rd & 7th",
    Planet.RAHU: "none",
    Planet.KETU: "none",
}

_VARA: Dict[Planet, str] = {
    Planet.SUN: "Sunday",
    Planet.MOON: "Monday",
    Planet.MARS: "Tuesday",
    Planet.MERCURY: "Wednesday",
    Planet.JUPITER: "Thursday",
    Planet.VENUS: "Friday",
    Planet.SATURN: "Saturday",
    Planet.RAHU: "Saturday (shared-with-Shani convention)",
    Planet.KETU: "Tuesday (shared-with-Mangal convention)",
}

_HORA_RULE = ("1st hora after its weekday's sunrise; sequence continues "
             "Sun→Venus→Mercury→Moon→Saturn→Jupiter→Mars")

_PRANAYAMA_CLASSICAL: Dict[Planet, str] = {
    Planet.SUN: "Surya Bheda — inhale right nostril, retain, exhale left (~1:4:2)",
    Planet.MOON: "Chandra Bheda — inhale left nostril, retain, exhale right",
}
_PRANAYAMA_MODERN = ("Bhastrika / Ujjayi family — modern per-planet assignment, "
                     "not classically attested per-planet")

_MUDRA_MODERN: Dict[Planet, str] = {
    Planet.SUN: "Surya Mudra — ring finger to thumb",
    Planet.MOON: "Chandrashekhara Mudra — little finger to thumb",
    Planet.MARS: "Shuni Mudra — middle finger to thumb",
    Planet.MERCURY: "Buddhi Mudra — little finger to thumb",
    Planet.JUPITER: "Guru Mudra — index finger to thumb",
    Planet.VENUS: "Shukra Mudra — ring finger to thumb",
    Planet.SATURN: "Shani Mudra — middle finger to thumb",
    Planet.RAHU: "Rahu Mudra — middle finger folded to palm",
    Planet.KETU: "Ketu Mudra — middle finger folded to palm",
}
_MUDRA_SOURCE = ("modern finger-seal tradition — NOT attested in HYP ch.3 or "
                 "Gheranda ch.3 (classical mudrās are whole-body: Mahamudra, "
                 "Khechari, Vajroli)")

_CHAKRA: Dict[Planet, str] = {
    Planet.SUN: "Manipura",
    Planet.MOON: "Ajna",
    Planet.MARS: "Swadhisthana",
    Planet.MERCURY: "Vishuddha",
    Planet.JUPITER: "Anahata",
    Planet.VENUS: "Muladhara",
    Planet.SATURN: "Sahasrara",
    Planet.RAHU: "Kundalini (seat)",
    Planet.KETU: "Ojas / Ajna (variants)",
}

_STOTRA_VERSE: Dict[Planet, str] = {
    Planet.SUN: "Verse 1 (Jāpākusuma-saṅkāśam … Divākaram)",
    Planet.MOON: "Verse 2 (Dadhiśaṅkha-tuṣārābham … Śivamukuṭabhūṣaṇam)",
    Planet.MARS: "Verse 3 (Dharaṇīgarbhasambhūtaṃ … Śaktihastam)",
    Planet.MERCURY: "Verse 4 (Priyaṅgukalikāśyāmaṃ … Saumyam)",
    Planet.JUPITER: "Verse 5 (Devānāṃ ca ṛṣīṇāṃ ca gurum … Bṛhaspatim)",
    Planet.VENUS: "Verse 6 (Himakundamṛṇālābham … Bhārgavam)",
    Planet.SATURN: "Verse 7 (Nīlāñjanasamābhāsaṃ … Śanaiścaram)",
    Planet.RAHU: "Verse 8 (Ardhakāyaṃ mahāvīryaṃ … Rāhum)",
    Planet.KETU: "Verse 9 (Palāśapuṣpasāṅkāśaṃ … Ketum)",
}

_DEVATA_MANTRA: Dict[Planet, str] = {
    Planet.SUN: "Om Sūryāya Namaḥ (adhi-devata form: Om Āgneye Namaḥ)",
    Planet.MOON: "Om Somāya Namaḥ",
    Planet.MARS: "Om Maṅgalāya Namaḥ",
    Planet.MERCURY: "Om Budhāya Namaḥ",
    Planet.JUPITER: "Om Gurave Namaḥ",
    Planet.VENUS: "Om Śukrāya Namaḥ",
    Planet.SATURN: "Om Śanaiścarāya Namaḥ",
    Planet.RAHU: "Om Rāhave Namaḥ",
    Planet.KETU: "Om Ketave Namaḥ",
}

_DEVATA_CHANT_NOTE = ("108 (mālā) or 1,008 (extended sadhana) — temple/modern "
                      "japa convention; no single smriti mandates a count")

_DESIRE_GRANT: Dict[Planet, str] = {
    Planet.SUN: "authority, vitality, recognition, leadership — grace shows as bodily energy, sunlight-confidence, visible public standing",
    Planet.MOON: "peace of mind, emotional ease, public favor — grace shows as restful sleep, fluid moods, a caring public",
    Planet.MARS: "courage, victory over obstacles, protection — grace shows as decisive action, immunity to threats, clean conflict wins",
    Planet.MERCURY: "intelligence, eloquence, commerce, education — grace shows as quick wit, profitable trade, clear speech and writing",
    Planet.JUPITER: "wisdom, wealth, children, dharma — grace shows as guidance received and given, steady prosperity, benevolent expansion",
    Planet.VENUS: "love, marriage, arts, comforts, vehicles — grace shows as harmonious bonds, beauty, sensory ease, luxury without excess",
    Planet.SATURN: "liberation through endurance, late success, karma's harvest — grace shows as patience rewarded, lasting structures built late, earned freedom from burdens",
    Planet.RAHU: "material rise, foreign/tech domains, worldly ambition — grace shows as unconventional ascent and cross-border gains (keep worldly excess in check)",
    Planet.KETU: "moksha, spiritual insight, release from material binds — grace shows as detachment without despair, sudden clear seeing",
}

_CHAKRA_BODY: Dict[Planet, str] = {
    Planet.SUN: "solar plexus · abdomen · digestive fire · eyes",
    Planet.MOON: "third-eye/brow · pituitary · mind · sleep cycles",
    Planet.MARS: "lower abdomen · kidneys · bladder · muscles",
    Planet.MERCURY: "throat · thyroid · larynx · lungs and skin (nervous strain shows here)",
    Planet.JUPITER: "heart · lungs · thymus · liver/growth axis",
    Planet.VENUS: "pelvic floor · reproductive organs · kidneys · skin",
    Planet.SATURN: "crown · brain · bones and joints · nervous system under chronic load",
    Planet.RAHU: "spine axis · autonomic nervous system — unstable mapping, variants",
    Planet.KETU: "medulla/ajna region · ojas — variants across sources",
}

_ABHISHEKA: Dict[Planet, str] = {
    Planet.SUN: "water + red jāpā (hibiscus) flowers; panchamrit optional — fire-nature, avoid excess oil",
    Planet.MOON: "milk + white flowers + rice — cooling",
    Planet.MARS: "panchamrit + red flowers; bitter/cooling herbs after",
    Planet.MERCURY: "raw milk or ghee + tulsi/green herbs",
    Planet.JUPITER: "turmeric or saffron milk + yellow flowers",
    Planet.VENUS: "curd or milk + white flowers + camphor fragrance",
    Planet.SATURN: "sesame oil + til + iron-nail water — Saturday evening",
    Planet.RAHU: "sesame/oil + coconut water + blue-black cloth offering",
    Planet.KETU: "milk + white or ash-grey flowers + sesame",
}

_YANTRA_WORSHIP: Dict[Planet, str] = {
    Planet.SUN: "worship Sunday at madhyāhna (midday); red hibiscus offering",
    Planet.MOON: "worship Monday evening, white flowers and rice",
    Planet.MARS: "worship Tuesday, red flowers and red cloth",
    Planet.MERCURY: "worship Wednesday, green leaves or tulsi",
    Planet.JUPITER: "worship Thursday, yellow flowers and turmeric",
    Planet.VENUS: "worship Friday, white flowers and fragrance",
    Planet.SATURN: "worship Saturday evening, sesame oil, blue-black cloth",
    Planet.RAHU: "worship Saturday, coconut and sesame, blue-black",
    Planet.KETU: "worship Tuesday (or Ketu hora), white-grey flowers, sesame",
}

_DEBILITATION: Dict[Planet, str] = {
    Planet.SUN: "Libra (Tula)",
    Planet.MOON: "Scorpio (Vrishchika)",
    Planet.MARS: "Cancer (Karka)",
    Planet.MERCURY: "Pisces (Meena)",
    Planet.JUPITER: "Capricorn (Makara)",
    Planet.VENUS: "Virgo (Kanya)",
    Planet.SATURN: "Aries (Mesha)",
    Planet.RAHU: "none classically (later texts: Taurus/Scorpio axis)",
    Planet.KETU: "none classically (later texts: Scorpio/Taurus axis)",
}

_RAGA_AROHA: Dict[Planet, str] = {
    Planet.SUN: "Rāga—command, recognition; Āroha—rise via father/government/authority; Avaroha—fall via ego and authoritarian clashes",
    Planet.MOON: "Rāga—comfort, public affection; Āroha—rise via mother, nurturing, public mind; Avaroha—fall via mood swings and attachment",
    Planet.MARS: "Rāga—action, conquest; Āroha—rise via courage, land, command; Avaroha—fall via anger, litigation, injury",
    Planet.MERCURY: "Rāga—knowledge, trade, wit; Āroha—rise via education, business, speech; Avaroha—fall via deceit and miscommunication",
    Planet.JUPITER: "Rāga—dharma, expansion; Āroha—rise via guru, children, wisdom; Avaroha—fall via dogma and guru-delusion",
    Planet.VENUS: "Rāga—love, beauty, pleasure; Āroha—rise via spouse, arts, diplomacy; Avaroha—fall via indulgence",
    Planet.SATURN: "Rāga—service, discipline; Āroha—rise via labor, patience, karma-work; Avaroha—fall via despair and rigidity",
    Planet.RAHU: "Rāga—ambition, novelty, foreign domains; Āroha—rise via unconventional/tech paths; Avaroha—fall via obsession and sudden scandal",
    Planet.KETU: "Rāga—moksha, insight; Āroha—rise via spirituality and research; Avaroha—fall via dissociation and aimlessness",
}

_TEMPLE_VISIT: Dict[Planet, str] = {
    Planet.SUN: "Sūrya shrines — Konark (Odisha), Modhera (Gujarat), Sūrya Pahar (Assam); Sunday sunrise, Ratha Saptami",
    Planet.MOON: "Someshwar/Soma shrines & river ghats (Moon = Śiva's jyoti); Monday evening, Pūrṇimā",
    Planet.MARS: "Subrahmanya shrines (Kukke Subrahmanya) & Hanuman temples; Tuesday",
    Planet.MERCURY: "Vishnu/Budha shrines (Budheswar); Wednesday hora",
    Planet.JUPITER: "Vishnu/Venkateswara & Bṛhaspati shrines; Thursday",
    Planet.VENUS: "Lakshmi shrines — Mahālakshmī Kolhapur, Meenakshi; Friday",
    Planet.SATURN: "Śani shrines — Shani Shingnapur, Tirunallar; Saturday evening",
    Planet.RAHU: "Durga/Kali shrines & Kalabhairav (Ujjain); Saturday, Rahu-kāla",
    Planet.KETU: "Gaṇeśa & Subrahmanya shrines; Tuesday or Ketu-hora",
}

_DESIRE_GOAL: Dict[Planet, str] = {
    Planet.SUN: "Leadership, fame, vitality, father's health",
    Planet.MOON: "Emotional peace, mind clarity, public favor, mother's wellbeing",
    Planet.MARS: "Courage, victory in conflict, property, protection",
    Planet.MERCURY: "Intelligence, commerce, education, clear communication",
    Planet.JUPITER: "Wisdom, wealth, children, dharma guidance",
    Planet.VENUS: "Love, marriage, art, comfort, vehicles",
    Planet.SATURN: "Stability through endurance, delayed success, karma clearing",
    Planet.RAHU: "Foreign/tech rise, ambition, unconventional gains",
    Planet.KETU: "Moksha, spiritual insight, release from binds",
}

_KEY_TEXT: Dict[Planet, str] = {
    Planet.SUN: "Aditya Hṛdayam · Sūrya Aṣṭottara śatānāma",
    Planet.MOON: "Soma Stotra · Śiva Sahasranāma (Moon = Śiva's light)",
    Planet.MARS: "Subrahmanya Bhujangam · Hanumān Chālīsā",
    Planet.MERCURY: "Viṣṇu Sahasranāma · Budha Stotra",
    Planet.JUPITER: "Bṛhaspati Aṣṭakam · Viṣṇu Sahasranāma",
    Planet.VENUS: "Lalitā Sahasranāma · Lakṣmī Stotra",
    Planet.SATURN: "Daśarātha Śani Stotram · Śani Kavacham",
    Planet.RAHU: "Durgā Saptashatī · Rahu Kavacham",
    Planet.KETU: "Gaṇeśa Atharvaśīrṣa · Ketu Kavacham",
}

_RAGA_MUSIC: Dict[Planet, str] = {
    Planet.SUN: "Saurāṣṭram — janya of 17th Melakarta Sūryakāntam · Āroha: S R1 G3 M1 P M1 D2 N3 S · Avaroha: S N3 D2 N2 D2 P M1 G3 R1 S",
    Planet.MOON: "not verified this session — navagraha-rāga lists vary by tradition",
    Planet.MARS: "not verified this session — navagraha-rāga lists vary by tradition",
    Planet.MERCURY: "not verified this session — navagraha-rāga lists vary by tradition",
    Planet.JUPITER: "not verified this session — navagraha-rāga lists vary by tradition",
    Planet.VENUS: "not verified this session — navagraha-rāga lists vary by tradition",
    Planet.SATURN: "not verified this session — navagraha-rāga lists vary by tradition",
    Planet.RAHU: "not verified this session — navagraha-rāga lists vary by tradition",
    Planet.KETU: "not verified this session — navagraha-rāga lists vary by tradition",
}

_SYMPTOM: Dict[Planet, str] = {
    Planet.SUN: "Chronic self-doubt, low energy, lack of recognition, eye issues, authority disputes, friction with father/boss",
    Planet.MOON: "Restlessness, mood swings, disturbed sleep, maternal concerns",
    Planet.MARS: "Anger spikes, conflict or litigation, accidents, sibling friction",
    Planet.MERCURY: "Confusion, miscommunication, business misjudgment, skin/nervous strain",
    Planet.JUPITER: "Stalled wisdom/wealth/children, loss of guidance, ethical confusion",
    Planet.VENUS: "Delayed or strained marriage, relationship friction, comfort deprivation",
    Planet.SATURN: "Chronic delays, heavy burdens, depressive weight, grinding karma",
    Planet.RAHU: "Obsessive ambition, foreign entanglement, sudden rise/fall, addiction patterns",
    Planet.KETU: "Aimlessness, spiritual restlessness, unexplained loss, detachment dysphoria",
}

# Invert NAKSHATRA_LORDS once: graha -> its nakshatras (classical 3-lord ownership).
_LORD_NAKSHATRAS: Dict[Planet, List[str]] = {}
for _nk, _pl in NAKSHATRA_LORDS.items():
    _LORD_NAKSHATRAS.setdefault(_pl, []).append(NAKSHATRA_NAMES[_nk])

SYMPTOM_COLUMNS: List[Tuple[str, str]] = [
    ("symptom", "Human Problem / Symptom"),
    ("graha", "Afflicted Graha"),
    ("tattva_chakra", "Affected Tattva / Chakra"),
    ("triggers", "Probable Rasi / Nakshatra Triggers"),
    ("desire_goal", "Desire / Life Goal"),
    ("vedic_text", "Key Vedic Mantra / Text"),
]


def build_symptoms() -> List[Dict]:
    """9 rows: traditional problem -> afflicted graha associations.

    Interpretive karaka-affliction theory (BPHS/Phaladeepika) — not diagnosis.
    Rasi triggers = classical debilitation sign; nakshatra triggers derived
    from app NAKSHATRA_LORDS (no hand-typed list).
    """
    out: List[Dict] = []
    for pl in Planet:
        tattva_part = (_TATTVA_BPHS[pl].split(" (")[0] if pl in _TATTVA_BPHS
                       else _TATTVA_EXT[pl].split(" (")[0] + " (later scheme)")
        naks = " · ".join(_LORD_NAKSHATRAS.get(pl, [])) or "—"
        out.append({
            "symptom": _SYMPTOM[pl],
            "graha": pl.name.title(),
            "tattva_chakra": "{} · {} (chakra mapping: modern)".format(tattva_part, _CHAKRA[pl]),
            "triggers": "Debilitated in {}; afflicted (6th/8th/12th or natural malefics); own nakshatras: {}".format(
                _DEBILITATION[pl], naks),
            "desire_goal": _DESIRE_GOAL[pl],
            "vedic_text": _KEY_TEXT[pl],
        })
    return out


def _join(items) -> str:
    if not items:
        return "—"
    if isinstance(items, str):
        return items
    return ", ".join(str(i) for i in items)


def build_grid() -> List[Dict]:
    """Return 9 rows (Planet enum order), each with 30 column cells."""
    db = RemediesDatabase()
    rows: List[Dict] = []
    for pl in Planet:
        remedy = db.get_remedy(pl)
        name_en = PLANET_NAMES.get(pl, (pl.name, pl.name.title()))[1]

        if pl in _TATTVA_BPHS:
            tattva = _cell(_TATTVA_BPHS[pl], "jyotish-bphs", "high", "BPHS 3.20")
        else:
            tattva = _cell(_TATTVA_EXT[pl], "modern", "medium", "later 9-planet extension; BPHS 3.20 covers 5 grahas only")

        if pl in _PRANAYAMA_CLASSICAL:
            pranayama = _cell(_PRANAYAMA_CLASSICAL[pl], "hatha-classical", "medium", "HYP pranayama chapter")
        else:
            pranayama = _cell(_PRANAYAMA_MODERN, "modern", "low", "no classical per-planet pranayama attested")

        if pl in (Planet.RAHU, Planet.KETU):
            complexion = _cell(_COMPLEXION[pl], "puranic", "medium", "Puranic iconography (BPHS 3.16-17 covers 7 grahas)")
        else:
            complexion = _cell(_COMPLEXION[pl], "jyotish-bphs", "high", "BPHS 3.16-17")

        if pl in (Planet.SUN, Planet.MOON):
            kala = _cell(_KALA[pl], "vedic", "high", "Sayana on Rig Veda; trikāla sandhyāvandana; 12-names tradition")
        else:
            kala = _cell(_KALA[pl], "modern", "low", "not verified this session")

        if remedy is not None:
            gemstone = _cell("{} ({})".format(PLANET_GEMSTONES[pl].value, remedy.gemstone_details.get("metal", "gold") + " ring"),
                             "jyotish", "high", "PLANET_GEMSTONES + RemediesDatabase")
            metal = _cell(_join(remedy.metals), "classical-remedial", "medium", "RemediesDatabase")
            food = _cell(_join(remedy.foods), "classical-remedial", "medium", "RemediesDatabase")
            donation = _cell(_join(remedy.donations or remedy.charities), "classical-remedial", "medium", "RemediesDatabase")
            seva = _cell(remedy.seva.get("items", "—"), "classical-remedial", "medium", "RemediesDatabase")
            yantra = _cell("{} — {}".format(remedy.yantras.get("items", "—"), _YANTRA_WORSHIP[pl]), "tantric", "medium", "RemediesDatabase + standard yantra-worship convention")
            rudraksha = _cell(remedy.rudraksha.get("items", "—"), "modern", "low", "RemediesDatabase — app itself notes modern Jyotisha convention")
        else:
            fallback = _cell("—", "modern", "low", "RemediesDatabase entry missing")
            gemstone = metal = food = donation = seva = yantra = rudraksha = fallback

        columns = {
            "planet": _cell(name_en, "n/a", "high", "PLANET_NAMES"),
            "graha_devata": _cell(_BPHS_DEITY[pl], "jyotish-bphs", "high", "BPHS 3.18 (Santhanam)"),
            "adhi_devata": _cell(_ADHI[pl], "modern", "low" if pl not in (Planet.SUN,) else "medium", "modern 3-level scheme (vedicrishi, cosmicinsights)"),
            "pratyadhidevata": _cell("{} · 108 (mālā) or 1,008 japa — count = temple convention".format(_PRATYADHI[pl]), "modern", "low" if pl not in (Planet.SUN,) else "medium", "common modern pratyadhidevata scheme (varies across sources); namaskāra mantra + japa count = temple convention"),
            "avatar": _cell(_AVATAR[pl], "puranic", "high", "BPHS 2.5-7 (verbatim)"),
            "prakriti_kala": kala,
            "tattva": tattva,
            "complexion": complexion,
            "graha_bija": _cell(_GRAHA_BIJA[pl], "tantric", "medium", "Tantric bīja convention; lead syllable of PLANET_MANTRAS"),
            "tattva_bija": _cell(_TATTVA_BIJA[pl], "modern", "low", "modern tattva-bīja scheme; assignments vary across sources"),
            "graha_chant": _cell(PLANET_MANTRAS[pl], "modern", "medium", "app PLANET_MANTRAS (modern graha-mantra convention)"),
            "devata_chant": _cell("{} · {}".format(_DEVATA_MANTRA[pl], _DEVATA_CHANT_NOTE), "tantric", "medium", "standard graha namaskāra mantra; count = temple/modern japa convention"),
            "ista_fulfillment": _cell(_DESIRE_GRANT[pl], "jyotish", "medium", "karaka domains (BPHS/Phaladeepika significators), compiled as a desire-grant table - modern rendering. NOT ista-devata and NOT BPHS 29 ista/kasta (JSON key kept for compatibility)"),
            "raga_aroha": _cell(_RAGA_AROHA[pl], "jyotish", "medium", "classical graha-guṇa rāga/āroha/avaroha tradition (BPHS/Saravali graha-lakshana family); compiled rendering"),
            "raga_music": _cell(_RAGA_MUSIC[pl], "sangeeta", "high" if pl == Planet.SUN else "low", "Carnatic raga-lakshana tradition (Suryakantam janya list) — Sun entry + scales verified; other grahas vary by navagraha-rāga source, not verified this session"),
            "special_aspect": _cell(_SPECIAL_ASPECT[pl], "jyotish-bphs", "high", "BPHS special drishti (Mars/Jupiter/Saturn only)"),
            "vara": _cell(_VARA[pl], "jyotish", "high", "standard vara grid (report.py _WEEKDAY_PLANET for the 7)"),
            "hora": _cell(_HORA_RULE, "jyotish", "high", "classical hora sequence"),
            "pranayama": pranayama,
            "mudra": _cell(_MUDRA_MODERN[pl], "modern", "low", _MUDRA_SOURCE),
            "chakra": _cell("{} — {}".format(_CHAKRA[pl], _CHAKRA_BODY[pl]), "modern", "low", "modern synthesis (20th c.) — Frawley and popular sources disagree on every chakra-graha mapping; body regions = popular haṭha-yoga correspondences"),
            "gemstone": gemstone,
            "metal": metal,
            "food": food,
            "donation": donation,
            "seva": seva,
            "temple_visit": _cell(_TEMPLE_VISIT[pl], "temple-practice", "medium", "popular tīrtha/temple convention; temple choice follows the graha's pratyadhidevata/karaka rule"),
            "yantra": yantra,
            "rudraksha": rudraksha,
            "abhisheka": _cell(_ABHISHEKA[pl], "temple-practice", "medium", "Agamic/Puranic ritual tradition (Agni Purana pratishṭhā sections, Saura/Śaiva Agama snāna rules); per-planet material pairing = contemporary temple convention"),
            "stotra_verse": _cell(_STOTRA_VERSE[pl], "stotra", "high", "Navagrahastotra (Vyāsa-attributed, scripture claim NAVAGRAHA_STOTRA — S6 reception, sanskrit-verified text form; audit item #15); order verified against Navagraha Suktam"),
        }
        rows.append({"planet": pl.name, "planet_name": name_en, "columns": columns})
    return rows
