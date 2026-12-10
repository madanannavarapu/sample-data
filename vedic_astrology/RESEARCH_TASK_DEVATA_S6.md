# Research Task: Fill devata x S6 (Deity Practice)

**Status:** Planned - no code changes. No matrix modifications. No route changes.

**Goal:** Register verified S6 claims for deity-specific practice material (mantra, dhyana, stotra, puja, upacara, offering procedure) for the nine Adhidevatas already registered from Matsya Purana 93.

**Constraint:** The scripture matrix and `deity_reference` route must NOT be modified.
New claims are added only through the standard registration pipeline. Engine data is never written into S6. Temple manuals and modern practice books are labelled S6 (Reception), never S5.

---

## Target deities (from Matsya Purana 93 Adhidevata mapping)

| graha | Adhidevata (S2, verified) | S6 practice target |
|---|---|---|
| Sun | Isvara (Shiva) | Shiva stotra, dhyana, puja |
| Moon | Uma | Uma/Parvati stotra, dhyana, puja |
| Mars | Skanda (Kartikeya) | Skanda stotra, dhyana, puja, Subrahmanya temple practice |
| Mercury | Hari (Vishnu) | Vishnu stotra, dhyana, puja, Vishnu Sahasranama |
| Jupiter | Brahma | Brahma stotra, dhyana, puja |
| Venus | Shacipati (Indra) | Indra stotra, dhyana, puja |
| Saturn | Yama | Yama stotra, dhyana, puja |
| Rahu | Kala | Kala/Mahakala stotra, dhyana, puja |
| Ketu | Citragupta | Citragupta stotra, dhyana, puja |

---

## Priority 1 - Sources to search (S6 reception)

### Deity stotras (highest value - per-deity, sourced)

| source | text | deity | what to extract |
|---|---|---|---|
| Shiva stotras | Shivanandalahari, Shiva Mahimna Stotra, Lingashtakam | Shiva | mantra, dhyana, stotra verses |
| Uma/Parvati stotras | Uma Maheshvara Stotra, Parvati Stuti | Uma | mantra, dhyana, stotra verses |
| Skanda stotras | Skanda Shashthi Kavacham, Subrahmanya Bhujangam, Shanmukha Kavacham | Skanda | mantra, dhyana, stotra verses |
| Vishnu stotras | Vishnu Sahasranama, Purusha Suktam, Vishnu Dhyana | Vishnu | mantra, dhyana, stotra verses |
| Brahma stotras | Brahma Stuti (from Puranas), Brahma Dhyana | Brahma | mantra, dhyana, stotra verses |
| Indra stotras | Indra Stuti (from Rigveda/Puranas) | Indra | mantra, dhyana, stotra verses |
| Yama stotras | Yama Stuti, Yama Dhyana | Yama | mantra, dhyana, stotra verses |
| Kala stotras | Mahakala Stotra, Kala Bhairava Ashtakam | Kala | mantra, dhyana, stotra verses |
| Citragupta stotras | Citragupta Stuti, Citragupta Dhyana | Citragupta | mantra, dhyana, stotra verses |

### Temple puja paddhati (medium value - procedural)

| source | type | deity | what to extract |
|---|---|---|---|
| Shiva puja paddhati | printed temple manual | Shiva | upacara sequence, puja procedure |
| Subrahmanya puja paddhati | printed temple manual | Skanda | upacara sequence, puja procedure |
| Vishnu puja paddhati | printed temple manual | Vishnu | upacara sequence, puja procedure |
| Devi puja paddhati | printed temple manual | Devi | upacara sequence, puja procedure |

### Regional practice texts (medium value - temple-specific)

| source | type | deity | what to extract |
|---|---|---|---|
| Sthala Purana | regional tradition | various | temple-specific worship, tirtha |
| Kshetra Mahatmya | regional tradition | various | temple-specific worship, tirtha |
| Temple practice manuals | printed | various | puja paddhati, offering procedure |

### Existing S6 sources (already in matrix)

| source | file | content | relevance |
|---|---|---|---|
| Navagraha-stotra | (in scripture_grounding) | per-graha mantras | Already registered at S6 for mantra parameter |
| Hathayogapradipika | hyp.xml | mudra, asana, nada-yoga | Not deity-specific |
| Gherandasamhita | gh.xml | mudra, asana catalogues | Not deity-specific |
| Natyasastra | natya.xml | music origin, dance | Not deity-specific |

---

## Priority 2 - Extraction criteria

For each source, extract ONLY verses/texts that explicitly prescribe:

1. **Mantra** - deity-specific mantra with exact text
2. **Dhyana** - deity-specific meditation verse
3. **Stotra** - deity-specific hymn with exact verses
4. **Puja sequence** - ordered ritual steps for the deity
5. **Upacara** - specific offerings (gandha, pushpa, dhupa, dipa, naivedya, etc.)
6. **Offering procedure** - what to offer, how to offer, when to offer

### What does NOT qualify

- General "worship devas" verses
- Deity descriptions without procedure (e.g., "Shiva is three-eyed")
- Mythological narratives (e.g., "Skanda defeated Tarakasura")
- Graha-to-deity mappings without procedure (these are S2 claims, not S6)
- General stotras that don't name a specific deity

---

## Priority 3 - Registration rules

