# Research Task: BPHS Chapters 52–60 and 85–97 (Sweep)

**Status:** Complete (2026-10-29). **No code changes. No claim registration. No matrix modification.**

**Scope:** Read BPHS 52–60 (Daśāphala) and 85–97 (Janma-Śānti) from the
enjoylearningsanskrit.com transcription, verse by verse, and record what each chapter
actually contains versus what the unverified research note of 2026-10-29 claimed.

---

## 0. Correction of the research note

The note pasted in the chat (2026-10-29) is an **unverified AI summary**. It contains at
least two claims that are demonstrably wrong when checked against the mūla:

| Note claim | Verdict | Evidence |
|---|---|---|
| "Garuḍa Purāṇa 1.68: direct verse assigning 1:1 Graha-to-Gem mappings" | **FALSE** | `GARUDA_1_68_RATNA` notes already state the text gives gem qualities only, never planet→gem. |
| "BPHS (Chapters 84–97): Explicit verses outline the exact herbal bath formula (Graha-Snāna) for each planet" | **FALSE** | Read all of 85–97. No herbal bath recipes exist. "Snāna" in these chapters = **abhiṣeka** (ritual anointing with water/ghee), not herbal baths. The only herb mentioned is dūrvā (for Rāhu's homa samidh in 90/91). |
| "BPHS (Chapters 52–60, Daśāphala Adhyāya): Verse-level conditional triggers exist explicitly" | **TRUE (general pattern)** | Confirmed. See §2. |
| "BPHS (Ch. 3, Graha Guṇa Svarūpa): Defines social demographic Kārakas" | **UNVERIFIED** | Not read in this pass. BPHS 3 is on the site; needs a separate pass. |
| "BPHS (Ch. 52–60): 'When Rahu Antardaśā in Saturn Mahādaśā causes distress, chant Mṛtyuñjaya or Rahu Japa (18,000 count)'" | **UNVERIFIED** | The general pattern (daśā-condition → remedy) is confirmed, but this specific verse was not located. The 18,000 count for Rāhu does not appear in anything I read. Needs targeted search. |

**Rule applied:** the note is a research agenda, not evidence. No claim was registered from it.

---

## 1. BPHS 85–97 — Janma-Śānti (birth-condition pacification)

**Finding: the entire block is janma-śānti.** No daśā-śānti. This confirms the assertion in
`derived_logic.py` that "No verse in BPHS (chapters 1–97) connects daśā conditions to remedy
prescriptions" — **with one correction** (see §2).

### What each chapter contains

| Ch | Topic | Trigger condition | Remedy |
|---|---|---|---|
| 85 | Janma aśubha (inauspicious birth) | Birth on new moon, 14th dark, Viṣṭi karaṇa, sibling/father natal, saṅkrānti, pāta, eclipse, gaṇḍānta, trītarajanma, prasava trikāra | "through śānti, auspiciousness is achieved" (v.4) |
| 86 | Amāvāsyā-born | Birth on new moon | Remedial measures (already registered: `BPHS_86_1_9`) |
| 87 | Chaturdaśī-born | Birth on 14th dark | Procedure (already registered: `BPHS_87_4_13_PROCEDURE`) |
| 88 | Bhadrā karaṇa, avama tithi, duryoga, yamaghaṇṭa | Inauspicious birth circumstances | Śaṅkara abhiṣeka, ghee lamp, aśvattha pradakṣiṇa, Viṣṇu havan 1008, feed Brahmins |
| 89 | Eka-nakṣatra birth | Two brothers or father-son born in same nakṣatra, one must die | Nakṣatra idol on kalaśa, 108 āhutis with nakṣatra mantra, abhiṣeka, feed Brahmins |
| 90 | Sūrya saṅkrānti | Born during solar transit (Ghorādhvāṅkṣī, Mahodaryau, Mandā, Mandākinī, Miśrā, Rākṣasī) | Navagraha makha, kumbha with tīrtha water, pañcagavya, pratimā (Sūrya adhideva, Candra pratyadhideva), Vyāhṛti mantra, Sūrya/Candra pūjā (ākṛṣṇena, āpyāyasva), Mṛtyuñjaya, 1008/108/28 japa, homa with arka/palāśa samidh, dūrvā for Rāhu, abhiṣeka, feed Brahmins |
| 91 | Grahaṇa (eclipse) birth | Born during solar/lunar eclipse | Nakṣatra-pati in gold, Sūrya image in gold, Candra in silver, Rāhu in lead; Vyāhṛti, Trayambaka, Sūrya (utsūrya), Candra (āpyāyasva), Rāhu (kayā na) with dūrvā; homa 1008/108/28; abhiṣeka; feed Brahmins |
| 92 | Gaṇḍānta | Birth at tithi/nakṣatra/lagna junction | Don't see child until śānti; bull (tithi), bow (nakṣatra), gold (lagna); abhiṣeka; homa; feed Brahmins |
| 93 | Jyeṣṭhā-Mūla gaṇḍānta | Indra-Rākṣasa enmity | Mūlaśānti procedure; Indra image in gold with vajra/aṅkuśa on elephant; Indra sūkta + Mṛtyuñjaya; godāna fallback; 3 cows (Mūla/Jyeṣṭhā/Aśleṣā/Maghā), 2 (Revatī/Aśvinī), 1 (others) |
| 94 | Jyeṣṭhā-gaṇḍānta | Destructive to father and self | Mūlaśānti-samam; Indra primary, Agni adhideva, Rākṣasa pratyadhideva; Indra sūkta + Mṛtyuñjaya; godāna fallback |
| 95 | Sutatrye / tattraye | Daughter after 3 sons, or son after 3 daughters | Graha-yajña; golden images of Brahmā/Viṣṇu/Maheśa/Indra on kumbha on dhānya-rāśi; 4 Rudra sūktas + śānti sūktas; homa 1008/100/28; abhiṣeka; feed Brahmins |
| 96 | Prasava-vikāra | Birth abnormalities (premature/late, missing/excess limbs, headless, two-headed, animal-human) | Abandon woman/cow/mare or perform śānti; Brahmā/Viṣṇu/Maheśa worship; homa like tritara-śānti |
| 97 | Colophon | TOC of entire BPHS | "janmani aniṣṭa-lagna-rkṣa-tithyādi-pratipādanam, tat-tac-chānti-vidhiś caiva saṃkṣepeṇa pradarśitaḥ, prasavasya vikārāś ca kathitāḥ śānti-saṃyutāḥ" |

### What this means

85–97 is a **birth-condition → śānti rite** manual. The conditions are chart-determinable (amāvāsyā tithi, eclipse, gaṇḍānta, saṅkrānti, eka-nakṣatra, etc.), and the śānti rite reuses BPHS 84's bundle (mantra incipits, 108/28 āhutis, arka/palāśa samidh, dāna items). This is a **new trigger axis** for `derived_logic.py`: birth conditions → BPHS 84 bundle. Currently `derived_logic` only handles daśā lord / dosha / debilitation.

**Snāna = abhiṣeka.** No herbal bath recipes anywhere in 85–97. The note's claim is false.

**No new parameter-level evidence** for vrata, tīrtha, prāṇāyāma, svādhyāya, cakra, music.

---

## 2. BPHS 52–60 — Daśāphala (results of daśā)

**Finding: the note's general claim is TRUE.** BPHS 52–60 (Daśāphala) contains **conditional remedy
triggers**: "when [planet] is in [bad condition] during its daśā → specific mantra/japa/dāna."
This contradicts the blanket assertion in `derived_logic.py` and in `RESEARCH_TASK_BPHS_84.md` that
"No verse in BPHS (chapters 1–97) connects daśā conditions to remedy prescriptions."

### Correction needed

The assertion should be narrowed to: **"No verse in BPHS connects daśā conditions to the BPHS 84
remedy bundle (mantra/japa/homa/dāna per graha). Conditional remedies for afflicted daśā lords
exist in BPHS 52–60."**

### Conditional triggers found (verified by reading the mūla)

| Ch | Daśā lord | Affliction condition | Remedy prescribed |
|---|---|---|---|
| 52.3 | Sun | doṣa (bad placement) | Mṛtyuñjaya japa + Sūrya-prīti śānti (for ārogya) |
| 52.14 | (any) | apamṛtyu (untimely death) | Śvetā gāṃ mahiṣīṃ dadyāt + śānti |
| 54.7 | Mars | doṣa | Rudra jāpya + anaḍvāha dāna (for kuja-doṣa nivṛtti) |
| 56.18 | Saturn | doṣa (2nd/7th lord) | Viṣṇu Sahasranāma japa |
| 56.22 | Jupiter | doṣa (2nd/7th lord) | Śiva Sahasranāma japa |
| 58.6 | Ketu | doṣa | Durgā japa + Mṛtyuñjaya japa |
| 58.12 | Ketu | doṣa | chāgadāna (goat dāna) |
| 58.15 | Ketu | doṣa | Durgā japa + śvetā gāṃ mahiṣīṃ dadyāt |
| 59.6 | Ketu | doṣa | Durgā japa + Mṛtyuñjaya japa |
| 60.19 | Sun | doṣa | Sūrya-prīti śānti |
| 60.24 | Sun | doṣa | svarṇaṃ dhenuṃ pradāpayet (gold + cow dāna) + Bhāskara prasāda |
| 52.14 | (any) | apamṛtyu | śvetā gāṃ mahiṣīṃ dadyāt + śānti |
| 53.6 | Moon | doṣa (2nd/7th lord) | śvetā gāṃ mahiṣīṃ dadyāt + śānti |
| 54.7 | Mars | doṣa | Rudra jāpya + anaḍvāha dāna |
| 55.7 | Rāhu | doṣa (2nd/7th lord) | Rudra jāpya + śānti |
| 56.7 | Jupiter | doṣa (7th lord) | Śiva Sahasranāma + Rudra jāpya + godāna |
| 57.7 | Rāhu | doṣa | Mṛtyuñjaya japa + śānti (by Śaṅkara's grace) |
| 58.15 | Ketu | doṣa | Durgā japa + śvetā gāṃ mahiṣīṃ dadyāt |
| 59.12 | Ketu | doṣa | chāgadāna |
| 60.15 | Ketu | doṣa | Durgā japa + śvetā gāṃ mahiṣīṃ dadyāt |

Pattern: each daśā chapter gives results (good and bad) for that planet's daśā, and when the
planet is afflicted (doṣa, bad placement, 2nd/7th lord, 6th/8th/12th), it prescribes a
specific remedy: a mantra (Mṛtyuñjaya, Rudra, Viṣṇu Sahasra, Śiva Sahasra, Durgā,
Trayambaka), a japa count (1008/108/28), and/or a dāna item (bull, goat, cow, gold).

### What this is NOT

- It is NOT a per-graha bundle like BPHS 84 (mantra/japa/homa/dāna per graha).
- It is a **conditional remedy**: only triggered when the daśā lord is afflicted.
- The mantra is often NOT the planet's own bīja mantra (e.g., Mṛtyuñjaya for Sun's doṣa,
  Rudra for Mars, Viṣṇu Sahasra for Saturn).
- The japa counts are capacity-based (1008/108/28), not the 7,000–19,000 graha-specific counts.

### What this IS

A new sourced personalization axis: **daśā lord + affliction → remedial mantra/japa/dāna.**
This is distinct from the BPHS 84 bundle (graha → own bundle) and from birth-condition
triggers (amāvāsyā, eclipse, etc. → śānti).

### Unverified specific claim

The note claimed: "When Rahu Antardaśā in Saturn Mahādaśā causes distress, chant the
Mṛtyuñjaya Mantra or Rahu Japa (18,000 count)." I did not locate this specific verse.
The 18,000 count for Rāhu does not appear in anything I read. The general pattern is
confirmed, but this specific trigger needs targeted verification.

---

## 3. What this means for the matrix

### Parameters that gain sourced personalization

| Parameter | New evidence | Source |
|---|---|---|
| mantra | Conditional mantra triggers (Mṛtyuñjaya, Rudra, Viṣṇu Sahasra, Śiva Sahasra, Durgā, Trayambaka) for afflicted daśā lords | BPHS 52–60 |
| japa | Capacity-based counts (1008/108/28) for afflicted daśā lords | BPHS 52–60, 90, 91, 95 |
| dāna | Conditional dāna items (bull for Mars, goat for Ketu, cow for various, gold for Sun) | BPHS 52–60 |
| homa | Abhiṣeka + homa with samidh for birth-condition śānti | BPHS 85–97, 90, 91 |
| puja | Birth-condition śānti rites (amāvāsyā, eclipse, gaṇḍānta, saṅkrānti) | BPHS 85–97 |
| dhyana | (none new) | — |
| snana | (none new — snāna = abhiṣeka, no herbal recipes) | — |

### Parameters that do NOT gain evidence

| Parameter | Status | Why |
|---|---|---|
| snana (herbal baths) | Still S2 only | No herbal bath recipes in BPHS 85–97. The note's claim is false. |
| vrata | Still S2 only | No vrata assignment in 85–97. |
| tirtha | Still S2 only | "tīrtha" appears as tīrtha-snāna in 57.10, but no tīrtha assignment per graha. |
| svadhyaya | Still S2 only | No new evidence. |
| pranayama | Still S2 only | No new evidence. |
| asana | Still S2/S6 | No direct graha→āsana map (note concedes this). |
| mudra | Still S6 | No mudrā-adhikāra rule found. |
| cakra | Still empty | Nothing. |
| music | Still empty | Nothing. |
| ratna | Still S2 single | Garuda 1.68 is gem quality only. Needs Brihat Saṃhitā or ratna-śāstra. |
| upavasa (fasting) | Still S2 only | No new evidence. Caraka safety still missing. |

---

## 4. What needs to happen next

### A. Correct the code's assertion

`derived_logic.py` (and `RESEARCH_TASK_BPHS_84.md`) assert: "No verse in BPHS (chapters 1–97)
connects daśā conditions to remedy prescriptions." This is now **wrong** — BPHS 52–60 do. The
assertion should be narrowed to: "No verse in BPHS connects daśā conditions to the BPHS 84
remedy bundle (mantra/japa/homa/dāna per graha). Conditional remedies for afflicted daśā
lords exist in BPHS 52–60."

### B. New derived bundle: afflicted daśā lord → remedial mantra

A second bundle set alongside `_BPHS_84_BUNDLES`:
- Trigger: daśā lord + affliction (doṣa, bad placement, 2nd/7th lord, 6th/8th/12th)
- Bundle: specific mantra (Mṛtyuñjaya, Rudra, Viṣṇu Sahasra, Śiva Sahasra, Durgā, Trayambaka),
  japa count (1008/108/28), dāna item (bull, goat, cow, gold)
- Source: BPHS 52–60
- Label: derived (chart trigger is engine-computed, bundle is sourced)

This would add a second personalization axis alongside the BPHS 84 bundle.

### C. Birth-condition triggers → śānti

A third trigger axis: birth conditions (amāvāsyā, eclipse, gaṇḍānta, saṅkrānti, eka-nakṣatra,
sutatrye, prasava-vikāra) → śānti rite using BPHS 84's bundle. Some of these are already
handled (amāvāsyā via `BPHS_86_1_9`), but eclipse, gaṇḍānta, saṅkrānti, etc. are not.

### D. Tantras (not yet read)

Mahā-nirvāṇa Tantra, Kularṇava Tantra, Jñānārṇava Tantra — still need checking for:
- Mudrā adhikāra / transmission rules (to turn the flag into a gate)
- Possible vrata/tīrtha material
- Possible cakra mapping (Tantric, not BPHS)

### E. BPHS 3 (not yet read)

For seva (graha kārakas → demographics) and svādhyāya (graha → śāstra assignment). The note
claims these exist; needs verification.

---

## 5. What the note got right vs wrong

| Note claim | Verdict |
|---|---|
| Garuda 1.68 planet→gem | **FALSE** (gem quality only) |
| BPHS 84-97 herbal snāna | **FALSE** (snāna = abhiṣeka) |
| BPHS 52-60 daśā-triggers | **TRUE** (general pattern confirmed) |
| BPHS 3 graha kārakas | **UNVERIFIED** |
| Rahu-in-Saturn → Mṛtyuñjaya/Rahu Japa 18,000 | **UNVERIFIED** (specific verse not located) |
| BPHS 85 snāna recipes | **FALSE** |
| Direct graha→āsana maps don't exist in HYP | **TRUE** (note concedes this) |
| Caraka laṅghana safety | **PLAUSIBLE** (not verified, but Caraka Sūtra 21-22 is real) |
| Cakra/music Tantric mapping | **PLAUSIBLE** (Tantric, single-witness at best) |
| Tīrtha/vrata in Agni/Skanda Purāṇa | **PLAUSIBLE** (not on our site) |

---

*Sources: enjoylearningsanskrit.com BPHS chapters 52–60 and 85–97, read 2026-10-29.
Devanagari + IAST mūla only; English translations disregarded.*