Each extracted verse/text becomes a separate claim in scripture_grounding.py:

    claim_id = "S6_{DEITY}_{SOURCE}_{VERSE}"   # e.g., S6_SKANDA_SUBRAHMANYA_BHUJANGAM_1
    parameter = "devata"
    canonical_layer = "S6 Reception"
    deity = from the source, not inferred
    graha = null  (ALWAYS null for S6 deity-practice claims)
    source_id = new source entry (or existing if already registered)
    locator = SourceLocator(book=..., chapter=..., verse=..., edition=..., translation=...)
    claim_text_or_summary = verbatim Sanskrit + translation
    language = "Sanskrit" or "Sanskrit+translation"
    verification_status = "claim_verified" (if dual witness) or "claim_single" (if single)
    adhikara_status = "unknown" or "guru_required" (if initiation required)

### Witness rule

- Dual witness (two independent Sanskrit transcriptions): sanskrit-verified
- Single transcription, no second: sanskrit-single
- Translation only, no Sanskrit read: translation-verified-single
- No Sanskrit, no translation: not registered

### Adhikara rule

- If the practice requires mantra initiation -> guru_required
- If the practice is a public worship procedure -> conditioned
- If the practice is descriptive only -> unknown (authorises no practice)

### Critical rule: graha = null

S6 deity-practice claims ALWAYS have graha = null. The claim is about the deity, not the graha. The graha → deity link is established by the S2 Adhidevata claim (Matsya Purana 93). The S6 claim provides practice material for the deity independently.

Do NOT infer a graha link from the deity name. Do NOT register "for Mars, worship Skanda" as an S6 claim. Register "worship Skanda with these upacaras" as an S6 claim.

---

## Priority 4 - Display rules (already enforced by deity_reference)

1. If an S6 deity-practice claim exists for the deity -> display it on the deity page as S6 reception.
2. If no S6 claim -> display: "No verified S6 deity practice registered for this deity."
3. S5 remains: "No verified Agama/S5 worship procedure is registered for this deity."
4. Temple suggestions -> app_curated or s6_reception only, never S5 by default.
5. source_type always shown: scripture_s2 | scripture_s6 | engine | app_curated | s6_reception.

### How it appears in deity_reference

```
Mars
├── Associated deity: Skanda (Kartikeya)
│     Source: scripture_s2 (Matsya Purana 93.13)
├── S3 per-graha claims: japa 10,000; homa khadira; dana bull (BPHS 84)
├── S6 deity practice: Skanda stotra/dhyana/puja (if registered)
│     Source: S6 reception
├── S5: "No verified Agama/S5 worship procedure is registered for this deity."
└── Temples: app-curated (Kukke Subrahmanya, Hanuman temples, Tuesday)
```

---

## Priority 5 - What NOT to do

1. Do NOT modify the deity_reference route or matrix logic.
2. Do NOT write engine data into S6.
3. Do NOT register a general "worship devas" verse as a devata x S6 claim.
4. Do NOT infer a graha link from the deity name. graha = null for all S6 claims.
5. Do NOT label temple manuals or modern practice books as S5.
6. Do NOT increase devata x S6 coverage without a real S6 verse.
7. Do NOT register a stotra that doesn't name the deity explicitly.

---

## Priority 6 - Estimated impact

| outcome | devata x S6 cell | total filled cells | registered S6 claims |
|---|---:|---:|---:|
| No valid verse found | 0 | 26 | 0 new |
| One valid deity-practice verse | 1 | 27 | +1 |
| Nine valid deity-practice verses (one per deity) | 1 | 27 | +9 |

Note: devata x S6 is ONE cell. Nine claims inside it are nine claims, not nine cells.

---

## Priority 7 - First concrete action

1. Search for Skanda/Subrahmanya stotras on GRETIL (Subrahmanya Bhujangam, Shanmukha Kavacham).
2. Search for Vishnu stotras (Vishnu Sahasranama, Purusha Suktam).
3. Search for Shiva stotras (Shivanandalahari, Lingashtakam).
4. For each stotra, verify it names the deity explicitly and prescribes a practice (mantra, dhyana, puja).
5. Register as S6 claims with full locus, Sanskrit text, translation status, witness count, confidence, adhikara.
6. Run self-check and tests.
7. Verify deity_reference shows S6 claims for the relevant deities.

---

## Sources to search (not yet in repo)

| source | type | deity | priority |
|---|---|---|---|
| Subrahmanya Bhujangam | stotra | Skanda | 1 |
| Shanmukha Kavacham | stotra | Skanda | 1 |
| Vishnu Sahasranama | stotra | Vishnu | 2 |
| Shivanandalahari | stotra | Shiva | 3 |
| Lingashtakam | stotra | Shiva | 3 |
| Uma Maheshvara Stotra | stotra | Uma | 4 |
| Yamuna Stotra | stotra | (general) | 5 |
| Brahma Stuti (from Puranas) | stotra | Brahma | 6 |
| Yama Stuti | stotra | Yama | 7 |
| Mahakala Stotra | stotra | Kala | 8 |
| Citragupta Stuti | stotra | Citragupta | 9 |
| Temple puja paddhati (printed) | manual | various | 10 |
| Regional practice texts | manual | various | 11 |

---

## What did NOT change

- No code changes
- No matrix modifications
- No route changes
- devata x S6 coverage remains 0
- devata x S5 coverage remains 0 (negative after GRETIL search)
- devata x S2 coverage is 1 (Matsya Purana 93.13-15)
- Total filled cells: 26
- All 63 tests pass, self-check passes

---

*This is a research task specification, not a code change. No files were modified. The deity_reference route and scripture matrix logic remain untouched. The route will automatically display any S6 claims registered through the standard pipeline.*