# Scripture-Grounding Design â€” Audit & Policies (research-only)

Source: chant sessions 2026-10 (items #1â€“#7). Nothing here is built. Design layer only.
Companion rules: see `AGENTS.md` in this folder. No agreed rule may be implemented without its audit evidence.

## Conventions

- Shortcodes: **ÅšB** = ÅšrÄ«mad-BhÄgavatam; **SB** = Åšatapatha-BrÄhmaá¹‡a. Full title at first citation in user-facing text.
- Confidence enum (locked, ascending):
  `modern-compilation < commentary-level < translation-verified-single < translation-verified-independent < sanskrit-verified`
- Record model: `TEXT â†’ RECENSION â†’ ANCHOR â†’ CLAIM â†’ EVIDENCE â†’ CONFLICT`. One TEXT record; recension-scoped ANCHORs; dedupe by TEXT, never re-declare.
- Strata (hard, audit item #16): `sruti` (S1) Â· `smrti_shastra` (S2) Â· `itihasa_purana` (S2, ranked below smá¹›ti) Â· `vedanga` (S3, jyotiá¹£a-Å›Ästra class â€” BPHS/Saravali) Â· `upaveda` (S4) Â· `agama_tantra` (S5) Â· `reception` (S6, never promotive). The ordinal is metadata, never part of the id. Pre-#16 prose in this file still says "S3 purÄá¹‡a/purÄá¹‡a-itihÄsa" â€” read those as `itihasa_purana`.

## Item #1 â€” DOB â†’ DESIRE mapping spec v0.1 (delivered as design reference; **recoverable spec MISSING**)

**Amended 2026-10-24:** the entry below is a **pointer, not a specification**. The R1â€“R5 text, their inputs/outputs/precedence, the prohibited-desire list and their BPHS/PhaladÄ«pikÄ anchors exist only in a prior session transcript and are **not recoverable from this repo** (verified: the sole occurrence is the line below). Status: `design-reference: delivered Â· recoverable-spec: missing Â· implementation: blocked Â· registry anchors: absent Â· router integration: blocked`. Do **not** reconstruct R1â€“R5 from memory and do **not** register them as audited â€” a reconstruction is a new research proposal and must be audited against witnesses before use.

Mapping rules R1â€“R5, prohibited-desire list, BPHS/PhaladÄ«pikÄ anchors only. Details per session transcript; engine importable as-is; `web/app.py` untouched.

## Item #2 â€” Brhad-Aranyaka Upanisad 6.4.13â€“21 (dual recension; sanskrit-verified)

- Sources: GRETIL Madhyandina text (kanva in dual-stream analysis) â€” the two recensions were captured side-by-side from the GRETIL completeSB concatenated file and the TITUS paired dump.
- Mapping: Madhyandina = Kanva âˆ’ 1 **within each brahmaá¹‡a block only**; offset direction varies per block â€” never project across blocks.
- Load-bearing variant: `gaurÄá¸¥` â†” `Å›uklaá¸¥` (6.4.13). First `conflict_type: recension-variant` record established here.
- Label correction (standing): BAU 6.4.14â€“18 = "ritual-context conception / offering-quality rites," not "vrata."

## Item #3 â€” SB 14.9.1 five-fires (paÃ±cÄgni-vidyÄ) block (sanskrit-verified, dual edition)

- Sources: GRETIL Madhyandina kÄá¹‡á¸a 14 C-text + TITUS dual-stream dump (pMK/pM/k paired markers).
- Verified spans: five-fires chain (svargalokaâ†’Å›raddhÄâ†’somo rÄjÄ; parjanyaâ†’somaâ†’vá¹›á¹£á¹­iá¸¥; ayam loka / pá¹›thivÄ«â†’vá¹›á¹£á¹­iâ†’anna; puruá¹£aâ†’annaâ†’retaá¸¥; yoá¹£Äâ†’retaá¸¥â†’puruá¹£aá¸¥; sixth fireâ†’puruá¹£o bhÄsvaravaraá¹‡aá¸¥); devÄyana six; pitá¹›yÄá¹‡a; mantha rite = M 14.9.3 = K 6.3 (order-variant).
- Conflict records: `paÃ±cÄgni-attr-swap` (candramÄ â†” diÅ›o 'á¹…gÄrÄ in the svarga fire); local attr-swap in the pá¹›thivÄ« fire.
- K-only loop-closure line: `punaá¸¥ puruá¹£Ägnau hÅ«yante, tato yoá¹£Ägnau jÄyante` (forced back into the puruá¹£a fire, then reborn from the yoá¹£Ä fire); K-add `rÄjÄnam` at parjanya.
- Local assets: `sb14_c.txt` (GRETIL extract) and TITUS dump under tool-output; see session for paths.
- Parallel noted: ChU 5.3â€“5.10 (S6 cross-check only).

## Item #4 â€” Åšrimad-Bhagavata 2.3.10â€“11 four-part audit (2026-10-23)

### Part 1 â€” Sanskrit dual witness (sanskrit-verified)

```
2.3.10   akÄmaá¸¥ sarva-kÄmo vÄ moká¹£a-kÄma udÄra-dhÄ«á¸¥ | tÄ«vreá¹‡a bhakti-yogena yajeta puruá¹£aá¹ param
2.3.11   etÄvÄn eva yajatÄm iha niá¸¥Å›reyasodayaá¸¥ | bhagavaty acalo bhÄvo yad bhÄgavata-saá¹…gataá¸¥
```

Devanagari byte-identical across independent publishers (vedabase.io / gitabase.com / vedabase.cc / vedapath.app).

### Part 2 â€” Edition base

Tagare, *Bhagavata PurÄá¹‡a* (AITM Vol. 7, Motilal 1976; UNESCO series), base text = Venkateswar Press edition with ÅšrÄ«dhara's commentary; Gaudiya lineage NOT independent of the Book 10 PurÄá¹‡a the engine cites from. Classed: **translation-verified-independent** (the citation base sits outside the engine's favoured lineages).

### Part 3 â€” Independent translation (Tagare, verbatim)

- 2.3.10 (Tagare): "He who wishes to have no desire at all, or aspiring after all kinds of enjoyments or longing to have Liberation due to the exaltedness of his intelligence, should intensely propitiate, by the path of devotion, the Perfect Man beyond limitations."
- 2.3.11 (Tagare): "The attainment of the highest good is this much, in the case of the worshippers (of Indra etc.) in this world, but it is in the association of the devotees of the Supreme Lord that unswerving devotion unto the Lord is generated (that leads to Final Beatitude)."
- vedapath.app: own rendering but reprints the favoured-lineage purport verbatim â†’ **not a full second lineage**; used as a partial witness only. Notes: its base Devanagari matches byte-for-byte; treat as secondary partial.

### Part 4 â€” Scope & context

Skandha II, adhyÄya 3, Åšukadevaâ†’ParÄ«ká¹£it. Chapter = "Pure Devotional Service: The Change in Heart." Verses 2â€“9 = desireâ†’deity catalog (Brahma / Indra / PrajÄpaÂ­ti / Maya-DurgÄ / fire-god / VÄsus / Rudras / Aditi / the twelve Adityas / ViÅ›vedevas / SÄdhyas / AÅ›vins / Earth / Sky / Gandharvas / UrvaÅ›Ä« / YajÃ±a-Visnu / Varuá¹‡a / Siva / ParvatÄ« / pitá¹šs / Yaksas / Maruts / Manus / Nirrti / Soma); verse 9 already folds in the exception clause to the Supreme Man; verse 10 universalizes to all three desire-classes; verse 11 = the verdict.
No recension split known for ÅšB (contrast BAU); no recension-variant records required.

### Verdicts

1. **ÅšB 2.3.10 stands as a prescriptive verse-level anchor**: all three desire-classes (akÄma | sarva-kÄma | moká¹£a-kÄma â€” enumerated natively in the verse) should worship the Supreme â†’ `permission_status: resolved-prescriptive`. The verse text says nothing against demigods.
2. **Demote the "demigods grant nothing without Supreme sanction" rule to `commentary-level`.** It lives in the favoured lineage's commentary on 2.3.10, not in verse text.
3. **S2 re-anchor for grant-allocation**: BG 7.20 + 7.22 (Smá¹›ti stratum, text-level) â€” "the fruit the demigod-seeker obtains accrues *by Me alone*." Use 7.22 wherever a verse-level certainty claim is needed.
4. **ÅšB 2.3.11 = verse-level conditional-attainment anchor**: niá¸¥Å›reyasodayaá¸¥ for every worshippers-class (explicitly including the vv.2â€“9 demigod worshippers) arises only via bhÄgavata-saá¹…gat â€” `translation-verified-independent` (two converging lineages).

## Item #5 â€” Versioned priority policy (SETTLED, user decision 2026-10-23)

**Dual-rank**: hard strata order, confidence only within stratum.

| Rank | Stratum | Gate |
|---|---|---|
| 1 | Åšruti / BrÄhmaá¹‡a | dual sanskrit witness required (`sanskrit-verified`) |
| 2 | Smá¹›ti-ÅšÄstra (incl. BG) | text-level witness; recension record if split |
| 3 | PurÄá¹‡a / ItihÄsa | text-level witness |
| 4 | Ä€cÄrya commentary | lineage-labelled, never strata-promotive |

In-rank order = the confidence enum (ascending above). Explicit user-override beats computed rank.

Worked instance: ÅšB 2.3.11 (rank 3, independent translation) outranks the sanction-rule at rank 4; BG 7.22 (rank 2) outranks both for grant-allocation wherever they overlap.

## Item #6 â€” Conflict-resolution policy (SETTLED, user decision 2026-10-23)

**Surface conflict + override button.**

- The engine never silently resolves a TEXT-level conflict; conflicts surface side-by-side with competing anchors, translations, confidence tags.
- User action = "resolve manually": records an override pair (e.g., demote sanction-rule to commentary-level; promote BG 7.22 as S2 anchor) and updates the verdict cache.
- `conflict_type` registry so far: `recension-variant` (BAU K/M class), `lineage-vs-text` (commentary vs verse-text class).

## Item #7 â€” 168-cell matrix: CLOSED as research backlog

Per user ruling (session 2026-10-23): the 168-cell matrix is a **hypothesis map**, never to be shown to users as supported; everything outside audited-anchored cells = research backlog.

**Amended by item #16 (2026-10-24), item #30 (2026-10-25) and item #31 (2026-10-26):** the *user-facing* coverage matrix is **23 practice parameters Ã— 6 canonical layers = 138 generated cells** (16 core + 7 app-served practices; `muhurta`, `yantra` and `ausadha` dropped). The 168-cell shape (28 Ã— 6 research vocabulary) stays the closed hypothesis map and is never rendered. One number, one record: nothing else is a "supported" grid.

**Anchored-cell inventory eligible for engine presentation after items #1â€“4:**

- BAU 6.4.13â€“21 set (K/M recension-mapped, sanskrit-verified)
- SB 14.9.1 five-fires block (dual-edition, sanskrit-verified)
- ÅšB 2.3.10 (prescriptive, three desire-classes)
- ÅšB 2.3.2â€“9 desireâ†’deity catalog (item #9, sanskrit-verified) â€” anchors each desire column value; bg7.20/7.22 grant-allocation and 2.3.11 attainment still apply on top
- ÅšB 2.3.11 (conditional-attainment via bhÄgavata-saá¹…gat)
- BG 7.20 / 7.22 parallels (S2 grant-allocation anchor)

All other cells: **backlog, not supported.**

## Item #8 â€” BG 7.20 / 7.22 four-part audit (2026-10-23, Phase 2)

### Part 1 â€” Sanskrit dual witness (sanskrit-verified text)

```text
7.20  kÄmais tais tair há¹›ta-jÃ±ÄnÄá¸¥ prapadyante 'nya-devatÄá¸¥ | taá¹ taá¹ niyamam ÄsthÄya praká¹›tyÄ niyatÄá¸¥ svayÄ
7.22  sa tayÄ Å›raddhayÄ yuktas tasyÄrÄdhanam Ä«hate | labhate ca tataá¸¥ kÄmÄn mayaiva vihitÄn hi tÄn
```

Dual/quad Devanagari witness: vedabase.io vs shlokam.org (Advaita lineage) for both verses; bhagavadgita.com and gitabhashya.com also agree on 7.22. Differences are orthographic only (visarga `à¤ƒ` vs `:`, verse-number bracketing `à¥¥ à¥¨à¥¦à¥¥` vs `à¥¥ à¥­-à¥¨à¥¦à¥¥`) â€” no phonological or semantic variance.

### Part 2 â€” Edition base

vedabase.io (favoured lineage base text) against shlokam.org / bhagavadgita.com / gitabhashya.com (Advaita and VedÄnta-DeÅ›ika lineage bases). Independent of the favoured lineage. Åšaá¹…kara's 7.22 reading note (`hi tan` vs `hitan` = "beneficent," figurative) is a commentary-level variant observation, not a recension split.

### Part 3 â€” Independent translations captured verbatim

- 7.20 (Sivananda): "Those whose wisdom has been looted away by this or that desire, go to other gods, following this or that rite, led by their own nature."
- 7.22 (Sivananda): "Endued with that faith, he engages in the worship of that DEVATA and from it he obtains his desire-fulfilments; all these being ordained, indeed, by Me (alone)."
- Favoured lineage (vedabase) renderings captured verbatim alongside, for the pairing record.

### Part 4 â€” Scope & context

- 7.20: descriptive verse (the há¹›ta-jÃ±Äna class), **not prescriptive**; it does not evaluate the validity of demigod worship. Any such evaluative claim must cite commentary, never this verse.
- 7.22: **grant-allocation re-anchor confirmed** â€” the fruit accrues by (the Supreme) alone (`mayaiva vihitÄn hi tÄn`). "Cannot award without permission of the Supreme Lord" phrasing is purport/commentary level, never verse-level.
- ÅšrÄ«dhara SwÄmi anchor on 7.22: "All forms are forms of the One Supreme; their worship is the worship of the Supreme; the giver of all rewards is the Supreme."

### Verdicts

1. **BG 7.20 / 7.22 stand as audited S2 (Smá¹›ti) anchors** â€” `translation-verified-independent`, S2 stratum gate satisfied (text-level witness, dual Devanagari). Assigned in `scripture_grounding.py` PRIORITY.
2. **Grant-allocation certainty claims cite BG 7.22 at verse level** (audit item #4 verdict 3, now fully grounded).
3. **Sanction-rule phrasing stays commentary-level** (consistent with audit item #6 / `CONF_SANCTION_VS_TEXT` resolution on record).

## Item #9 â€” ÅšB 2.3.2â€“9 desireâ†’deity catalog audit (2026-10-23, Phase 2)

### Part 1 â€” Sanskrit dual witness (sanskrit-verified)

Devanagari captured for the full block (à¥¥à¥¨à¥¥â€“à¥¥à¥¯à¥¥) from two independent publishers: vedabase.io and vedabase.cc (single-tagate per-verse pages; BBT site page `sb/2/3/2-7/` merges vv 2â€“7 for a shared purport â€” the Devanagari carries individual verse numbers, and Tagare's numbering agrees verse-for-verse). Normalized comparison (whitespace-stripped, visarga unified) over the whole block:

- visarga rendering `à¤¬à¥à¤°à¤¹à¥à¤®à¤£à¤ƒ` vs `à¤¬à¥à¤°à¤¹à¥à¤®à¤£:` (colon transposition) â€” orthographic-only, same class as BG audit item #8.
- verse-number bracketing `à¥¥ à¥¨ à¥¥` vs `à¥¥à¥¨à¥¥` â€” layout only.
- `à¤µà¤¸à¥‚à¤¨à¥ à¤°à¥à¤¦à¥à¤°à¤¾à¤¨à¥` (io, with boundary) vs `à¤µà¤¸à¥‚à¤¨à¥à¤°à¥à¤¦à¥à¤°à¤¾à¤¨à¥` (cc, n+r conjunct) â€” same phonemes, conjunct-encoding difference.
- `à¤¨à¤¿à¤‹à¤°à¥à¤¤à¤¿à¤‚` (io) vs `à¤¨à¤¿à¤°à¥ƒà¤¤à¤¿à¤‚` (cc) â€” cluster-order encodings of the same reading "Nirá¹›ti".
- vedabase.cc drops the vowel sign at 2.3.8 `à¤ªà¤¿à¤¤à¥ƒà¤¨à¥` (prints `à¤ªà¤¿à¤¤à¥à¤¨à¥`) â€” cc-side transcription omission; reading `pitá¹›n` corroborated by vedabase.io + both translations.

**No phonological/semantic variance anywhere in the block.**

### Part 2 â€” Edition base

Tagare, *Bhagavata PurÄá¹‡a* AITM Vol. 7 (Motilal 1976; UNESCO series) â€” same base as item #4, captured verbatim from the local AITM dump (`aitm7.txt`). GRETIL carries no BhagavatapurÄá¹‡a (checked Hellwig mirror index and purana paths â€” absent); vedapath.app/gitabase.com returned 403/404 for ÅšB â€” dual publisher witness = vedabase.io + vedabase.cc as defined for the prior ÅšB cells.

### Part 3 â€” Independent translations captured verbatim (Tagare, vv 2â€“9)

- 2.3.2: "One desirous of the glory of Vedic studies should worship the god Brahma. He who desires to have power and skill of his sense-organs should worship Indra. He who wishes to have progeny should worship Prajapatis (like Daksa)."
- 2.3.3: "He who longs to have prosperity should propitiate the goddess Maya (Durga). One who desires to have personal brilliance should worship the fire-god. One wishing for wealth should worship the eight Vasus. A vigorous person desiring for more strength should propitiate the Rudras."
- 2.3.4: "He who wishes to have ample food and eatables should worship Aditi, while he who desires to attain heaven, should propitiate the sons of Aditi, viz. the twelve Adityas. One desiring to possess a kingdom, should worship the Visvedevas. One aspiring to control his subjects, should worship the SÄdhyas."
- 2.3.5: long lifeâ†’the AÅ›vins; "increase in physical strength"â†’IlÄ (Earth); "permanent firmness in his position"â†’Sky and Earth (rodasÄ« lokamÄtarau).
- 2.3.6: beautiful formâ†’Gandharvas; womenâ†’UrvaÅ›Ä«; overlordshipâ†’Parameá¹£á¹­hin (BrahmÄ).
- 2.3.7: reputation/successâ†’"YajÃ±a i.e. Visnu"; treasuresâ†’"Varuna"; learningâ†’GiriÅ›a (Siva); conjugal felicityâ†’UmÄ (satÄ«m).
- 2.3.8: "One desiring the fourth object counted as Righteousness should worship the Lordâ€¦ continuity of raceâ€¦ worship manes (Pitrs). One who wants protection should worship the Yaksas (Punyajana). One who craves for physical prowess should worship the Maruts."
- 2.3.9: "One desiring a kingdom should worship Manus. One desiring victory over his enemy should worshipâ€¦ Nirrti [rdká¹£asas]. One desiring all types of worldly enjoyments should worship Soma." + close: "(But) who desires freedom from attachment and desires should devote himself unto the Perfect or the Supreme Man."
- Favoured lineage (vedabase.io) renderings captured alongside Synonyms column for the pairing record.

### Part 4 â€” Scope & context

Skandha II, adhyÄya 3, Åšukadevaâ†’ParÄ«ká¹£it (same chapter as item #4). The block IS the desireâ†’deity catalog referred to by item #4 Part 4: one verse-level per-desire assignment; v9's close already folds in the "no-desire â†’ Supreme" exception that v10 universalizes. Engine-facing value: the Desire-axis vocabulary of permission cells (each pair = `desire â†’ deity, ÅšB 2.3.v`).

### Verdicts

1. **ÅšB 2.3.2â€“9 stands as the prescriptive verse-level desireâ†’deity catalog anchor** â€” `sanskrit-verified`, S3 gate satisfied (dual Devanagari witness + independent translation). Registered as claim `SBH_2_3_2_9`, cell `sb2.3.2-9-catalog`.
2. **Translation-class divergences recorded as scholarly data, not conflicts** (preserve both in claim notes): `brahma-varcasa` = "glory of Vedic studies" (Tagare) vs "impersonal brahmajyoti effulgence" (BBT); `indriya-kÄma` = "power/skill of sense-organs" (Tagare) vs "powerful sex" (BBT); BBT 2.3.8 paraphrases `dharma-Ärtha` as "spiritual advancement" while Tagare keeps literal "righteousness" â€” the four sub-mappings (dharma/tantu/raká¹£Ä/ojas) converge with text in both lineages.
3. **Item #5 standing correction RESOLVED**: "Praceta/Varuá¹‡a = translation-variant pair" â€” the TEXT reads `koÅ›a-kÄmaá¸¥ pracetam`; Varuá¹‡a is a translation-level identification BOTH lineages make; never cite "Varuá¹‡a" as verse text. Similarly BBT glosses Nirá¹›ti as "the demons" â€” deity-name vs class-gloss, commentary data.
4. **build_grant_direction import constraint honored**: the catalog feeds which desire column values exist; it does NOT override BG 7.22 for grant-allocation (S2) or 2.3.11 for attainment.

## Item #10 â€” MahÄmá¹›tyuÃ±jaya mantra audit (2026-10-23, Phase 2; S1 anchor cell)

### Part 1 â€” Sanskrit dual Å›ÄkhÄ witness (sanskrit-verified)

Shared span word-for-word identical across two Å›ÄkhÄs / two publishers:

```text
á¹šV 7.59.12 (GRETIL, SÄkala, unaccented saá¹ƒhitÄpÄá¹­ha â€” Van Nooten-Holland ed., Eichler):
  tryambakaá¹ƒ yajÄmahe sugandhim puá¹£á¹­ivardhanam | urvÄrukam iva bandhanÄn má¹›tyor muká¹£Ä«ya mÄmá¹›tÄt ||

VS 3.60 first half (vedapath.app, MÄdhyandina, accented Devanagari):
  à¤¤à¥à¤°à¥à¤¯à¥‘à¤®à¥à¤¬à¤•à¤‚ à¤¯à¤œà¤¾à¤®à¤¹à¥‡ à¤¸à¥à¤—à¥’à¤¨à¥à¤§à¤¿à¤‚ à¤ªà¥à¥‘à¤·à¥à¤Ÿà¤¿à¥’à¤µà¤°à¥à¤§à¥‘à¤¨à¤®à¥ à¥¤ à¤‰à¥’à¤°à¥à¤µà¤¾à¥’à¤°à¥à¥’à¤•à¤®à¤¿à¥‘à¤µà¥’ à¤¬à¤¨à¥à¤§à¥‘à¤¨à¤¾à¤¨à¥à¤®à¥ƒà¥’à¤¤à¥à¤¯à¥‹à¤°à¥à¤®à¥à¥‘à¤•à¥à¤·à¥€à¤¯à¥’ à¤®à¤¾à¤®à¥ƒà¤¤à¤¾à¥‘à¤¤à¥ à¥¤ (identical to á¹šV half)
```

GRETIL byte-verified Unicode (U+1E43 á¹ƒ, U+1E63 á¹£, U+1E6D á¹­, U+1E5B á¹›). Padapatha (vedapath): tryambakam | yajÄmahe | sugandhim | puá¹£á¹­i-vardhanam | urvÄrukam-iva | bandhanÄt | má¹›tyoá¸¥ | muká¹£Ä«ya | mÄ | amá¹›tÄt.

**ÅšÄkhÄ-scope difference (data, not conflict):** VS 3.60 carries the mantra as the FIRST HALF of a two-part yajuá¹£ â€” a second half follows (sugandhiá¹ƒ pativedanam | urvÄrukam iva bandhanÄd ito muká¹£Ä«ya mÄmutaá¸¥) absent from the á¹šV witness; the chanting tradition uses the full two-part form. TS 1.8.6.i parallel is referenced by the tradition but NOT separately verified here (GRETIL VS/TS Saá¹ƒhitÄ = TITUS-locked, "converted not available") â€” TS must NOT be cited at verse level until separately audited.

### Part 2 â€” Edition base

á¹šV: GRETIL input = Van Nooten & Holland (SÄkala); independent of the Yajurveda witness base. VS: vedapath.app (VÄjasaneyÄ« MÄdhyandina; per-verse schema JSON â€” used for ÅšB item #9 as a site, distinct publisher). Two independent transmission streams, different Å›ÄkhÄs.

### Part 3 â€” Independent translations captured verbatim

- Jamison & Brereton (Oxford 2014): "We sacrifice to Tryambaka the fragrant, increaser of prosperity. Like a cucumber from its stem, might I be freed from death, not from deathlessness."
- Griffith (SBE 32, 1897): "We sacrifice to Tryambaka, the sweet-scented, wealth-increasing (Rudra). May I be detached from death, like a gourd from its stem, but not from the immortal."
- SÄyaá¹‡a metadata (wisdomlib RV 7.59.12 page, verbatim): á¹›á¹£i vasiá¹£á¹­ha, devatÄ rudraá¸¥, chandas anuá¹£á¹­up. SÄyaá¹‡a gloss = Tryambaka as triocular Rudra AND an interpretive double (father/triple-deity Brahma-Viá¹£á¹‡u-Rudra via á¹šgvidhÄna) â€” commentary-level data, never promotive.

### Part 4 â€” Scope & context

á¹šV 7.59 is a composite sÅ«kta attributed to Vasiá¹£á¹­ha MaitrÄvaruá¹‡i; per Jamison-Brereton the last four verses (incl. this one) are late additions referencing the SÄkamedha rite, which ends with an oblation to Rudra Tryambaka. The mantra's modern use for graha-Å›Änti/Äyur protection is tradition-level linkage, NOT stated in the verse â€” verse grants only the mantra text itself (`desire-Ñ…Äru` class none; this is a mantra practice-parameter cell).

### Verdicts

1. **á¹šV 7.59.12 stands as the S1 Åšruti mantra practice-parameter anchor** â€” `sanskrit-verified` (dual Å›ÄkhÄ witness satisfied the S1 gate at priority rank 1). Registered as claim `RV_7_59_12`, cell `mantra-mahamrityunjaya`.
2. **remedies.py "Mahamrityunjaya" references ground HERE** (Rahu mantras list; graha-Å›Änti havan tradition). The bespoke per-graha bÄ«ja mantras (e.g. "Om Raam Rahave Namaha") are NOT covered by this cell â€” separate audit needed; today none of them is verse-anchored.
3. **The two-part VS form is the chanting-tradition data**: when the engine surfaces the mantra, it must present the á¹šV verse text; the full two-part chanting form is Å¡ÄkhÄ/tradition data, labelled as such.
4. **No conflict record required**: shared span identical; the Å›ÄkhÄ scope difference is a structural addition recorded in claim notes (preserve-both by default, per policy â€” no manual resolution).

## Item #11 â€” ChÄndogya-Upaniá¹£ad 5.3â€“5.10 five-fires parallel audit (2026-10-23, Phase 2)

### Part 1 â€” Sanskrit dual witness (sanskrit-verified)

- **GRETIL mÅ«la IAST** (`1_sanskr/1_veda/4_upa/chup___u.htm`, span 5.3.1â€“5.10.10 extracted to Temp): all five fire-passages, the fifth-offering verse, both paths and the result verse probed and confirmed:
  - 5.4.1 heaven=agni (sun=samit, rays=dhÅ«ma, day=arcis, moon=aá¹…gÄrÄ, stars=visphuliá¹…ga)
  - 5.5.1 parjanya=agni; 5.6.1 pá¹›thivÄ«=agni; **5.6.2 puruá¹£a=agni** (vÄk, prÄá¹‡a, jihvÄ, caká¹£us, Å›rotra); 5.7.2 yoá¹£Ä=agni (upastha, upamantraá¹‡a, yoni, antaá¸¥, abhinandÄ); 5.8.2 Äpaá¸¥ puruá¹£avacasaá¸¥ â†’ garbha
  - devÄyÄna 5.9.2â€“5.10.1 (arcisâ†’ahaá¸¥â†’ÄpÅ«ryamÄá¹‡apaká¹£aâ†’á¹£aá¸-udanâ†’saá¹ƒvatsaraâ†’Ädityaâ†’candraâ†’vidyutâ†’amÄnava-puruá¹£aâ†’brahma); pitá¹›yÄá¹‡a 5.10.2â€“5.10.5 (dhÅ«maâ†’rÄtriâ†’aparapaká¹£aâ†’á¹£aá¸-daká¹£iá¹‡aâ†’pitá¹›lokaâ†’ÄkÄÅ›aâ†’somo rÄjÄâ†’yavÄtsaá¹ƒpÄtaâ†’rainâ†’grains; durniá¹£prapataram)
  - result verse GRETIL 5.10.9: 'atha ha ya etÄn evaá¹ƒ paÃ±cÄgnÄ«n veda na saha tair apy Äcaran pÄpmanÄ lipyate | Å›uddhaá¸¥ pÅ«taá¸¥ puá¹‡yaloko bhavati'
- **Second witness: wisdomlib Devanagari per-verse** (Motilal Banarsidass / Swami Lokeswarananda ed.) â€” 5.4.1, 5.7.1, 5.10.1-2 captured verbatim incl. Devanagari; no substantive variance.
- **Edition numbering variance (data, not conflict):** from GRETIL 5.6.2 onward the commentary-based khaá¹‡á¸a numbering is +1 (GRETIL 5.6.2 = commentary 5.7.1; GRETIL 5.7.2 = commentary 5.8.1; GRETIL 5.9.2 + 5.10.1 = commentary 5.10.1â€“2). Locators cite GRETIL numbering.

### Part 2 â€” Independent translation captured verbatim

Swami Lokeswarananda (Motilal Banarsidass, via wisdomlib): 5.4.1 "O Gautama, heaven is the [sacrificial] fireâ€¦"; 5.7.1 "O Gautama, man is the [sacrificial] fire; speech is his fuel; prÄá¹‡a is the smokeâ€¦"; 5.10.1-2 "â€¦someone, not human, receives them and leads them to brahmaloka. This is the path of the gods." (full verbatim quotes in claim `CHU_5_3_10.translation`).

### Part 3 â€” Cross-check vs the anchored SB 14.9.1 chain

Five-fire ORDER identical (heavenâ†’parjanyaâ†’pá¹›thivÄ«â†’puruá¹£aâ†’yoá¹£Ä), fire-parts mapping (samit/dhÅ«ma/arcis/aá¹…gÄra/visphuliá¹…ga) identical in every fire, devÄyÄna/pitá¹›yÄá¹‡a outcomes identical; GRETIL 5.9.1 carries the return-to-the-fires passage corresponding to the SB KÄá¹‡va loop-closure line. Never promoted over the SB anchor â€” parallel only.

### Verdicts

1. **The five-fires chain is now dual-witness(â‰¥2)/dual-source at S1**: claim `CHU_5_3_10` registered (S1, sanskrit-verified), verification `V_CHU_5_3_10`; cell `sb14.9.1` carries BOTH claims (`SB_14_9_1` + `CHU_5_3_10`).
2. **Item #3's "S6 cross-check only" flag upgraded**: the parallel is Åšruti-audited in its own right; role stays cross-check (never promotive over the SB anchor).
3. **No conflict record required**: numbering split-variance only (recorded as data).
4. **Failure-mode note**: two initial Sanskrit probes "failed" purely because probe strings ignored visarga `á¸¥` in normalized matching and assumed the commentary numbering â€” fixed by checking the raw span before concluding anything about the text.

## Item #12 â€” MahÄbhÄrata Viá¹£á¹‡usahasranÄma anchor (2026-10-24, Phase 2)

### Part 1 â€” Sanskrit dual witness (sanskrit-verified)

- **GRETIL mÅ«la IAST** (`2_epic/mbh/mbh_13_u.htm`, AnuÅ›Äsana fetched; chapter **13,135.001â€“142** extracted to Temp `mbh135_span.txt`, ~30.5k chars): frame (Yudhiá¹£á¹­hira's six questions 13,135.002â€“003 `kim ekaá¹ƒ daivataá¹ƒ loke â€¦ ko dharmaá¸¥ sarvadharmÄá¹‡Äá¹ƒ â€¦ kiá¹ƒ Japanmucyate jantur janmasaá¹ƒsÄrabandhanÄt`; BhÄ«á¹£ma's reply 13,135.004 `jagatprabhuá¹ƒ devadevam anantaá¹ƒ puruá¹£ottamam | stuvan nÄmasahasreá¹‡a puruá¹£aá¸¥ satatotthitaá¸¥`), names-run **13,135.014â€“141** (opening `viÅ›vaá¹ƒ viá¹£á¹‡ur vaá¹£aá¹­kÄro bhÅ«tabhavyabhavatprabhuá¸¥`), phala **13,135.142** (`ÄkÄÅ›Ät patitaá¹ƒ toyaá¹ƒ yathÄ gacchati sÄgaram | sarvadevanamaskÄraá¸¥ keÅ›avaá¹ƒ prati gacchati` + `jitaá¹ƒ te puá¹‡á¸arÄ«kÄká¹£a`) â€” all probed in the span.
- **Second witness: VedKosh full Devanagari+IAST pÄá¹­ha** (108 shlokas + dhyÄna/nyÄsa + phala): phala lines byte-identical to GRETIL (`ÄkÄÅ›Ätpatitaá¹ƒ toyaá¹ƒ â€¦ keÅ›avaá¹ƒ prati gacchati`).
- **Diff verdict**: letter-identical core across the names run; pada-level recension variants recorded (data, not conflicts): GRETIL `virato` vs pÄá¹­ha `virajo`; `samdha` vs `sandha`; `paramahspaá¹£á¹­a` vs `paramaspaá¹£á¹­a`; framing á¹›á¹£i/chanda verses `014*0631/0632` carry `viÅ›varÅ«padhá¹›k` vs `devakÄ«sutaá¸¥` alternatives. GRETIL **@018 apparatus block** (`kiá¹ƒ japyaá¹ƒ` SÄvitrÄ« digression at 26d) = variant material, absent from the standing 108-shloka pÄá¹­ha.
- **Numbering variance (data)**: GRETIL 13,135 = printed vulgate 'AnuÅ›Äsana 149' (Ganguli/sacred-texts Section CXLIX); GRETIL 13,149 is a different chapter. Locators cite GRETIL.

### Part 2 â€” Independent translation captured verbatim

- Ganguli (public domain; sacred-texts m13b114.htm 403 â†’ wisdomlib Section CXLIX doc826474): framing Q&A + BhÄ«á¹£ma reply ("uttering His thousand names") + phala ("thousand excellent names â€¦ acquiring great fame, a position of eminence among his kinsmen, enduring prosperity, and lastly â€¦ emancipation itself") captured verbatim in the claim record.

### Verdicts

1. **MBH_13_135 registered**: S3 + sanskrit-verified (dual witness), verification `V_MBH_13_135`; cell **`mantra-vishnu-sahasranama`** anchored `â†’ (MBH_13_135,)` â€” the ninth smoke cell; the first ItihÄsa (MahÄbhÄrata) source registered, sitting in S3 alongside the purÄá¹‡a (SBH) cells.
2. **No conflict record required**: pada-level variance + numbering correspondence recorded as claim-note data (`preserve-both` not invoked; no competing translation verdicts).
3. **Claim scope**: the anchor covers the FRAME + RECITATION + PHALA verses textually; it does NOT assert any Jyotish-remedy efficacy at verse level â€” the Vishnu-worship remedy rows present the mantra/practice as S3 substantiated (recitation source exists), never as GRETIL-verified astrological prescription.

## Item #13 â€” Navagraha bÄ«ja-mantra cluster audit (2026-10-24, Phase 2; S6 anchor)

Closes the gap flagged in item #10 verdict 2: "the bespoke per-graha bÄ«ja mantras â€¦ are NOT covered by this cell â€” separate audit needed; today none of them is verse-anchored."

### Part 1 â€” witness hunt (no primary-text witness exists)

- **GRETIL**: no navagraha-bÄ«ja text in the corpus (checked the mirror tree: only unrelated tantra/philology files such as `tantralu.htm`, `pradezasaMgraha`, `caturvargasaMgraha`).
- **ÅšÄradÄtilaka (Avalon ed., `aghori.it` PDF)**: 72 pages, **image-only** â€” zero extractable text characters; bÄ«ja section not readable without OCR.
- **Mantra Mahodadhi (archive.org `mantra-mahodadhi`)**: full Devanagari OCR is unusable (mojibake `???????`); no reliable witness.
- **BPHS graha-Å›Änti**: carries a **Vedic verse per graha + a recitation count**, NOT the bÄ«ja forms. AstroBhava states this explicitly ("Not in this form â€¦ the graha-shanti chapter of that text names a Vedic verse for each planet, such as 'Aa krishnena rajasa' for the Sun"). Therefore **BPHS must never be cited at verse level for these bÄ«jas**.
- **Witness class that does exist**: modern jyotiá¹£a remedy compilations/paddhatis, e.g. AstroJanamPatrika ("classical Purohit Darpan tradition") and AstroBhava ("nine tantric seed-syllable mantras â€¦ traditional tantric formulas of no known author"), in six scripts.

### Part 2 â€” the attested set (two independent compilations agree on all nine)

| graha | attested form (IAST) | engine (`remedies.py`) | match |
|---|---|---|---|
| SÅ«rya | `oá¹ƒ hrÄá¹ƒ hrÄ«á¹ƒ hrauá¹ƒ saá¸¥ sÅ«ryÄya namaá¸¥` | `Om Hram Hreem Hraum Sah Suryaya Namaha` | âœ” |
| Candra | `oá¹ƒ Å›rÄá¹ƒ Å›rÄ«á¹ƒ Å›rauá¹ƒ saá¸¥ candrÄya namaá¸¥` | `â€¦ Chandramase Namaha` | variant (dative name) |
| Maá¹…gala | `oá¹ƒ krÄá¹ƒ krÄ«á¹ƒ krauá¹ƒ saá¸¥ bhaumÄya namaá¸¥` | `Om Kling Kling Kling Sauh Mangalaya Namaha` | âœ˜ unattested |
| Budha | `oá¹ƒ brÄá¹ƒ brÄ«á¹ƒ brauá¹ƒ saá¸¥ budhÄya namaá¸¥` | `â€¦ Budhaya Namaha` | âœ” |
| Guru | `oá¹ƒ grÄá¹ƒ grÄ«á¹ƒ grauá¹ƒ saá¸¥ gurave namaá¸¥` | `â€¦ Guruve Namaha` | âœ” |
| Åšukra | `oá¹ƒ drÄá¹ƒ drÄ«á¹ƒ drauá¹ƒ saá¸¥ Å›ukrÄya namaá¸¥` | `â€¦ Shukraya Namaha` | âœ” |
| Åšani | `oá¹ƒ prÄá¹ƒ prÄ«á¹ƒ prauá¹ƒ saá¸¥ Å›anaiÅ›carÄya namaá¸¥` | `â€¦ Shanaishcharaya Namaha` | âœ” |
| RÄhu | `oá¹ƒ bhrÄá¹ƒ bhrÄ«á¹ƒ bhrauá¹ƒ saá¸¥ rÄhave namaá¸¥` | `Om Raam Rahave Namaha` | variant (short form, audio-compilation family) |
| Ketu | `oá¹ƒ srÄá¹ƒ srÄ«á¹ƒ srauá¹ƒ saá¸¥ ketave namaá¸¥` | `Om Kem Ketave Namaha` | variant (short form, audio-compilation family) |

- AstroBhava's own FAQ records the `candramase` / `chandraya` and `Å›anaye` / `Å›anaiÅ›carÄya` dative-name variance as attested print variation ("the sense does not change").
- Mars `kliá¹ƒ kliá¹ƒ kliá¹ƒ sauá¸¥` returned **no** circulation match in searches; the dominant Maá¹…gala bÄ«ja is `krÄá¹ƒ krÄ«á¹ƒ krauá¹ƒ saá¸¥ bhaumÄya`.

### Part 3 â€” registration

1. **`NAVAGRAHA_BIJA` registered**: **S6 + modern-compilation** (never strata-promotive), verification `V_NAVAGRAHA_BIJA` (cross-reference, 2026-10-24); source `GRAHABIJA` (`MODERN_REFERENCE`); cell **`remedy-navagraha-bija`** anchored `â†’ (NAVAGRAHA_BIJA,)` â€” the tenth smoke cell.
2. **Labeling rule**: these mantras may surface as **traditional compilation**, never as Å›ruti/verse-level, and BPHS is never cited verse-level for them. The bÄ«jas are anonymous tantric formulas whose only available witnesses are modern compilations.
3. **Engine divergence â€” RESOLVED (user ruling 2026-10-24: when multiple scripts/traditions give different mantras or tantras, list all variants with their script/tradition label)**: `constants.py` (`PLANET_MANTRAS`), `remedies.py` (`gemstone_details["mantra"]` + `mantras`), and `graha_reference.py` (`_GRAHA_BIJA` + `graha_chant`) now surface both forms side-by-side with attribution for the four multi-variant grahas:
   - **Moon**: `Om Shram Shreem Shraum Sah Chandramase Namaha (Vedic-dative paddhati)` / `Om Shram Shreem Shraum Sah Chandraya Namaha (Purohit Darpan paddhati)`
   - **Mars**: `Om Kram Kreem Kraum Sah Bhaumaya Namaha (Purohit Darpan / tantric triad)` / `Om Kling Kling Kling Sauh Mangalaya Namaha (kÄma-bÄ«ja tantric variant)`
   - **Rahu**: `Om Bhram Bhreem Bhraum Sah Rahave Namaha (Purohit Darpan / tantric triad)` / `Om Raam Rahave Namaha (short compilation form)`
   - **Ketu**: `Om Sram Sreem Sraum Sah Ketave Namaha (Purohit Darpan / tantric triad)` / `Om Kem Ketave Namaha (short compilation form)`

## Item #14 â€” VÄlmÄ«ki RÄmÄyaá¹‡a Ä€ditya-há¹›dayam anchor (2026-10-24, Phase 2; S3 anchor)

### Part 1 â€” Recension scope & Sanskrit dual witness (`sanskrit-verified`)

- **Recension scope (preserved per multi-script policy)**:
  - **Southern / vulgate recension** (GovindarÄja, MaheÅ›varatÄ«rtha, Tilaka, Kumbhakonam, Gita Press): carries **Ä€ditya-há¹›dayam** in full as **Yuddha-kÄá¹‡á¸a Sarga 105** (Sarga 107 in some vulgate printings), **31 verses** (`6.105.1â€“31`).
  - **Baroda Critical Edition** (`GRETIL 2_epic/ramayana/ram_06_u.htm`, 116 sargas, ~555k chars fetched & probed): prints only the constituted Northern-weighted mÅ«la and relegates Ä€ditya-há¹›dayam to **Appendix I, No. 65** because Northern recension manuscripts omit it.
- **Dual Southern/vulgate Sanskrit witness**:
  - Witness 1: `valmikiramayan.net` Yuddha-kÄá¹‡á¸a Sarga 105 (IAST + word-by-word padÄrtha + K. M. K. Murthy translation, vv. 1â€“31).
  - Witness 2: `shlokam.org/shloka/aditya-hrudayam.htm` (Devanagari + IAST + word-by-word + English translation, vv. 1â€“31).
- **Key anchored verses**:
  - Frame & phala opening (`6.105.1â€“6`): `tato yuddhapariÅ›rÄntaá¹ƒ samare cintayÄ sthitam â€¦ Ädityahá¹›dayaá¹ƒ puá¹‡yaá¹ƒ sarvaÅ›atruvinÄÅ›anam | jayÄvahaá¹ƒ japennityamaká¹£ayyaá¹ƒ paramaá¹ƒ Å›ivam || sarvamaá¹…galamaá¹…galyaá¹ƒ sarvapÄpapraá¹‡ÄÅ›anam | cintÄÅ›okapraÅ›amanamÄyurvardhanamuttamam || raÅ›mimantaá¹ƒ samudyantaá¹ƒ devÄsuranamaská¹›tam | pÅ«jayasva vivasvantaá¹ƒ bhÄskaraá¹ƒ bhuvaneÅ›varam`.
  - Explicit jyotiá¹£a locus (`6.105.15`): `naká¹£atragrahatÄrÄá¹‡Ämadhipo viÅ›vabhÄvanaá¸¥ | tejasÄmapi tejasvÄ« dvÄdaÅ›Ätmannamo'stu te` ("lord of naká¹£atras, grahas, and tÄrÄs â€¦ twelve-formed Ä€ditya").
  - Closing phala & triguá¹‡ita-japa procedure (`6.105.25â€“26, 29`): `enamÄpatsu ká¹›cchreá¹£u kÄntÄreá¹£u bhayeá¹£u ca | kÄ«rtayan puruá¹£aá¸¥ kaÅ›cinnÄvasÄ«dati rÄghava || pÅ«jayasvainamekÄgro devadevaá¹ƒ jagatpatim | etattriguá¹‡itaá¹ƒ japtvÄ yuddheá¹£u vijayiá¹£yasi` + `trirÄcamya Å›ucirbhÅ«tvÄ` (threefold Äcamana + 3Ã— recitation facing the Sun).
- **Pada-level variants across Southern printings (both preserved per multi-script rule)**:
  - v. 3d: `vijayiá¹£yase` (middle) vs `vijayiá¹£yasi` (active)
  - v. 9b/c: `sÄdhyÄ aÅ›vinau â€¦ prajÄá¸¥ prÄá¹‡a` vs `sÄdhyÄ hyaÅ›vinau â€¦ prajÄprÄá¹‡a`
  - v. 11d: `mÄrtaá¹‡á¸ako'á¹ƒÅ›umÄn` vs `mÄrtÄá¹‡á¸a aá¹ƒÅ›umÄn`
  - v. 12b: `tapano'haskaro raviá¸¥` vs `tapano bhÄskaro raviá¸¥`
  - v. 18d: `pracaá¹‡á¸Äya namo'stu te` vs `mÄrtÄá¹‡á¸Äya namo namaá¸¥`
  - v. 21b: `haraye viÅ›vakarmaá¹‡e` vs `vahnaye viÅ›vakarmaá¹‡e`
  - v. 23c: `eá¹£a caivÄgnihotraá¹ƒ` vs `eá¹£a evÄgnihotraá¹ƒ`
  - v. 24a/d: `devÄÅ›ca â€¦ sarveá¹£u paramaprabhuá¸¥` vs `vedÄÅ›ca â€¦ sarva eá¹£a raviá¸¥ prabhuá¸¥`
  - v. 27c: `tato'gastyo jagÄma sa` vs `tadÄgastyo jagÄma ca`
  - v. 30b: `yuddhÄrthaá¹ƒ` vs `yuddhÄya` (plus a `valmikiramayan.net` OCR typo at v. 13b `bugyajuá¸¥` for `á¹›gyajuá¸¥`).

### Part 2 â€” Independent translation captured verbatim

- K. M. K. Murthy (`valmikiramayan.net`, 2009): vv. 4â€“6 ("Aditya Hridaya â€¦ is to be muttered at all times â€¦ root out all sins, allay all anxiety and grief, excellent and prolong life"), v. 15 ("controller of all lunar mansions, planets and stars"), and vv. 25â€“26 ("Muttering this praise three times, you will come out victorious in battles") captured verbatim in `RAM_6_105_CLAIM`.

### Verdicts

1. **`RAM_6_105` registered**: **S3 + sanskrit-verified**, verification `V_RAM_6_105`; source `RAM` (`PRIMARY_TEXT`); cell **`mantra-aditya-hridayam`** anchored `â†’ (RAM_6_105,)` â€” the eleventh smoke cell.
2. **Recension & variant transparency**: Southern/vulgate Sarga 105 (107) vs Baroda Critical Edition Appendix I No. 65 status and all ten pada-level variants are preserved in the claim notes.
3. **Engine coverage**: grounds the `"Aditya Hridayam"` entries in `remedies.py` (Sun `mantras` list) and `graha_reference.py` (`_KEY_TEXT[Planet.SUN]`), including explicit verse-level reference to SÅ«rya as lord of `naká¹£atra-graha-tÄrÄ` (6.105.15) and the 3Ã— recitation + `trirÄcamya` procedure (6.105.26, 29).

## Item #15 â€” Navagraha-stotra (VyÄsa-attributed, `japÄkusuma-saá¹ƒkÄÅ›aá¹ƒ`) anchor (2026-10-24, Phase 2; S6 reception)

Closes the `_STOTRA_VERSE` locators in `graha_reference.py` (one verse per graha) that had no registered anchor.

### Part 1 â€” witness set (dual Sanskrit, dual MS, dual publisher)

- **Witness 1**: `sanskritdocuments.org/doc_z_misc_navagraha/navanew.itx` (`navanew.html`; Devanagari + English; trans. Dr. Vidhyanath Rao & Dr. Srinivas Kalyanaraman) â€” 12 verses.
- **Witness 2**: `sa.wikisource.org/wiki/à¤¨à¤µà¤—à¥à¤°à¤¹à¤¸à¥à¤¤à¥‹à¤¤à¥à¤°à¤®à¥` (Devanagari; author **VedavyÄsa**) â€” 12 verses.
- **Manuscript witnesses**: NGMCP (Hamburg) `A 1117/15` and `A 1173/28(2)`, both catalogued **Author: VyÄsa**, colophon `vyÄsaviracitaá¹ƒ navagrahastotraá¹ƒ samÄptam` â€” both end at **verse 12** (`grahanaká¹£atrajÄá¸¥ pÄ«á¸Äs taskarÄgnisamudbhavÄá¸¥ â€¦ vyÄso brÅ«te na saá¹ƒÅ›ayaá¸¥`).
- **Variant witnesses**: `vignanam.org` IAST (bracketed alternates), DevDhun (11-verse pÄá¹­ha), stotranidhi/myarchana (12-verse, `chÄyÄmÄrtaá¹‡á¸aÂ°`).
- **No purÄá¹‡a locus for THIS hymn.** Two purÄá¹‡a-attributed navagraha hymns that circulate are *different texts*: Bá¹›haddharma PurÄá¹‡a UK 11 = 80-verse `navagrahastava` (`sanskritdocuments navagrahastavaHvyAsakRRitaH.itx`, SÅ«rya-aá¹£á¹­ottaraÅ›ata-nÄma family) and BrahmÄá¹‡á¸a PurÄá¹‡a = `navagrahapÄ«á¸Äharastotra` (`grahÄá¹‡ÄmÄdir Ädityo â€¦`, printed on the same wikisource page). Neither is the `japÄkusuma` stotra â€” hence **S6, not S3**.

### Part 2 â€” text form (12 verses)

Verses 1â€“9 = one dhyÄna verse per graha in the order Sunâ†’Moonâ†’Marsâ†’Mercuryâ†’Jupiterâ†’Venusâ†’Saturnâ†’RÄhuâ†’Ketu; verses 10â€“12 = phala (`iti vyÄsamukhodgÄ«taá¹ƒ â€¦`, `naranÄrÄ«ná¹›pÄá¹‡Äá¹ƒ ca â€¦`, `grahanaká¹£atrajÄá¸¥ â€¦`). Full IAST text in `NAVAGRAHA_STOTRA_CLAIM.claim_text_or_summary`.

### Part 3 â€” independent translation (verbatim)

Vidhyanath Rao & Srinivas Kalyanaraman, all twelve verses captured in `NAVAGRAHA_STOTRA_CLAIM.translation` (kept verbatim, incl. their `utimate [sic]` typo).

### Part 4 â€” variants (data, both preserved; no conflict record)

- **Orthographic only** across W1â†”W2: anusvÄra vs nasal conjunct (`à¤¸à¤‚à¤•à¤¾à¤¶/à¤¸à¤™à¥à¤•à¤¾à¤¶` vv.1,9; `à¤¸à¤‚à¤­à¤µ/à¤¸à¤®à¥à¤­à¤µ` v.2; `à¤¸à¤‚à¤­à¥‚à¤¤/à¤¸à¤‚à¤­à¥‚à¤¤` v.8; `à¤¸à¤¨à¥à¤¨à¤¿à¤­/à¤¸à¤‚à¤¨à¤¿à¤­` v.5; `à¤¨à¥€à¤²à¤¾à¤‚à¤œà¤¨/à¤¨à¥€à¤²à¤¾à¤žà¥à¤œà¤¨` v.7) â€” no phonological or semantic variance.
- **Verse count**: 12 (W1, W2, both MSS) vs 11 in printings that drop the `grahanaká¹£atrajÄá¸¥` phala verse (DevDhun).
- **NÄman-variants**: v.3 `taá¹ƒ maá¹…galaá¹ƒ` vs `kumÄraá¹ƒ Å›aktihastaá¹ƒ ca maá¹…galam` vs `taá¹ƒ kujaá¹ƒ [maá¹…galaá¹ƒ]`; v.4 `rÅ«peá¹‡Äpratimaá¹ƒ` vs MS `rÅ«peá¹‡a pratimaá¹ƒ himam â€¦ namÄmi Å›aÅ›inaá¸¥ sutam`; v.5 `buddhibhÅ«taá¹ƒ` vs `buddhimantaá¹ƒ`; v.8 `mahÄvÄ«ryaá¹ƒ` vs `mahÄvÄ«raá¹ƒ`.
- **MS recension (A 1173/28(2)) is a divergent, visibly corrupt popular line**: v.1 `praá¹‡amÄmi divÄkaraá¹ƒ`; v.2 `Å›ambhor mukuá¹­adhÄriá¹‡Ä«á¹ƒ`; v.4 `namÄmi Å›aÅ›inaá¸¥ sutam`; v.7 `nÄ«lÄÃ±janasamÄkÄraá¹ƒ â€¦ mÄhÄdvitim`; v.9 `parÄladhÅ«maÅ›aá¹ƒkÄÅ›aá¹ƒ tÄrÄgraha vimarddanaá¹ƒ`; phala `iti vyÄsamukhodbhÅ«taá¹ƒ ye paá¹­haá¹ƒti samÄhitÄá¸¥ â€¦ Å›Äntis teá¹£Äá¹ƒ prajÄyate`. Recorded as data; **not** adopted as the text form.
- **Colophon**: `navagrahastotraá¹ƒ` vs `ÄdityÄdinavagrahastotraá¹ƒ`.
- A Khemraj Shrikrishnadass print (2002) comparison is reported by a secondary site only (12 vv., `ÄdityÄdi` colophon) and was **not** re-read here.

### Verdicts

1. **`NAVAGRAHA_STOTRA` registered**: **S6 + sanskrit-verified** (text form verified; **S6 caps the rank â€” never strata-promotive**), verification `V_NAVAGRAHA_STOTRA`; source `NAVAGRAHASTOTRA` (`PRIMARY_TEXT` for the stotra class, S6 authority); cell **`mantra-navagraha-stotra`** anchored `â†’ (NAVAGRAHA_STOTRA,)` â€” the twelfth smoke cell.
2. **Engine alignment**: `graha_reference.py _STOTRA_VERSE` now cites the claim; `remedies.py` Sun row labels `Om Japakusuma Sankasham (Navagraha-stotra v.1)`.
3. **Engine BUG found and fixed**: the **Moon** `mantras` list carried `"Om Japakusuma Sankasham"` â€” that is the *Sun's* verse (stotra v.1); replaced with the Moon's own verse `Dadhi Shankha Tusharabham (Navagraha-stotra v.2)`.
4. **No conflict record required**: all variation is orthographic/nÄman/count-level, none changes a user-facing action or an authority scope.

## Item #16 â€” Coverage-matrix specification (PRE-BUILD, converged 2026-10-24)

**Status: specification only. No code written. No behaviour change.** Closes the layer/parameter/coverage design loop opened after item #15; supersedes the matrix *shape* in item #7 (see the amendment there). Build is still on hold.

### Settled decisions

- **23 practice parameters Ã— 6 canonical layers = 138 cells** (16 core as first agreed + 7 app-served practices; `muhurta`, `yantra`, `ausadha` dropped in items #30â€“#31), generated from the registry, never hand-authored. `saá¹…kalpa / kÄma` is **not** a parameter â€” it is the intent declaration and lives on the desire/query axis. `guru_sampradÄya` and `deÅ›a-kÄla-pÄtra` are route-context fields, not rows.
- **7 internal strata, semantic ids** (ordinal prefixes dropped): `SRUTI, SMRTI, ITIHASA_PURANA, VEDANGA, UPAVEDA, AGAMA_TANTRA, RECEPTION`; ranks 1â€“7 by that order.
- **No promotion of ITIHASA_PURANA.** It maps to canonical S2 Smá¹›ti-ÅšÄstra but keeps internal **rank 3** (option A), so `BG_7_22` continues to outrank `SBH_2_3_11` as audited in item #5. Promoting it to rank 2 would tie them and let `sanskrit-verified` beat `translation-verified-independent`, flipping the granted-allocation re-anchor â€” explicitly rejected.
  - Consequence stated honestly: **existing claim ordering is unchanged**, but rank *values* below ITIHASA_PURANA renumber (VEDANGA 4, UPAVEDA 5, AGAMA_TANTRA 6, RECEPTION 7). `s4_upaveda_agama` splits, which costs nothing today because **no claim sits in S4**.
- **Cells hold a claim set**, not one `best_claim`: `{parameter, canonical_layer, claims[], primary_claim, status, adhikara_status, conflicts, citations}`. First real instance is (mantra, ITIHASA_PURANA) = `MBH_13_135` + `RAM_6_105`.
- **AdhikÄra is a separate enum**, never mixed into `VerificationStatus`: `OPEN < CONDITIONED < INITIATION_REQUIRED < GURU_REQUIRED < TEMPLE_SPECIFIC < NOT_SUPPORTED`. Cell join = **most restrictive** (understating eligibility is the only failure direction that can harm a user).
- **Jyotiá¹£a rank override is per-claim** (`domain` field), never per-request; a request-dependent comparator would stop `rank_claims()` being a total order. Today **zero claims carry a domain**, so the override is inert until a jyotiá¹£a-tagged claim exists.
- **Doctrine anchors stay out of the grid.** 7 of the 12 current anchors (`bau6.4.13-21`, `sb14.9.1`, `sb2.3.2-9-catalog`, `sb2.3.10`, `sb2.3.10-purport`, `sb2.3.11`, `bg7.20/7.22`) are desire/doctrine cells with no practice parameter; they are listed separately, never forced into a row.
- **Day-one expected output** (this is the honest answer, not a failure): 12 anchors â†’ **3-4 filled cells holding 5 claims**, ~152 empty, 7 doctrine anchors outside the grid. The 4 `mantra-*` anchors plus `remedy-navagraha-bija` (japa or mantra â€” still to pin) are the only parameter-scoped ones.

### Open â€” must be resolved before build

**RESOLVED 2026-10-24 â€” all three decided by user; generator built.** See "Build record" below. Original items kept for traceability:

1. **Cell-status vocabulary (the accepted draft mixes three vocabularies).** Claim-level status may only come from `VerificationStatus`: `unverified â†’ source_identified â†’ locator_verified â†’ claim_verified â†’ independently_verified`, plus `rejected`. The draft's ladder uses `verified`, `partial-verified` and `expected-unverified`, which are **not enum values**; `expected-unverified` / `no-material-found` are *coverage* states for empty cells and cannot sit in a claim ladder. Proposed rule: `conflicting-material` if any conflict, else the **weakest `VerificationStatus`** among the cell's claims, else `no-material-found`. Drop `expected-unverified` entirely until an expectation registry exists â€” today there is nothing to derive it from.
2. **`primary_claim` rule is undefined.** Must be deterministic: highest (stratum rank, confidence), tie-break by `claim_id` lexical. Otherwise the same registry prints a different "primary" per run.
3. **Incomplete override table.** The jyotiá¹£a table names only `VEDANGA 2, SMRTI 3, ITIHASA_PURANA 4` and leaves `SRUTI / UPAVEDA / AGAMA_TANTRA / RECEPTION` unassigned. Either complete it or state that unlisted strata keep their global ranks.
4. **Prerequisite list is 7 items; only 3 are real for a read-only generator**: `PARAMETER_VOCABULARY` + `CELL_PARAMETER_MAP`, `AdhikaraStatus`, and this record. `claims[]` / `primary_claim` are the generator's *output shape*, not schema changes; `claim.domain` is inert while zero claims are tagged, so `SourceClaim` (frozen Phase 1I infrastructure) should not be touched until one exists. Field-name cleanup is already settled: one `verification_status`, no `validation_status`, no `evidence_status` on claims.

### Build record (2026-10-24) â€” read-only generator shipped

Decisions taken, all as recommended: (1) conflict-first â†’ weakest `VerificationStatus` â†’ `no-material-found`; (2) `primary_claim` = lowest rank â†’ highest confidence â†’ lexical `claim_id`; (3) jyotiá¹£a override completed as `SRUTI 1, VEDANGA 2, SMRTI 3, ITIHASA_PURANA 4, UPAVEDA 5, AGAMA_TANTRA 6, RECEPTION 7`, applied per claim only. `remedy-navagraha-bija` = **(japa, RECEPTION)** â€” a bÄ«ja is a japa practice; the stotra stays a separate mantra cell.

What was added to `scripture_grounding.py` (no new file, no request path, no `constants.py`, no `SourceClaim` change):

- **Stratum renamed to 7 semantic ids** (`sruti, smrti_shastra, itihasa_purana, vedanga, upaveda, agama_tantra, reception`), ranks 1â€“7. The two former `s5_*` collisions cannot occur: the ordinal is no longer part of the id. `s4_upaveda_agama` is split into `upaveda` + `agama_tantra`; `vedanga` is now its own stratum (it was previously reachable only inside `s3_purana_itihasa`, so canonical S3 was unreachable by construction). No claim sits in the three new strata yet.
- `CANONICAL_LAYER_OF` (7 â†’ 6; `smrti_shastra` and `itihasa_purana` both render as S2), `PRACTICE_PARAMETERS` (17 â€” saá¹…kalpa moved to the desire axis), `CELL_PARAMETER_MAP` (12 entries, 7 `not-parameter-scoped`), `AdhikaraStatus` + most-restrictive join, `rank_of()` with the per-claim jyotiá¹£a override, and `coverage_matrix()`.
- Cells carry `internal_strata` as a **list**, not a single `internal_stratum`: canonical S2 carries two internal tiers and the cell must not hide which one filled it (the one deviation from the pasted contract).
- `CELL_PARAMETER_MAP` is validated against `ANCHORED_CELLS` on every call (missing/extra raises) â€” a new anchor cannot silently vanish from the grid.

Observed output (asserted in the self-check, not hand-written):

```
mantra  S1 Åšruti          RV_7_59_12
mantra  S2 Smá¹›ti-ÅšÄstra   MBH_13_135, RAM_6_105   (primary = MBH_13_135, rank tie â†’ id)
mantra  S6 Reception      NAVAGRAHA_STOTRA
japa    S6 Reception      NAVAGRAHA_BIJA
counts: 156 cells Â· 4 filled Â· 5 claims Â· 152 empty Â· 7 doctrine anchors
```

Honest states: S3 VedÄá¹…ga (incl. Jyotiá¹£a), S4 Upaveda and S5 Ä€gama are **entirely empty** â€” `muhurta_engine` and every BPHS-derived `graha_reference` column are complete code with zero registered claims. Do not read an empty row as missing capability; read it as missing evidence.


### Follow-up (2026-10-24) â€” adhikÄra default and API contract

1. **AdhikÄra default changed from `OPEN` to `UNKNOWN`.** Absent eligibility is silence, not permission. `AdhikaraStatus` gains `UNKNOWN` and the join order becomes `OPEN < CONDITIONED < UNKNOWN < INITIATION_REQUIRED < GURU_REQUIRED < TEMPLE_SPECIFIC < NOT_SUPPORTED`. `adhikara_status` keeps the true state; `adhikara_display` renders `UNKNOWN` as `conditioned` (a display cap, never a state mutation). Consequence today: all 4 filled cells report `unknown` / display `conditioned`, because no claim records adhikÄra yet â€” that is the honest output, not a regression. Empty cells report `null` (adhikÄra is moot with nothing surfaced).
2. **`/api/scripture` enum rename recorded as a BREAKING change (option A).** `stratum` now emits `sruti`/`smrti_shastra`/... instead of `s1_sruti`/`s2_smrti_shastra`/... No `stratum_legacy` alias was added, deliberately: the old `s3_purana_itihasa` bundled ItihÄsa-PurÄá¹‡a **and** VedÄá¹…ga, so aliasing `vedanga` back to it would resurrect the collapse item #16 removed, and `vedanga` has no truthful legacy value. If an external consumer appears, version the endpoint (`/api/scripture/v2`) rather than emit a lossy alias. Consumers today: `scripture.html` only, which renders the value as text.

3. **`query(parameter, canonical_layer=None)` added** â€” the callable read-only lookup the remedy path will need. Returns only cells that hold claims (empty list = no material); validates the parameter against `PRACTICE_PARAMETERS` and the layer against `CANONICAL_LAYERS`. It composes no route and invents no status vocabulary.
4. **Blocked on user input: R1â€“R5.** Audit item #1 records the DOBâ†’desire spec as delivered "per session transcript" (line 16) â€” **the rule text is not in this repo**, so it cannot be transcribed. Nothing was invented in its place. BPHS witness is available when the rules land: `sanskritdocuments.org/doc_z_misc_sociology_astrology/par0110.html` â€¦ `par9197.html` (Devanagari + ITX, 98 chapters), plus print scans on archive.org and two English translations; relevant blocks are ch. 13â€“24 (bhÄva-phala â†” life-domain), ch. 29 (iá¹£á¹­a/kaá¹£á¹­a â€” what `graha_reference._ISTA` cites), ch. 33 (kÄrakas), ch. 85â€“98 (graha-Å›Änti, where `remedies.py`'s source strings would finally ground). Expect `translation-verified-independent`, not `sanskrit-verified`, unless two digital Devanagari witnesses are diffed.

5. **Contract tests added (2026-10-24): `test_scripture_grounding.py`, 18 tests.** Locks the query contract (parameter/layer lookup, 3 mantra layers, japaâ†’bÄ«ja, empty â†’ `[]`), determinism (`query`/`coverage_matrix`/`primary_claim` stable across calls), honest empties (`no-material-found`, adhikÄra `None`), adhikÄra conservatism (unknown never displays open; most-restrictive join), conflict behaviour (all sides preserved, `_cell_status` â†’ `conflicting-material`, deterministic primary), and the 156/4/5/152/7 snapshot. `_cell_status()` was extracted from `coverage_matrix()` so the status rule is testable in isolation â€” no behaviour change (snapshot identical). Note: **no parameter cell is conflicting today** (all conflict-bearing claims are doctrine-scoped), so the conflict test asserts that emptiness instead of inventing a conflicting cell.

6. **Vocabulary expanded 17 â†’ 26 (2026-10-24).** Nine practices the app already serves had no matrix row, so they could never be grounded or surfaced as gaps: `ratna` (gemstone â€” the app's flagship remedy), `yantra`, `rudraksha`, `bhasma`, `snana`, `pranayama`, `asana`, `mudra`, `ausadha` (jadi/herbs). Grid is now **26 Ã— 6 = 156 cells**; day-one filled is unchanged at 4, so **152 empty** â€” the new rows all read `no-material-found`, which is the true state. This is also the only change that gives S4 Upaveda (Caraka â†’ `ausadha`) and S5 Ä€gama (`yantra`, `bhasma`, abhiá¹£eka) any plausible first anchor.
   - **Practice â‰  per-graha assignment.** Registering a claim for the practice (e.g. Yoga-sÅ«tra 2.46 for `asana`) does not ground "Äsana for Saturn"; `graha_reference` already states the per-planet pranayama/mudra assignments are modern and unattested in HYP/Gheraá¹‡á¸a ch. 3. Those rows must carry both facts.
   - Deliberately **not** added: `colors`, `numbers`, `days`, `plants`, `metals`, `foods` (correspondences, not practices); `naivedya` (folds into pÅ«jÄ); `dÄ«ká¹£Ä` (governance field).
   - **Not done: splitting `remedies.rituals`.** Its 5 strings per planet are free prose ("Offer water to rising Sun (Arghya)", "Surya Namaskar"), so assigning each to a parameter is per-line judgement; a keyword heuristic would manufacture precision. Left as an unsplit bucket and recorded here as a known gap.

7. **AdhikÄra convention (2026-10-24).** Every newly registered claim must set an explicit `CLAIM_ADHIKARA` entry in the same commit. `UNKNOWN` is a placeholder for "not yet assessed", never a resting state: a claim that genuinely cannot be assessed must be recorded as an explicit `UNKNOWN` **with a note saying why**, not left absent. Rationale: absence already defaults to `UNKNOWN` and displays as `conditioned`, so an omitted value is indistinguishable from an unassessed one â€” and the failure direction (understating restriction) is the only one that can harm a user. `OPEN` requires a source statement; it is never inferred from silence.

8. **Phase 0 integrity pass (2026-10-24).** (a) `remedies.py` mudrÄ/Äsana source strings contradicted `graha_reference._MUDRA_SOURCE` in the same app ("HYP/Gheraá¹‡á¸a" vs "NOT attested in HYP ch.3"); both now read "practice: HYP / Gheraá¹‡á¸a; per-planet assignment: modern Jyotiá¹£a convention, not attested" (18 strings). (b) `_ISTA` renamed `_DESIRE_GRANT`, label â†’ "Desire Granted (karaka domain)", source note says explicitly *not iá¹£á¹­a-devatÄ, not BPHS 29 iá¹£á¹­a/kaá¹£á¹­a*; the JSON key `ista_fulfillment` was kept unchanged so this is not a second breaking API change. (c) `karakas.py` passes an explicit no-ephemeris stand-in instead of `calculator=None`. (d) `vedic_astrology/ARCHITECTURE.md` added â€” the consolidated design (layer model, 26 parameters, desire axis, four deity roles, karakas, evidence rules, coverage state, gates).

9. **Phase 1 â€” deity roles separated (2026-10-24).** `vedic_astrology/deity.py` adds `DeityRole` (`graha | ishta | mantra | remedial`) and `DeityRef{role, deity, planet, source_class, source_claim_id, adhikara, note}`; identity and authority are separate fields. `adhikara=None` means "descriptive, authorises no practice"; `UNKNOWN` means "practice follows, eligibility unassessed" â€” two different absences, deliberately not merged.
   - **11 refs total**: 9 `graha` (all `source_claim_id=None`, `vedanga`, notes carry the existing BPHS caveats â€” Sun/Saturn translator-flagged uncertain, RÄhu/Ketu absent from BPHS 3.18), **5 `mantra` â€” the only anchored role** (`RV_7_59_12`â†’Tryambaka/Rudra, `MBH_13_135`â†’Viá¹£á¹‡u, `RAM_6_105`â†’SÅ«rya, stotra+bÄ«jaâ†’nine grahas), 9 `ishta` computed via `karakas` (unanchored, two schemes kept distinguishable), **18 `remedial`** after splitting the multi-deity strings ("Lord Yama, Lord Hanuman" â†’ two refs so eligibility can differ per deity).
   - **The split is now provable in code**: Sun = `Agni` (graha, BPHS) vs `Surya`/`Brahma` (remedial); Saturn = `Brahma` vs `Yama`/`Hanuman`; Moon = `Varuna` vs `Shiva`/`Parvati`. Test `test_graha_and_remedial_deities_actually_differ` asserts the disjointness.
   - No ref is `OPEN` (OPEN needs an explicit source statement), and descriptive refs never carry a practice-eligibility status.



### Build gate

A read-only generator may be built once open items 1-3 are decided; it must print the 25Ã—6-cell grid (150 cells since item #30), the doctrine-anchor list, and the day-one counts above, and must not imply coverage it cannot cite.

**Gate state:** open items 1â€“3 decided, read-only generator shipped (see Build record). The gate for the *user-facing remedy path* stays closed â€” no wiring into `remedy_router`, `report.py` or the UI.

## Item #17 â€” BPHS 3.16â€“18 graha-devatÄ verse: audit run, **NOT registered** (2026-10-24, Phase 2)

Outcome: **no claim.** The verse is defective in the witness available, so registering a full deity assignment would have overstated what the text says. This is the intended failure mode of the audit, not a gap to paper over.

### Witness actually obtained

- `sanskritdocuments.org/doc_z_misc_sociology_astrology/par0110.itx` (ITRANS) and `par0110.html` (Devanagari) â€” **the same volunteer transcription in two encodings**, therefore **not** a dual witness.
- `vedicspace.com/bphs/adhyaya-3` returns 200 but renders verses client-side â€” no extractable text. No second digital edition obtained.
- No independent translation read: `_BPHS_DEITY`'s "(Santhanam)" is the app's existing attribution, which is what this audit was testing, so it cannot also serve as the witness.

### The verse (3.18), both encodings agreeing

```
à¤µà¤¹à¥à¤¨à¥à¤¯à¤®à¥à¤¬à¥à¤¶à¤¿à¤–à¤¿à¤œà¤¾ à¤µà¤¿à¤·à¥à¤£à¥à¤µà¤¿à¤¢à¥Œà¤œà¤ƒ à¤¶à¤šà¤¿à¤•à¤¾ à¤¦à¥à¤µà¤¿à¤œ à¥¤
à¤¸à¥‚à¤°à¥à¤¯à¤¾à¤¦à¥€à¤¨à¤¾à¤‚ à¤–à¤—à¤¾à¤¨à¤¾à¤‚ à¤š à¤¦à¥‡à¤µà¤¾ à¤œà¥à¤žà¥‡à¤¯à¤¾à¤ƒ à¤•à¥à¤°à¤®à¥‡à¤£ à¤š à¥¥ à¥§à¥®à¥¥
vahnyambuÅ›ikhijÄ viá¹£á¹‡u-viá¸haujaá¸¥ Å›acikÄ dvija |
sÅ«ryÄdÄ«nÄá¹ƒ khagÄnÄá¹ƒ ca devÄ jÃ±eyÄá¸¥ krameá¹‡a ca || 18 ||
```

**Six deity names for seven grahas.** The sequence maps unambiguously onto the first five (`vahni`=Agni, `ambu`=water/Varuá¹‡a, `Å›ikhijÄ`=KÄrtikeya, `viá¹£á¹‡u`, `Å›acÄ«`=IndrÄá¹‡Ä« for Venus), then the sixth token `viá¸haujaá¸¥` is obscure and a seventh name is simply absent.

### What this means for the app

| graha | app table (`_BPHS_DEITY`) | status from this audit |
|---|---|---|
| Sun | Agni | **corroborated** by the Sanskrit |
| Moon | Varuá¹‡a | **corroborated** |
| Mars | Subrahmaá¹‡ya/KÄrtikeya | **corroborated** |
| Mercury | MahÄ Viá¹£á¹‡u | **corroborated** |
| Venus | ÅšacÄ« DevÄ« | **corroborated** |
| Jupiter | Indra | **unresolved** â€” no `indra` in the verse as transmitted |
| Saturn | BrahmÄ | **unresolved** â€” no `brahmÄ` in the verse as transmitted |
| RÄhu/Ketu | not in BPHS 3.18 | **confirmed absent** (seven visible grahas) |

So the standing flags in `graha_reference` were right for the wrong reason: Sun's Agni is textually solid (the "uncertain" flag was about Santhanam's rendering), while **Jupiter and Saturn are the genuinely unresolved pair** â€” the translation supplied names the Sanskrit does not carry at that locus.

### Verdict and next step

1. **No claim registered.** `devata Ã— S3` stays empty; `graha_devata_refs()` keeps `source_claim_id=None` and every note now states the specific reason (corroborated-single / unresolved textual defect / absent).
2. Confidence honesty: the enum has no "single Sanskrit witness" rung, and a single transcription with no independent translation is below `translation-verified-single`. Registering would have forced a mislabel.
3. **Unblock:** obtain one independent edition (Chaukhamba/Devachandra Jha or Santhanam's printed text) and diff v.18 â€” if the seventh name is restored, register with the variant preserved; if both editions carry six names, record the defect and mark Jupiter/Saturn `no-material`.

## Item #18 â€” BPHS graha-Å›Änti: adoption of existing claims + homa block (2026-10-24, Phase 3)

### The finding that mattered most

`source_evidence.py` (SPEC 8) **already held four verified BPHS claims**, each with a Santhanam translation and a `CLAIM_VERIFIED` verification dated 2026-09-21 â€” and **none of them was visible to the coverage matrix**, because `PRIORITY`/`ANCHORED_CELLS` never referenced them. Two parallel evidence registries existed: the SPEC-8 evidence layer and the audit layer. Phase 3 joins them by **adoption**, not duplication:

```python
ADOPTED_CLAIMS = (BPHS_84_26_27, BPHS_86_1_9, BPHS_87_1_3, BPHS_87_4_13_PROCEDURE)
```

They stay out of `GROUNDING_CLAIMS` (adding them there would raise `duplicate claim_id`, since `register_evidence()` already registers them); the matrix resolves their status through `GROUNDING_CLAIMS + ADOPTED_CLAIMS`.

### New claim registered â€” BPHS ch. 84 vv. 21â€“22 (homa materials)

Read from `par8190.itx` (ITRANS) **and** `par8190.html` (Devanagari) â€” the same volunteer transcription in two encodings, so **single witness**:

```
arkah palÄÅ›ah khadiras tv apÄmÄrgas tu pippalah |
udumbarah Å›amÄ« dÅ«rvÄ kuÅ›ÄÅ› ca samidhah kramÄt || 21 ||
hotavyÄ madhu-sarpibhyÄm dadhnÄ ká¹£Ä«reá¹‡a vÄ yutÄh |
ekaikasya tvaá¹£á¹­Ä Å›atam aá¹£á¹­Äviá¹ƒÅ›atir eva vÄ || 22 ||
```

Nine samidh in graha order (arka, palÄÅ›a, khadira, apÄmÄrga, pippala, udumbara, Å›amÄ«, dÅ«rvÄ, kuÅ›a) â€” **a complete list**, unlike the chapter's other lists â€” plus 108 or 28 Ähutis per graha, offered with honey+ghee, curd, or milk. Registered as `BPHS_84_HOMA`, `claim_type=PROCEDURE`.

### New confidence rung: `sanskrit-single`

The enum had no rung for "one Sanskrit witness read directly, no second witness, no independent translation". Both existing options would have mislabelled it (`translation-verified-single` claims a translation was verified; `commentary-level` claims commentary). Added `SANSKRIT_SINGLE = "sanskrit-single"`, ordered **above** `translation-verified-independent` and **below** `sanskrit-verified`. This was needed because every future BPHS/Jaimini/Caraka audit faces the same case.

### Chapter numbering â€” correction

First pass recorded the local chapter as "84 = printed 85". **Wrong.** The transcription's `grahaÅ›ÄntyadhyÄya 84` agrees with Santhanam's ch. 84 (graha-Å›Änti) and with the existing `BPHS_84_26_27` locator. The **VedicSpace TOC is the one that runs +1** (it lists PraÅ›na as 84 and Å›Änti as 85). Locators cite ch. 84 and say so.

### What was deliberately not registered

The same chapter's other per-graha lists are short of nine, so they remain unbacked:
- iconography blocks â€” 8 (Jupiter and Venus share one verse)
- naivedya â€” 8 items
- daká¹£iá¹‡Ä â€” 6 items

**Correction (Phase 3b): the japa list is NOT short.** The first pass read "saptarudrÄ diÅ›o nandÄâ€¦" as eight cipher-words for nine grahas. It is **nine**: `sapta` 7 (Sun) and `rudrÄ` 11 (Moon) are two words, not one compound â€” Sun 7,000; Moon 11,000; Mars 10,000; Mercury 9,000; Jupiter 9,000; Venus 16,000; Saturn 15,000; RÄhu 8,000; Ketu 7,000. Registered as `BPHS_84_JAPA`.

> **Superseded 2026-10-29.** The Miśra gloss states only the first four counts. Jupiter, Rāhu and Ketu are a cipher decode, not a witnessed reading, so the single claim was split: `BPHS_84_JAPA_WITNESSED` (Sun/Moon/Mars/Mercury, sanskrit-verified), `BPHS_84_JAPA_CIPHER_DECODED` (Venus/Saturn, sanskrit-single), `BPHS_84_JAPA_UNRESOLVED_DECODE` (Jupiter/Rāhu/Ketu, sanskrit-single, competing decode 19k/18k/17k). Engine values unchanged. See `RESEARCH_TASK_BPHS_84.md`.

### Second witness found (Phase 3b) â€” the cap lifts for ch. 84

`archive.org` `brihat-parashar-hora-shastra-suresh-chandra-mishra` `_djvu.txt` (1.5 MB, Chaukhamba edition of ÅšrÄ« SÅ«reÅ›a MiÅ›ra) supplies a **second independent edition**:

- Homa wood list (its ch. 87, vv.19â€“20) â€” identical nine woods, and the **Hindi gloss confirms the graha order explicitly** (Sun=arka, Moon=palÄÅ›a, Mars=khadira, Mercury=apÄmÄrga, Jupiter=pippala, Venus=udumbara, Saturn=Å›amÄ«).
- Japa counts (its vv.17â€“18) â€” same verse, plus a gloss giving the first four counts numerically.
- Differences are **OCR-level** (`akah` for `arkah`, `pishpalah` for `pippalah`) and **verse numbering**, not wording.

So `BPHS_84_HOMA` and `BPHS_84_JAPA` are registered at **`sanskrit-verified`** (dual witness), with the OCR caveat and numbering variance recorded. This is the first sanskrit-verified claim in S3.

**Chapter numbering is edition-dependent** â€” now three systems on record:

| edition | graha-Å›Änti | darÅ›a/amÄvÄsyÄ | ká¹›á¹£á¹‡a-caturdaÅ›Ä« |
|---|---|---|---|
| sanskritdocuments transcription | 84 | 86 | 87 |
| Santhanam (per `source_evidence`) | 84 | 86 | 87 |
| MiÅ›ra / Chaukhamba | 87 | 89 | 90 |
| VedicSpace TOC | 85 | 87 | 88 |

Anchors must be cited by **chapter title + verse**, never by bare number.

### Still blocked: the graha-deity verse (3.18)

The MiÅ›ra OCR does not carry BPHS 3.18 legibly (`vahnyambuÅ›ikhijÄâ€¦` not recoverable; searches for `à¤µà¤¹à¥à¤¨à¥à¤¯`, `à¤¶à¤¿à¤–à¤¿à¤œà¤¾`, `à¤¶à¤šà¤¿à¤•à¤¾` return nothing). Phase 2 therefore stays open for **Jupiter and Saturn** â€” five assignments corroborated, two unresolved, and now a documented reason why the second witness cannot close them.

Other small find: the Caturdashi rite (MiÅ›ra ch. 90) prescribes a **gold Åšiva idol** with a Hindi heading "à¤ªà¥‚à¤œà¥à¤¯ à¤¦à¥‡à¤µà¤¤à¤¾" â€” corroborating that the remedial deity for that rite is Åšiva, which is what `BPHS_87_4_13_PROCEDURE` already states.

### Result

```
S3 VedÄá¹…ga:  puja          â† BPHS_84_26_27        (translation-verified-single)
             homa          â† BPHS_84_HOMA (sanskrit-verified) + BPHS_87_4_13_PROCEDURE
             japa          â† BPHS_84_JAPA        (sanskrit-verified)
             prayashchitta â† BPHS_86_1_9 + BPHS_87_1_3
matrix: 156 cells Â· 8 filled Â· 11 claims Â· 148 empty Â· 7 doctrine anchors
```

The two homa claims prescribe different wood sets (84: arka/palÄÅ›a/khadiraâ€¦; 87: pipal/pakar/palas/khadir) â€” the 87 block is the **Chaturdashi** rite, so this is a context difference, not a conflict; recorded in the claim note, both surfaced in one cell.

## Item #19 â€” BPHS ch. 32â€“33: kÄraka arithmetic anchored, **iá¹£á¹­a-devatÄ NOT in BPHS** (2026-10-24, Phase 4)

### Question

Can the iá¹£á¹­a-devatÄ derivation in `karakas.py` (ÄtmakÄraka â†’ kÄrakÄá¹ƒÅ›a â†’ 12th sign â†’ lord) be cited to BPHS and therefore registered in `vedanga`?

### Witness read

`par3140.itx` (ch. 31â€“40). Chapter numbering there: **32 = kÄrakÄdhyÄya**, **33 = kÄrakÄá¹ƒÅ›a-phala** (VedicSpace calls the latter 34). Also checked the MiÅ›ra/Chaukhamba OCR text.

### Answer: no

1. **The kÄrakÄá¹ƒÅ›a chapter gives results, not deities.** It reads as a phala list keyed to the navÄá¹ƒÅ›a sign and to planets in svÄá¹ƒÅ›a â€” fear of mice and cats (Aries), kingship under benefic aspect, fear of snakes (Libra), fear of animals from water (Sagittarius), gain from shell/pearl/coral (Pisces) â€” and never names a deity. No `dvÄdaÅ›a` (12th) rule appears anywhere in the chapter.
2. **"iá¹£á¹­a" in BPHS means iá¹£á¹­a-phala, not iá¹£á¹­a-devatÄ.** `iá¹£á¹­adevatÄ` occurs **zero** times in the chapter block; the 13 `iá¹£á¹­a` hits are the benefic/malefic quantum (iá¹£á¹­a/kaá¹£á¹­a), which is a different doctrine entirely.
3. **The one occurrence of the concept is instructive.** The MiÅ›ra edition says, in a *daÅ›Ä-phala* remedy: "à¤¸à¥à¤µà¤°à¥à¤£à¤¦à¤¾à¤¨, **à¤…à¤ªà¤¨à¥‡ à¤‡à¤·à¥à¤Ÿ à¤¦à¥‡à¤µà¤¤à¤¾ à¤•à¤¾ à¤œà¤ª**, à¤•à¤ªà¤¿à¤²à¤¾ à¤—à¥Œ à¤•à¤¾ à¤¦à¤¾à¤¨â€¦" â€” "give gold, recite **your own iá¹£á¹­a-devatÄ's** japaâ€¦". BPHS **presumes** the practitioner already knows it. That is positive evidence the concept is a pre-existing tradition external to this text, not a BPHS derivation.
4. So the **12th-from-kÄrakÄá¹ƒÅ›a rule is a paddhati/reception convention (S6), not vedÄá¹…ga (S3)** â€” and the earlier assumption in `deity.py` (that `ishta` refs would be authorised by `vedanga`) is **falsified**. Corrected: `DeityRef(source_class=RECEPTION)` for `ishta`, and `karakas.DERIVATION_SOURCE` now states the paddhati provenance in the candidate notes.

### The positive half â€” the arithmetic *is* in BPHS

Chapter 32 supplies the chara-kÄraka scheme, and it corroborates the two implementation choices that were previously convention-only:

```
sapta ravyÄdi Å›anyantÄn rÄhuvantÄn vÄ aá¹£á¹­asaá¹ƒkhyakÄn          â€” 7 or 8 kÄrakas
aá¹ƒÅ›aiá¸¥ samau grahau cet rÄhuvantan cintayet                   â€” tie â‡’ use the RÄhu-included scheme
vilomagamanÄd rÄhoá¸¥ aá¹ƒÅ›Äá¸¥ Å›odhyÄá¸¥ khavahnitaá¸¥                 â€” RÄhu's aá¹ƒÅ›as subtracted from 30
```

`Ä€tmakÄraka` = highest degree within sign (ties by kalÄ, then vikalÄ); the rest in descending order as AmK, BK, MK, PiK, PK, GK, DK. Registered as **`BPHS_32_KARAKAS`** (`ClaimType.CALCULATION`, `sanskrit-single`), doctrine anchor `jyotisha-chara-karakas` â€” it grounds the *computation*, not the deity rule.

**Left unimplemented, deliberately:** the seven-karaka variant (we use eight), and the clause `budhau rÄÅ›ikalÄdhikyÄt grÄhvo naiva ÄtmakÄrakaá¸¥` (a Mercury special-case) which is ambiguous as transmitted.

### Consequence

- `karakas.ishta_devata_candidates()` keeps `claim_id=None` and now says why. It can only become citable through a **Jaimini/paddhati** audit, which would land in `reception`, never `vedanga`.
- User-facing text must call the result a **paddhati convention** â€” never "BPHS" and never "scripture".
- Matrix: `156 cells Â· 8 filled Â· 11 claims Â· 148 empty Â· 8 doctrine anchors`.

## Item #20 â€” BPHS 33 kÄrakÄá¹ƒÅ›a-phala registered as the anchored companion to iá¹£á¹­a-devatÄ (2026-10-25)

Decision (user, option A): keep the iá¹£á¹­a-devatÄ computation as a **paddhati** feature *and* register the kÄrakÄá¹ƒÅ›a-phala table as the anchored, citable reading of the same input. Both derive from the same step (AK â†’ kÄrakÄá¹ƒÅ›a); only one of them is scripture.

### Registered

`BPHS_33_KARAKAMSA_PHALA` â€” ch. 33 (`kÄrakÄá¹ƒÅ›aphalÄdhyÄya`), vv. 2â€“8, `ClaimType.ASSOCIATION`, **`sanskrit-single`**, doctrine anchor `jyotisha-karakamsa-phala`.

| kÄrakÄá¹ƒÅ›a sign | verse | the text's statement |
|---|---|---|
| Aries | 33.2 | mice and cats in the house, always causing fear, esp. when AK afflicted |
| Taurus | 33.3 | happy, with quadrupeds |
| Gemini | 33.3 | diseases such as itching (kaá¹‡á¸u) |
| Cancer | 33.4 | fear from water |
| Leo | 33.4 | fear from beasts |
| Virgo | 33.4 | itching and stoutness |
| Libra | 33.5 | born a vaiÅ›ya, skilled in cloth-making |
| Scorpio | 33.5 | fear from snakes; affliction of the mother's breast |
| Sagittarius | 33.6 | a fall from a height or from a vehicle |
| Capricorn | 33.6 | creatures born of water, and birds |
| Aquarius | 33.7 | one who becomes a maker of tanks and ponds |
| Pisces | 33.8 | the kÄrakÄá¹ƒÅ›a-born **shares in liberation** (mukti-bhÄk) |

General rule, v.8câ€“d: not inauspicious when well-aspected by benefics, not auspicious when viewed by malefics.

### Deliberate gap

The **first half of v.7** â€” *"Å›aá¹…khamuktÄpravÄlÄdyair lÄbho bhavati niÅ›citah"* (certain gain from shell, pearl and coral) â€” carries **no sign name** in this transcription. It is left unassigned rather than guessed onto Aquarius or Capricorn. Same defect class as items #17 (six names for seven grahas) and #18 (list lengths); a second edition would settle it.

### Rendering rule (option A, binding)

`karakamsa_phala(sign)` returns `{result, verse, citation, claim_id, confidence, general_rule}`. The result is the **text's words**, never a prediction:

- any rendering must show `citation` (`BPHS 33.N`) beside the line;
- no destiny, medical, or guaranteed-outcome framing â€” several entries (mother's breast, fear of snakes, death-adjacent lines) are exactly the content the output rules exclude from user-facing prediction;
- Pisces â†’ *mukti* is the one soteriological line and may be surfaced as such, with the verse.

### State

```
doctrine anchors 8 â†’ 9
matrix unchanged: 156 cells Â· 8 filled Â· 11 claims Â· 148 empty Â· 9 doctrine anchors
iá¹£á¹­a-devatÄ: still claim_id=None, source_class=RECEPTION (paddhati)
```

## Item #21 â€” Every empty cell now carries a reason (2026-10-25, Phase 6)

The matrix previously reported `148 empty` with no distinction between "the corpus has nothing here" and "we have not looked". Phase 6 classifies all 156 cells.

### Four states

| state | n | meaning |
|---|---|---|
| `audited` | 8 | holds â‰¥1 claim |
| `no-material` | 13 | the stratum's corpus does not carry this practice at all |
| `blocked-witness` | 43 | a **named text family** exists; no usable witness in hand |
| `backlog` | 92 | not yet researched (honest default) |

`coverage_matrix()` emits `classification` + `classification_reason` per cell; `counts.by_classification` sums to 156.

### `no-material` is deliberately conservative â€” 13 cells only

Declared only where the practice is structurally absent from that stratum:

```
cakra   Ã— S2, S3, S4      á¹£aá¹­cakra is tantric/haá¹­ha
tirtha  Ã— S1, S3          pilgrimage is purÄá¹‡ic/dharmaÅ›Ästra
muhurta Ã— S4, S5          timing is jyotiá¹£a/purÄá¹‡a
yantra  Ã— S1, S4          yantra is Ägama/tantra
bhasma  Ã— S1, S4          vibhÅ«ti is Å›aiva Ägama/purÄá¹‡a
mudra   Ã— S1              finger-seal is tantric/haá¹­ha
asana   Ã— S1              fixed posture is not a Å›ruti subject
```

**Explicitly NOT declared** (kept as `backlog` precisely because the corpus might speak): `cakra Ã— S1` (minor yoga-upaniá¹£ads do discuss cakras), `music Ã— S2` (purÄá¹‡ic music), `abhisheka Ã— S1` (Vedic rÄjasÅ«ya abhiá¹£eka). The test suite asserts these stay unclassified rather than guessed.

### `blocked-witness` names the text â€” 43 cells

Each carries the family that would have to be audited, e.g.

```
devata Ã— S3        BPHS 3.18 â€” text defective in every witness so far (item #17)
mantra Ã— S3        BPHS 84.17-20 Vedic mantra per graha â€” in hand, not yet audited
abhisheka Ã— S3     BPHS 87.4-13 already names abhiá¹£eka â€” narrow claim not yet split out
asana Ã— S2         Yoga-sÅ«tra 2.46
pranayama Ã— S2     Yoga-sÅ«tra 2.49
ausadha Ã— S4       Caraka / SuÅ›ruta
vrata Ã— S2         EkÄdaÅ›Ä« / DurgÄ-pÅ«jÄ vrata (purÄá¹‡a)
```

These are research leads, not claims: nothing here is registered, and the label says so.

### What this changes

- "148 empty" now reads as **13 structurally absent Â· 43 identified-but-unwitnessed Â· 92 unexamined**, which is the input Phase 5 needs.
- The three `blocked-witness` cells already in hand (`mantra Ã— S3` and `dana Ã— S3` from BPHS 84; `abhisheka Ã— S3` from BPHS 87.4-13) are the cheapest next wins â€” the text is downloaded, only a narrow claim is missing. **Phrasing note:** `no edition obtained` (the Ä€gama cells) was corrected from `no edition in hand`, which machine-matched "in hand" and would have made the two states indistinguishable to a filter.
- `backlog` stays the largest bucket on purpose: an honest default beats a confident wrong label.

## Item #22 â€” Phase 5a: daká¹£iá¹‡Ä + abhiá¹£eka anchored; mantra list stays blocked (2026-10-25)

Two of the three in-hand cells converted, one refused.

### `BPHS_84_DANA` â€” registered, `sanskrit-verified`

```
dhenuá¸¥ Å›aá¹…khas tathÄnaá¸vÄn hema vÄso hayaá¸¥ kramÄt |
ká¹›á¹£á¹‡Ä gaur Äyasaá¹ƒ chÄga etÄ ravyÄdidaká¹£iá¹‡Äá¸¥ || 25 ||   (MiÅ›ra: 87.22)
```

Nine items, one per graha â€” and MiÅ›ra's gloss states the mapping outright: *"à¤¸à¥‚à¤°à¥à¤¯ à¤•à¥‡ à¤²à¤¿à¤ à¤—à¥‹à¤¦à¤¾à¤¨, à¤šà¤¨à¥à¤¦à¥à¤° à¤•à¥‡ à¤²à¤¿à¤ à¤¶à¤‚à¤–à¤¦à¤¾à¤¨, à¤®à¤‚à¤—à¤² à¤•à¥‡ à¤²à¤¿à¤ à¤µà¥ƒà¤·à¤­à¤¦à¤¾à¤¨, à¤¬à¥à¤§ à¤•à¥‡ à¤²à¤¿à¤ à¤¸à¥à¤µà¤°à¥à¤£à¤¦à¤¾à¤¨, à¤—à¥à¤°à¥ à¤•à¥‡ à¤²à¤¿à¤ à¤µà¤¸à¥à¤¤à¥à¤° à¤¦à¤¾à¤¨, à¤¶à¥à¤•à¥à¤° à¤•à¥‡ à¤²à¤¿à¤ à¤˜à¥‹à¤¡à¤¼à¤¾ à¤¦à¤¾à¤¨, à¤¶à¤¨à¤¿ à¤•à¥‡ â€¦"* â†’ Sun cow, Moon conch, Mars bull, Mercury gold, Jupiter cloth, Venus horse, Saturn black cow, RÄhu iron, Ketu goat.

Dual witness + gloss â‡’ `sanskrit-verified`; cell `dana Ã— S3` is now **audited**. Scope note: this is the daká¹£iá¹‡Ä of the graha-Å›Änti rite, not a general charity doctrine.

### `abhisheka Ã— S3` â€” now audited, by reusing an existing claim

`BPHS_87_4_13_PROCEDURE` already prescribes "sprinkling water over the Åšiva idol (Abhiá¹£eka)". Rather than split a second claim for the same verse, that claim now anchors **two** cells â€” `homa` and `abhisheka`. Consequence recorded in code: `counts.distinct_claims` (12) is now smaller than `counts.claims` (13), because one claim serves two parameters. Summing claims per cell would otherwise double-count.

### `mantra Ã— S3` â€” refused, reason sharpened

BPHS 84.17â€“18 lists mantra **incipits** (`Äká¹›á¹£á¹‡enaâ€¦`, `agnir mÅ«rdhÄ divaá¸¥ kakut`, `ud budhyasvaâ€¦`, `annÄt pariá¹£rutaá¸¥â€¦ Å›aá¹‡ no devÄ«r abhÄ«á¹£á¹­aye`, `kayÄ naÅ› citraâ€¦`) without graha labels, and the sequence is **short of nine**. The MiÅ›ra OCR does not carry this verse (`à¤‰à¤¦à¥à¤¬à¥à¤§à¥à¤¯à¤¸à¥à¤µ`, `à¤…à¤—à¥à¤¨à¤¿à¤°à¥à¤®à¥‚à¤°à¥à¤§à¤¾` â†’ 0 hits). Mapping them to grahas would be inference, so the cell stays `blocked-witness` with that specific reason. Fourth instance of the same pattern: transcribed lists lose elements (items #17, #18, #20), and the audit records the hole.

### State

```
156 cells Â· 10 filled Â· 13 cell-claims (12 distinct) Â· 146 empty Â· 9 doctrine anchors
S3: puja Â· homa Â· abhisheka Â· dana Â· japa Â· prayashchitta   (6 cells)
classification: audited 10 Â· no-material 13 Â· blocked-witness 41 Â· backlog 92
```

## Item #23 â€” Phase 5b: first S2 practice cells (dhyÄna, dÄna) (2026-10-25)

BG is the first text in this project whose *practice* cells (not mantra) are filled at S2.

### `BG_6_DHYANA` â€” `dhyÄna Ã— S2`, `translation-verified-single`

vv. 10â€“15: practise constantly in solitude, alone, mind and body controlled, free of hope and possessiveness (10); a firm seat in a clean place, neither too high nor too low, of cloth, skin and kuÅ›a grass (11); sit, make the mind one-pointed, senses restrained, for self-purification (12); body/head/neck even and still, gaze at the nose-tip, not looking around (13); serene, fearless, firm in brahmacarya, mind restrained, intent on Me (14); so the peace of nirvÄá¹‡a abiding in Me (15).

**Scope decision:** v.11 names *Äsana* â€” but as the **seat** (`deÅ›a`, height, materials), not as a posture practice. So this claim anchors `dhyana` only; posture-as-practice stays with Yoga-sÅ«tra 2.46. No count, no time of day, no deity, no initiation are prescribed here â€” and nothing medical.

### `BG_17_DANA` â€” `dÄna Ã— S2`, `translation-verified-single`

17.20â€“22 classifies dÄna: sÄttvika (given because it ought to be, to one who does not return the favour, **in the right place, time and to a worthy person**), rÄjasa (for return or fruit, grudgingly), tÄmasa (wrong place/time, unworthy recipients, without respect).

**Text find:** 17.20 reads `deÅ›e kÄle ca pÄtre ca` â€” the literal **deÅ›a-kÄla-pÄtra** the project models as *route context* (item #16). So this verse is the textual basis for those context fields existing at all, while remaining a dÄna prescription. It does **not** define what a "worthy person" is; any eligibility scoring is application choice, not text.

### Witness honesty

Both claims are **`translation-verified-single`**, not `sanskrit-verified`: shlokam.org supplied Devanagari + IAST + word-by-word + its own English, but no second Devanagari witness was obtainable this session (gitasupersite and vedabase pages did not expose comparable text in the fetches). Recorded so a later dual-witness pass can upgrade them rather than assume it was tried.

### State

```
156 cells Â· 12 filled Â· 15 cell-claims (14 distinct) Â· 144 empty Â· 9 doctrine anchors
S1 mantra Â· S2 mantra, dÄna, dhyÄna Â· S3 six practice cells Â· S6 mantra+japa
classification: audited 12 Â· no-material 13 Â· blocked-witness 39 Â· backlog 92
```

## Item #24 â€” Phase 5b-2: `seva` and `asana` anchored; `pranayama` deferred (2026-10-25)

### `BG_9_27_SEVA` â€” `seva Ã— S2`, `translation-verified-single`

9.27: *"yat karoá¹£i yad aÅ›nÄsi yaj juhoá¹£i dadÄsi yat | yat tapasyasi kaunteya tat kuruá¹£va madarpaá¹‡am"* â€” whatever you do, eat, offer, give or undertake as austerity, do it as an offering. 12.13-14 supplies the disposition (*adveá¹£á¹­Ä sarva-bhÅ«tÄnÄá¹ƒ maitraá¸¥ karuá¹‡a eva ca*).

**Scope is narrower than the parameter:** the text prescribes offering all action and a disposition toward all beings. It **never uses the word sevÄ**, names no guru, temple, beneficiary, duration or count. So `seva Ã— S2` means "action offered, not for oneself" â€” a "volunteer service" framing would be application, not text.

### `YS_2_46_ASANA` â€” `asana Ã— S2`, `translation-verified-single`

*"sthira-sukham Äsanam"* (2.46). Two scope facts, both from the scholarship rather than the popular reading:

1. **2.46 and 2.47 are one sentence.** Per the bhÄá¹£ya, "arises" must be supplied: a steady-comfortable posture *arises* `prayatna-Å›aithilya-ananta-samÄpattibhyÄm` â€” from slackening of effort or from merging meditatively into infinity.
2. **It means the meditative seat, not the postural repertoire.** The bhÄá¹£ya lists seat-names (padma-, bhadra-, vÄ«ra-, svastika-, daá¹‡á¸Äsanaâ€¦). Maas (2018) shows the phrase is not a definition of posture practice in general.

Consequence recorded in the claim: `asana Ã— S2` anchors "a steady meditative seat", **never** "do these nine postures for this planet". The app's per-graha Äsana assignments stay `modern-compilation` at S6 â€” which is exactly what `graha_reference` already says about mudrÄs and prÄá¹‡ÄyÄma.

### Deferred: `pranayama Ã— S2`

Yoga-sÅ«tra 2.49 (`tasmin sati Å›vÄsapraÅ›vÄsayor gativicchedaá¸¥ prÄá¹‡ÄyÄmaá¸¥`) was not obtainable this session â€” sanskritdocuments returned 406, GRETIL's path 404, and the mantra.tips page for 2.49 404'd. The cell stays `blocked-witness`. No claim was written from memory.

### State

```
156 cells Â· 14 filled Â· 17 cell-claims (16 distinct) Â· 142 empty Â· 9 doctrine anchors
S2: mantra Â· dÄna Â· dhyÄna Â· seva Â· asana      â† five practice cells
S3: puja Â· homa Â· abhisheka Â· dana Â· japa Â· prayashchitta
classification: audited 14 Â· no-material 13 Â· blocked-witness 38 Â· backlog 91
```

## Item #25 â€” 5b-3: GRETIL Yoga-sÅ«tra file yields three cells (2026-10-25)

One 22 KB file (`gretil/corpustei/sa_pataJjali-yogasUtra.xml`, TEI, IAST) resolved the deferred `pranayama` **and** two more cells â€” and settled a question left open by item #19.

### `pranayama Ã— S2` â€” `YS_2_49_PRANAYAMA`, `sanskrit-single`

```
2.49  tasmin sati Å›vÄsapraÅ›vÄsayor gativicchedaá¸¥ prÄá¹‡ÄyÄmaá¸¥
2.50  bÄhyÄbhyantarastambhavá¹›ttir deÅ›akÄlasaá¹ƒkhyÄbhiá¸¥ paridá¹›á¹£á¹­o dÄ«rghasÅ«ká¹£maá¸¥
2.51  bÄhyÄbhyantaraviá¹£ayÄká¹£epÄ« caturthaá¸¥
```

PrÄá¹‡ÄyÄma is the cessation of in-/exhalation **once Äsana is achieved**; its three movements are measured by **place, time and count**; the fourth goes beyond both. `deÅ›a-kÄla` appears again â€” third verse this session where the context fields are textually present while remaining context, not claims.

Scope recorded: 2.50 gives the *measurement basis*, not a ratio and not a per-planet assignment. The app's per-graha prÄá¹‡ÄyÄma rows stay `modern-compilation` (S6).

### `asana Ã— S2` upgraded â†’ `sanskrit-verified`

GRETIL is a genuine second witness to 2.46â€“48, so the earlier `translation-verified-single` was too modest. Claim text now carries 2.47â€“48 verbatim, which previously I had only paraphrased.

### `svadhyaya Ã— S2` â€” `YS_2_44_SVADHYAYA`, `sanskrit-single`

```
2.43  kÄyendriyasiddhir aÅ›uddhiká¹£ayÄt tapasaá¸¥
2.44  svÄdhyÄyÄd iá¹£á¹­adevatÄsaá¹ƒprayogaá¸¥
2.45  samÄdhisiddhir Ä«Å›varapraá¹‡idhÄnÄt
```

**This settles part of item #19.** `iá¹£á¹­a-devatÄ` is a **classical term** â€” 2.44 says communion with one's iá¹£á¹­a-devatÄ comes *through svÄdhyÄya*. But the sÅ«tra gives no method for determining **which** deity; it names the fruit, not the derivation. So the earlier verdict sharpens rather than flips:

- the concept is classical (YS 2.44), so `ishta` refs are not modern inventions;
- the 12th-from-kÄrakÄá¹ƒÅ›a derivation remains **paddhati** â€” YS says "through svÄdhyÄya", BPHS says nothing, and neither computes it.

`deity.py` therefore keeps `ishta` refs at `RECEPTION`; the note can now say the *term* is classical while the *method* is reception.

### State

```
156 cells Â· 16 filled Â· 19 cell-claims (18 distinct) Â· 140 empty Â· 9 doctrine anchors
S2: mantra Â· dÄna Â· dhyÄna Â· seva Â· asana Â· pranayama Â· svadhyaya   â† seven cells
S3: puja Â· homa Â· abhisheka Â· dana Â· japa Â· prayashchitta           â† six cells
S1: mantra Â· S6: mantra, japa
classification: audited 16 Â· no-material 13 Â· blocked-witness 36 Â· backlog 91
```

## Item #26 â€” 5b-4: two dharmaÅ›Ästra verses anchor seven cells (2026-10-25)

GRETIL's TEI files for Manusmá¹›ti (`sa_manusmRti.xml`) and YÄjÃ±avalkyasmá¹›ti (`sa_yAjJavalkyasmRti.xml`) supplied clean `xml:id` locators. **Two verses filled seven cells** â€” the highest yield of any audit so far.

### `YAJ_3_313_NIYAMAS` â€” five parameters from one verse

```
YajÃ±S_3.313  snÄnaá¹ƒ maunopavÄsejyÄ svÄdhyÄyopasthanigrÄhÄá¸¥ |
             niyamÄ guruÅ›uÅ›rÅ«á¹£Ä Å›aucÄkrodhÄpramÄdatÄ ||
```

The niyamas are: **snÄna** (bathing), mauna (silence), **upavÄsa** (fasting), **ijyÄ** (worship), **svÄdhyÄya** (study), sexual restraint, **guruÅ›uÅ›rÅ«á¹£Ä** (service to the guru), purity, freedom from anger, non-carelessness.

Anchors `snana Ã— S2`, `puja Ã— S2`, `upavasa Ã— S2`, `svadhyaya Ã— S2` (a second claim alongside YS 2.44), and `seva Ã— S2` (a second claim alongside BG 9.27).

**Scope:** it is a **classification** â€” it says these are niyamas. No method, count, time, deity or initiation is given. `guruÅ›uÅ›rÅ«á¹£Ä` is service to one's own teacher, not a lineage requirement â€” and it is a *narrower* sense of seva than BG 9.27's "all action as offering", which is exactly why both sit in the cell.

### `MANU_11_212_UPAVASA` â€” upavÄsa as prÄyaÅ›citta; `prayashchitta Ã— S2`

```
Manu_11.212  gomÅ«traá¹ƒ gomayaá¹ƒ ká¹£Ä«raá¹ƒ dadhi sarpiá¸¥ kuÅ›odakam |
             ekarÄtropavÄÅ›aÅ› ca ká¹›cchraá¹ƒ sÄá¹ƒtapanaá¹ƒ smá¹›tam ||
```

A one-night fast inside the sÄá¹ƒtapana penance. **Safety note recorded in the claim:** the verse also prescribes ingesting cow-urine and cow-dung. It is textual evidence only, must never be rendered as an instruction, and any display needs the citation plus an explicit not-for-practice line.

### `MANU_2_189_VRATA` â€” `vrata Ã— S2`, strictly as a rule *about* vows

```
Manu_2.189  vratavad devadaivatye pitrye karmaá¹‡y atha á¹›á¹£ivat |
            kÄmam abhyarthito 'Å›nÄ«yÄd vratam asya na lupyate ||
```

One invited at a deva- or pitá¹›-rite may eat as he wishes; his vow is not broken. This anchors the **exemption**, not the undertaking â€” and no EkÄdaÅ›Ä«-style vrata may be cited to it.

### `tirtha` â€” refused, with a sharper reason

`tÄ«rtha` occurs in Manu only in the **ford/ghÄá¹­a** sense (4Ã—) and **not at all** in YÄjÃ±avalkya (0Ã—). Pilgrimage requires a purÄá¹‡ic tÄ«rtha-mÄhÄtmya, so the S2 cell now says exactly that instead of the vague "tÄ«rtha-mÄhÄtmya (KÄÅ›Ä«, PrayÄga)".

### State

```
156 cells Â· 21 filled Â· 27 cell-claims (21 distinct) Â· 135 empty Â· 9 doctrine anchors
S2: mantra Â· puja Â· dÄna Â· seva Â· vrata Â· upavasa Â· snana Â· dhyana
    Â· svadhyaya Â· prayashchitta Â· asana Â· pranayama              â† twelve cells
S3: six Â· S1: one Â· S6: two
classification: audited 21 Â· no-material 13 Â· blocked-witness 32 Â· backlog 90
```

## Item #27 â€” 5b-5: first PurÄá¹‡a cells â€” `tirtha` and `ratna` (2026-10-25)

GRETIL carried two purÄá¹‡as as TEI (`sa_garuDapurANa.xml`, `sa_agnipurANa.xml`); both fill zeros at S2.

### `AGNI_109_TIRTHA` â€” `tirtha Ã— S2`, `sanskrit-single`

Agni PurÄá¹‡a ch. 109 is titled **tÄ«rthamÄhÄtmya**. It gives the pilgrim's qualifications and the fruit:

- 109.1 *"mÄhÄtmyaá¹ƒ sarvatÄ«rthÄnÄá¹ƒ vaká¹£ye yad bhaktimuktidam"* â€” the greatness of all tÄ«rthas, which gives devotion and liberation.
- 109.2â€“3 the tÄ«rthayÄtrÄ«: hands, feet and mind restrained; knowledge, austerity, renown; free of accepting gifts, light in food, senses controlled, sinless â€” *"sarvayajÃ±aphalaá¹ƒ labhet"*.
- 109.3cdâ€“4ab reproach: **not fasting three nights**, not visiting tÄ«rthas, not giving gold and cows â€” that is what makes one poor.
- 109.5â€“7 Puá¹£kara as the supreme tÄ«rtha, aÅ›vamedha-fruit and brahma-loka for those who bathe there; 109.9â€“11 a tÄ«rtha list.

**Why this text and not dharmaÅ›Ästra:** `tÄ«rtha` in Manu is only the ford/ghÄá¹­a sense (4Ã—) and absent from YÄjÃ±avalkya (0Ã—) â€” the pilgrimage sense is purÄá¹‡ic. That earlier refusal is now satisfied rather than reversed. The three-night fast is recorded as a pilgrimage *qualification*, deliberately **not** split into a separate `upavasa` claim.

### `GARUDA_1_68_RATNA` â€” `ratna Ã— S2`, `sanskrit-single`

Garuá¸a ch. 68 is titled *ratna-tadviÅ›eá¹£a-vajra-parÄ«ká¹£aá¹‡a-Ädi-vará¹‡ana*. The operative line for the remedy domain:

```
GarP_1,68.51  yady api viÅ›Ä«rá¹‡akoá¹­iá¸¥ sabindurekhÄnvito vivará¹‡o vÄ |
              tad api dhanadhÄnyaputrÄn karoti sendrÄyudho vajraá¸¥ ||
```

Even a diamond with a broken tip, flaws or discolouration still makes wealth, grain and sons; 68.52 has its wearer enjoying the whole circle of neighbouring kings.

**Scope, stated loudly in the claim:** the purÄá¹‡a gives gem qualities and a stated *fruit* of the diamond. It does **not** assign gems to planets and never says "wear X for Åšani". The app's planetâ†’gemstone rows remain as before, and a guaranteed-outcome claim is precisely what the output rules forbid â€” the verse is recorded, not promised.

### State

```
156 cells Â· 23 filled Â· 29 cell-claims (23 distinct) Â· 133 empty Â· 9 doctrine anchors
S2: 14 practice cells (adds tirtha, ratna)   S3: 6   S1: 1   S6: 2   S4/S5: 0
classification: audited 23 Â· no-material 13 Â· blocked-witness 30 Â· backlog 90
```

Two zeros gone. Remaining zero-coverage parameters: `devata Â· yantra Â· rudraksha Â· bhasma Â· ausadha Â· mudra Â· muhurta Â· cakra Â· music`.

## Item #28 â€” 5b-6: `mudra` anchored at S6 by two haá¹­ha witnesses, and the first explicit adhikÄra (2026-10-25)

GRETIL carries both haá¹­ha texts as TEI: `sa_svAtmArAma-haThayogapradIpikA.xml` (verse ids `HYP_N.M` inline) and `sa_gheraNDasaMhitA.xml` (xml:id `GhS_N.M`). Both fill the S6 `mudra` cell, and the two **disagree on the count** â€” which is recorded, not resolved.

### `HYP_3_6_9_MUDRAS` â€” the daÅ›a-mudrÄ

```
HYP 3.6-7  mahÄmudrÄ mahÄbandho mahÄvedhaÅ› ca khecarÄ« |
           uá¸á¸Ä«yÄnaá¹ƒ mÅ«labandhaÅ› ca bandho jÄlandharÄbhidhaá¸¥ ||
           karaá¹‡Ä« viparÄ«tÄkhyÄ vajrolÄ« Å›akti-cÄlanam |
           idaá¹ƒ hi mudrÄ-daÅ›akaá¹ƒ jarÄ-maraá¹‡a-nÄÅ›anam ||
HYP 3.9    gopanÄ«yaá¹ƒ prayatnena yathÄ ratna-karaá¹‡á¸akam |
           kasyacin naiva vaktavyaá¹ƒ ...
```

Ten: mahÄmudrÄ, mahÄbandha, mahÄvedha, khecarÄ«, uá¸á¸Ä«yÄna, mÅ«labandha, jÄlandhara-bandha, viparÄ«takaraá¹‡Ä«, vajrolÄ«, Å›akti-cÄlana. Called the **mudrÄ-daÅ›aka**, "destruction of old age and death".

### `GHERANDA_3_MUDRAS` â€” the twenty-five

```
GhS 3.1-3  mahÄmudrÄ nabhomudrÄ uá¸á¸Ä«yÄnaá¹ƒ jalaá¹ƒdharam | ... |
           aÅ›vinÄ« pÄÅ›inÄ« kÄkÄ« mÄtaá¹…gÄ« ca bhujaá¹ƒginÄ« |
           paÃ±caviá¹ƒÅ›atimudrÄÅ› ca siddhidÄ iha yoginÄm ||
GhS 3.4    mudrÄá¹‡Äá¹ƒ paá¹­alaá¹ƒ devi kathitaá¹ƒ tava saá¹ƒnidhau |
           yena vijÃ±ÄtamÄtreá¹‡a sarvasiddhiá¸¥ prajÄyate ||
GhS 3.94-6 idaá¹ƒ tu mudrÄpaá¹­alaá¹ƒ ... Å›aá¹­hÄya bhaktihÄ«nÄya na deyaá¹ƒ yasya kasyacit |
           á¹›jave Å›ÄntacittÄya gurubhaktiparÄya ca ||
```

**The count is 25 vs 10, and they are not the same set** â€” Gheraá¹‡á¸a adds nabhomudrÄ, taá¸ÄgÄ«, mÄá¹‡á¸ukÄ«, Å›ÄmbhavÄ«, paÃ±cadhÄraá¹‡Ä, aÅ›vinÄ«, pÄÅ›inÄ«, kÄkÄ«, mÄtaá¹…gÄ«, bhujaá¹ƒginÄ«, yoni. Both sit in the cell; the matrix does not pick one.

**Transcription observation (not an emendation):** the names in 3.1â€“3.3 total 21, which reaches 25 only if `paÃ±cadhÄraá¹‡Ä` stands for the five dhÄraá¹‡Äs the chapter describes separately. Recorded as arithmetic on the received text, no correction attempted.

### The scope boundary that actually matters

Every mudrÄ in both lists is a **whole-body lock or seal** â€” mahÄmudrÄ, the three bandhas, khecarÄ«, viparÄ«takaraá¹‡Ä«, vajrolÄ«. **None is a finger gesture.** So the app's planetâ†’finger-seal rows (`graha_reference._MUDRA_SOURCE`, which already disclaimed them as "modern â€¦ NOT attested in HYP ch.3 or Gheranda ch.3") are now backed by two primary witnesses rather than by assertion. Hand-mudrÄ (aá¹…guli-mudrÄ) is pÅ«jÄ/Ägama material and remains unanchored â€” `mudra Ã— S5` is now an explicit `blocked-witness` entry ("aá¹…guli-mudrÄ / nyÄsa paddhati â€” no edition obtained"), not a default backlog cell, because that is precisely the cell the finger-seal rows would need.

### First non-`UNKNOWN` adhikÄra in the project

`CLAIM_ADHIKARA` was empty until now; every surfaced cell displayed `conditioned`. Both mudrÄ claims are set to **`GURU_REQUIRED`**, from the texts' own words:

- HYP 3.9 â€” *"guard it with effort â€¦ never to be spoken to anyone"*.
- Gheraá¹‡á¸a 3.5 â€” *"not to be given to anyone at random"*; 3.95â€“96 â€” **not** to the deceitful or the faithless, **but** to the straightforward, the calm-minded and the guru-devoted.

Gheraá¹‡á¸a 3.95â€“96 is the project's first **positive** qualification list: a named recipient class, not a blanket secrecy clause. It is the closest thing either text gives to an adhikÄra rule, and it is why the value is `GURU_REQUIRED` rather than `CONDITIONED` â€” receipt presumes a teacher-relationship, so rendering it as merely "conditioned" would understate it.

The two self-check invariants were therefore rewritten: `every filled cell displays "conditioned"` â†’ `no filled cell displays "open", and none is null`. The old assert encoded an assumption (all adhikÄra unknown) that the evidence has now falsified; the new one encodes the rule that actually matters.

### State

```
156 cells Â· 24 filled Â· 31 cell-claims (25 distinct) Â· 132 empty Â· 9 doctrine anchors
S2: 14 Â· S3: 6 Â· S6: 3 (mantra, japa, mudra) Â· S1: 1 Â· S4/S5: 0
classification: audited 24 Â· no-material 13 Â· blocked-witness 30 Â· backlog 89
adhikÄra: 2 claims GURU_REQUIRED, all others UNKNOWNâ†’conditioned
```

Remaining zeros: `devata Â· yantra Â· rudraksha Â· bhasma Â· ausadha Â· muhurta Â· cakra Â· music`.

## Item #29 â€” 5b-7: `asana` at S6 from the same two witnesses (2026-10-25)

The haá¹­ha Äsana chapters were already on disk from item #28's fetch, so this cost one probe. `asana` now holds **two layers** that answer different questions.

### `HYP_1_19_36_ASANA` â€” the limb, its fruit, the traditional count

```
HYP 1.19  haá¹­hasya prathamÄá¹…gatvÄd Äsanaá¹ƒ pÅ«rvam ucyate |
          kuryÄt tad Äsanaá¹ƒ sthairyam Ärogyaá¹ƒ cÄá¹…ga-lÄghavam ||
HYP 1.35  caturaÅ›Ä«ty ÄsanÄni Å›ivena kathitÄni ca |
          tebhyaÅ› catuá¹£kam ÄdÄya sÄrabhÅ«taá¹ƒ bravÄ«my aham ||
HYP 1.36  siddhaá¹ƒ padmaá¹ƒ tathÄ siá¹ƒhaá¹ƒ bhadraá¹ƒ veti catuá¹£á¹­ayam |
```

Ä€sana is the **first limb of haá¹­ha**, giving steadiness, health and lightness of limb; eighty-four were taught by Åšiva, of which four are the essence â€” siddha, padma, siá¹ƒha, bhadra â€” and siddhÄsana is chief.

### `GHERANDA_2_1_6_ASANA` â€” the thirty-two

```
GhS 2.1  ÄsanÄni samastÄni yÄvanto jÄ«vajantavaá¸¥ |
         caturaÅ›Ä«ti laká¹£Äá¹‡i Å›ivena kathitaá¹ƒ purÄ ||
GhS 2.2  teá¹£Äá¹ƒ madhye viÅ›iá¹£á¹­Äni á¹£oá¸aÅ›onaá¹ƒ Å›ataá¹ƒ ká¹›tam |
         teá¹£Äá¹ƒ madhye martyaloke dvÄtriá¹ƒÅ›ad Äsanaá¹ƒ Å›ubham ||
```

Eighty-four **lakh** Äsanas (as many as living beings), of which eighty-four (Å›ataá¹ƒ á¹£oá¸aÅ›onam) are distinguished and **thirty-two are taught** â€” then the thirty-two names, transcribed at 2.3â€“2.6 and totalling exactly 32 as claimed, no defect.

**The 84 vs 84-lakh question is not a conflict.** HYP's 84 and Gheraá¹‡á¸a's 84 are the same *distinguished* tier; Gheraá¹‡á¸a just supplies the larger frame above it (84 lakh âŠƒ 84 âŠƒ 32). Recorded as compatible, deliberately not pushed into `CONFLICTS` â€” registering a contradiction that the texts don't have would be its own false claim. One transcription note: `uá¹£á¹­ra` appears as `coá¹£á¹­ra` at 2.6 in the raw line but the normalised `seg` in the same file reads `uá¹£á¹­ra`.

### AdhikÄra check, and a useful negative

Ä€sana has **no** eligibility statement in HYP ch. 1 or Gheraá¹‡á¸a ch. 2 â€” so both claims stay `UNKNOWN` â†’ display `conditioned`, while their sibling `mudra` cells from the *same two files* are `GURU_REQUIRED`. That contrast is now a test (`test_adhikara_is_per_cell_not_per_parameter`): adhikÄra is a property of the claim, never of the text, the parameter or the stratum.

### State

```
156 cells Â· 25 filled Â· 33 cell-claims (27 distinct) Â· 131 empty Â· 9 doctrine anchors
S2: 14 Â· S6: 4 (mantra, japa, mudra, asana) Â· S3: 6 Â· S1: 1 Â· S4/S5: 0
`asana` spans S2 (YS 2.46, the definition) + S6 (HYP/Gheraá¹‡á¸a, the tradition)
classification: audited 25 Â· no-material 13 Â· blocked-witness 29 Â· backlog 89
```

Remaining zeros (unchanged): `devata Â· yantra Â· rudraksha Â· bhasma Â· ausadha Â· muhurta Â· cakra Â· music`.

## Item #30 â€” `muhurta` removed from the parameter axis; evidence verdict for the remaining 25 (2026-10-25)

User ruling: **drop `muhurta` as a practice parameter.** It was six generated cells whose entire content was a prediction about what a text *would* say if someone read it. No verse was ever opened for it: two cells were declared `no-material` on inference, one `blocked-witness` on the name of a book, three were `backlog`. A row that never holds evidence cannot report on evidence.

Not removed: `muhurta_engine.py` (rahu-kÄla, yamagaá¹‡á¸a, gulika, abhijit, brahma-muhÅ«rta). That is chart-engine astronomy, it is computed, and it stays in the report. The parameter was the thing pretending to be an audited practice.

### Code change (same commit)

| item | before | after |
|---|---|---|
| `PRACTICE_PARAMETERS` | 26 | 25 (16 core + 9 app-served) |
| grid | 26 Ã— 6 = 156 | 25 Ã— 6 = 150 |
| `NO_MATERIAL_CELLS` | 15 entries | 13 (`muhurta Ã— S4`, `muhurta Ã— S5` removed) |
| `BLOCKED_WITNESS_CELLS` | 29 entries | 28 (`muhurta Ã— S2` removed) |
| snapshot asserts | 156/131/13/29/89 | 150/125/11/28/86 |
| `test_coverage_counts_remain_*` | 156 snapshot | 150 snapshot + `"muhurta" not in PRACTICE_PARAMETERS` |

### State

```
150 cells Â· 25 filled Â· 33 cell-claims (27 distinct) Â· 125 empty Â· 9 doctrine anchors
S1: 1 Â· S2: 14 Â· S3: 6 Â· S6: 4 Â· S4/S5: 0
classification: audited 25 Â· no-material 11 Â· blocked-witness 28 Â· backlog 86
checks: py -m vedic_astrology.scripture_grounding â†’ PASS; 158 tests pass
```

### Evidence verdict â€” all 25 parameters

**18 parameters hold at least one audited cell.** Only **4** of those are graha-triggered (`puja`, `homa`, `dana`, `japa` via BPHS ch. 84). The other 14 are general prescription: the verse is the same for every user and the chart changes nothing.

| parameter | layers | status |
|---|---|---|
| mantra | S1, S2, S6 | audited |
| japa | S3, S6 | audited (S3 = BPHS 84 per-graha counts) |
| puja | S2, S3 | audited (S3 = principle only, no procedure) |
| homa | S3 | audited (per-graha samidh + Ähuti counts) |
| abhisheka | S3 | audited (BPHS 87.4â€“13) |
| dana | S2, S3 | audited (S3 = per-graha daká¹£iá¹‡Ä) |
| seva | S2 | audited (BG 9.27 + YÄjS 3.313) |
| vrata | S2 | audited (Manu 2.189 â€” an exemption rule, not a vow vidhi) |
| upavasa | S2 | audited (Manu 11.212 + YÄjS 3.313) |
| tirtha | S2 | audited (Agni 109) |
| snana | S2 | audited (YÄjS 3.313 only â€” a name in a list) |
| dhyana | S2 | audited (BG 6) |
| svadhyaya | S2 | audited (YS 2.44 + YÄjS 3.313) |
| prayashchitta | S2, S3 | audited |
| ratna | S2 | audited (Garuá¸a 1.68 â€” mythic origin, no wearing vidhi) |
| pranayama | S2 | audited (YS 2.49) |
| asana | S2, S6 | audited (YS 2.46 definition + HYP/Gheraá¹‡á¸a tradition) |
| mudra | S6 | audited, `adhikÄra = guru_required` |

**7 parameters hold zero cells.** Verdict on each â€” *what text would have to be read before a single cell can exist:*

| parameter | why empty | obtainable? | cost |
|---|---|---|---|
| `bhasma` | S2 names Agni PurÄá¹‡a vibhÅ«ti chapters; S5 Ägama absent | **yes, free** â€” Agni PurÄá¹‡a is on GRETIL now | one read; likely 1 cell (S2) |
| `music` | S1 SÄmaveda; S4 GÄndharvaveda; S6 grahaâ†’rÄga is modern | **partly** â€” SÄmaveda Saá¹ƒhitÄ is on GRETIL now | 1 cell for chant; the grahaâ†’rÄga link has no classical text, so it stays modern-compilation |
| `ausadha` | S4 names Caraka / SuÅ›ruta | **partly** â€” GRETIL has Caraka *selected parts* only | possible first S4 cell; **never infer, and never render as a recommendation** |
| `rudraksha` | S1 RudrÄká¹£a-jÄbÄla Upaniá¹£ad; S2 Åšiva PurÄá¹‡a VidyeÅ›vara | **yes, off-GRETIL** â€” not in the GRETIL index (re-checked); needs sanskritdocuments / archive.org | 1 fetch + read; registering at S1 promotes a minor late upaniá¹£ad to rank 1 â†’ must carry `minor upaniá¹£ad Â· late` |
| `cakra` | S5/S6 names á¹£aá¹­cakra sources | **no, not from texts in hand** â€” HYP and Gheraá¹‡á¸a were re-checked today and do not carry á¹£aá¹­cakra doctrine (only GhS 6.9 `sahasrÄra-mahÄpadma` and 5.82 anÄhata-nÄda) | needs á¹¢aá¹­-cakra-nirÅ«paá¹‡a (S6) or ÅšÄradÄtilaka OCR (PDF already on disk, image-only); inference is appropriate here as labelled contemplative material |
| `yantra` | S1/S4 no-material; the real sources are Ägama/ÅšÄradÄtilaka | **yes, with OCR** â€” `saradatilaka.pdf` is on disk but image-only | OCR + read; S5 would stop being 0/25 |
| `devata` | S3 = BPHS 3.18, defective in every witness held (item #17). **5 of its 6 cells are `backlog`, not blocked** | **maybe** â€” needs a third *Sanskrit* witness with an apparatus, not a translation | cheap pre-test first: does the candidate print differ from MiÅ›ra? If not, the defect is archetypal and the spend is wasted |

### Findings logged by this item (not fixed here)

- **F1 â€” `seva Ã— S1` is mislabelled.** Its reason reads "no Å›ruti source for sevÄ as a practice", which asserts absence; that is `no-material` or `backlog`, not `blocked-witness` (which means *a known text, no usable witness*). One-line move, but it changes a stratum-wide absence claim, so it waits for a ruling like `muhurta` did.
- **F2 â€” `japa Ã— S1` is optimistic.** The named witness is the GÄyatrÄ« (RV 3.62.10). The verse is the *object* of japa, not an instruction to perform it; the japa-vidhi is smá¹›ti/paddhati. Expect this cell to end as `no-material` rather than filled.
- **F3 â€” `bhasma Ã— S2` says "blocked" for a text that is free and online.** Blocked-witness should mean *costs money*, not *nobody has opened it yet*.
- **F4 â€” `devata` is mostly unexamined.** Only S3 has a named text; the other five cells have no text family written down at all. The parameter looks "blocked" in summary but is 5/6 `backlog`.
- **F5 â€” `devata Ã— S2` is a decision, not a gap.** ÅšB 2.3.2â€“9 (sanskrit-verified, already anchored) names deities per declared desire. It is deliberately doctrine-scoped on the desire axis. If the user wants a `devata` row filled by an audited verse rather than by a defective graha list, that verse is already in hand â€” but *desire â†’ deity* is not *graha â†’ deity*, and conflating them is item #17's exact error.

**Bottom line:** deleting `muhurta` changes no evidence, only the honesty of the denominator â€” 150 cells, 25 filled, 18/25 parameters with at least one audited cell, and 7 zeros. What each zero actually costs was tested afterwards; **do not read this sentence as the verdict â€” read #30a**, which corrected four of the seven.

### Item #30a â€” the seven verdicts, tested (2026-10-25)

Each claim above was tested by opening the named source. **Four of the seven were wrong.** Test artifacts in `%TEMP%\opencode`: `agni.xml`, `siva.xml`, `sama.xml`, `caraka.xml`, `bphs3.txt`, `satcakra.txt`.

| parameter | verdict in #30 | test run | result |
|---|---|---|---|
| `bhasma` | free â€” "Agni PurÄá¹‡a vibhÅ«ti chapters" | Agni: `vibhÅ«ti` hit 5Ã— but **all are a goddess's name** in dÄ«pikÄ lists (`dÄ«ptÄ sÅ«ká¹£mÄ jayÄ bhadrÄ vibhÅ«tir vimalÄ`); `bhasma` = 41 verse-lines, only one ritual line (AP 81.79, bhasma-snÄna inside an astra rite). **Åšiva PurÄá¹‡a 1,18.58â€“82 is the real witness**: preparation (`Å›ivÄgni-ja`), `tata-karmÄnteá¹£u dhÄrayet` (58â€“62), `pÅ«jÄrthaá¹ƒ sajalaá¹ƒ bhasma tripuá¹‡á¸reá¹‡aiva dhÄrayet` (79), `bhasma vai Å›iva-mantreá¹‡a dhá¹›tvÄ` (81), forehead tilaka (82) | **PASS, wrong text named.** Agni is thin; Åšiva PurÄá¹‡a is free and complete |
| `music` | free â€” SÄmaveda on GRETIL | file = **Ärcika only** (Kauthuma Å›ÄkhÄ, reference `Ärcika/prapÄá¹­haka/ardha/daÅ›ati/verse/line`), 229 KB of verses; `sÄman` 1 hit, `stobha` 3, `gÄna` 0, no `<lg>` at all | **FAIL.** The corpus is present, the *statement* is not. Expect `no-material`, not a free cell |
| `rudraksha` | needs off-GRETIL fetch | **Åšiva PurÄá¹‡a 1,25 = RudrÄká¹£a-mÄhÄtmya**, colophon confirms `prathamÄyÄá¹ƒ vidyeÅ›varasaá¹ƒhitÄyÄá¹ƒ ... rudrÄká¹£amÄhÄtmya-vará¹‡ano nÄma paÃ±caviá¹ƒÅ›o'dhyÄyaá¸¥`. Mukhiâ†’form is in the text: 25.67 (3-mukhi = sÄdhana-da), 25.73 (8-mukhi = Vasu/Bhairava), 25.77 (11), 25.78 (12, on the hair), 25.80 (14 = ParamaÅ›iva), 25.81 states the classification itself (`rudrÄká¹£a-bhedÄ ... mukha-bhedataá¸¥`). Graha words in the chapter: **zero** | **PASS, cheaper than stated.** S2 is free today; only S1 (JÄbÄla upaniá¹£ad) still needs the fetch. mukhiâ†’planet remains modern |
| `yantra` | needs OCR | `saradatilaka.pdf`, 72 pages, **0 extractable chars on the first six pages** (pymupdf) | **PASS (confirmed).** OCR is unavoidable |
| `cakra` | needs a new source | GRETIL: no á¹£aá¹­cakra text. archive.org: `sat_chakra_Nirupana` (djvu.txt 265 KB) + *The Serpent Power* `dli.ministry.26996`. The djvu text is **English only, 0 Devanagari** â€” Sanskrit pages are images. Still teaches the material (MÅ«lÄdhÄra 49 hits, SvÄdhiá¹£á¹­hÄna 29) | **PASS, weaker than claimed.** Obtainable today at `translation-verified-single`; the OCR at hand is a website dump, not an edition |
| `ausadha` | partly â€” Caraka selected parts | GRETIL Caraka = **SÅ«trasthÄna 1 only** (`dÄ«rghaá¹ƒjÄ«vitÄ«ya`, 3,902 lines, with Ä€yurvedadÄ«pikÄ) | **PASS (confirmed).** Definition-level at best; never a recommendation |
| `devata` | may be unsolvable by print | third free witness = English translation (657 KB, **0 Devanagari**). Ch. 3, v. 18: *"Fire (Agni) (?), Water (Varuna), Subrahmanya, Maha Vishnu, Indra, Shachi Devi and Brahma (?) are the presiding deities of the 7 Grahas"* â€” **seven names, two with the translator's own "(?)"** | **PASS, and sharper.** The only free 3rd witness *patches* the sixthâ†’seventh gap with a query mark. Inadmissible; the laundering risk was real, not hypothetical |

**Consequences for the plan**

1. **`rudraksha Ã— S2` and `bhasma Ã— S2` are ready to register today**, both from Åšiva PurÄá¹‡a 1 (VidyeÅ›vara-saá¹ƒhitÄ) on GRETIL â€” the exact text family already named in `BLOCKED_WITNESS_CELLS`. Confidence would be `sanskrit-single` (one Sanskrit witness, no second transcription), adhikÄra `UNKNOWN` â†’ conditioned.
2. **`music Ã— S1` should expect `no-material`.** Nobody should spend an hour on it believing a cell is waiting.
3. **`cakra`** is `translation-verified-single` territory (Woodroffe), not Sanskrit; and the free OCR is a site dump, so budget for the book scan.
4. **`devata`** now has a concrete reason to stop: the free third witness is a translation whose "(?)" marks are the defect visible in English. A Sanskrit print of *that* lineage (the one the translator used) is the only thing that can settle it â€” not any translation.
5. **Not changed in code.** No claim is registered, so `blocked-witness` stays literally true ("no usable witness in hand"). The reason strings for `bhasma Ã— S2` and `rudraksha Ã— S2` now point at a text that is free and located; they should be rewritten when the claims are registered, not before.

## Item #31 â€” `yantra` and `ausadha` removed; what the remaining 5 zeros cost (2026-10-26)

User ruling: **drop `yantra` and `ausadha`.** Two different reasons, one outcome â€” neither can ever hold evidence this system may render:

- `yantra` â€” the only source is ÅšÄradÄtilaka, and the PDF in hand has **zero extractable characters** (item #30a, tested). Every candidate cell costs OCR before it exists. Not wrong, just not now.
- `ausadha` â€” the parameter is *medical*. Caraka is definition-only on GRETIL (SÅ«trasthÄna 1), and no label makes an inferred herb safe. Removing the row removes the temptation permanently; a herb claim could only ever have been rendered as a note, never a recommendation.

### Code change

| item | before | after |
|---|---|---|
| `PRACTICE_PARAMETERS` | 25 | 23 (16 core + 7 app-served) |
| grid | 25 Ã— 6 = 150 | 23 Ã— 6 = 138 |
| `NO_MATERIAL_CELLS` | 11 entries | 9 (`yantra Ã— S1`, `yantra Ã— S4`) |
| `BLOCKED_WITNESS_CELLS` | 28 entries | 27 (`ausadha Ã— S4` â€” Caraka) |
| snapshot asserts | 150/125/11/28/86 | 138/113/9/27/77 |
| self-check | `query("ausadha") == []` | `query("bhasma") == []` (same intent, live parameter) |

`graha_reference.py` still carries `yantra` and `ausadha` columns. Those are **chart-engine correspondence data**, not audited claims, and removing them would break the report UI â€” a different change, not made here.

### State

```
138 cells Â· 25 filled Â· 33 cell-claims (27 distinct) Â· 113 empty Â· 9 doctrine anchors
classification: audited 25 Â· no-material 9 Â· blocked-witness 27 Â· backlog 77
checks: self-check PASS Â· 158 tests pass
```

### Q1 â€” can the remaining zeros get evidence?

**5 zeros remain: `devata`, `rudraksha`, `bhasma`, `cakra`, `music`.** After the item #30a tests, **4 of the 5 have a real source, and 3 of those are free today:**

| parameter | source found | cell it would fill | cost |
|---|---|---|---|
| `rudraksha` | Åšiva PurÄá¹‡a 1,25 (RudrÄká¹£a-mÄhÄtmya), GRETIL â€” mukhiâ†’form at 25.67/73/77/78/80, classification stated at 25.81 | S2 | **free, one read** |
| `bhasma` | Åšiva PurÄá¹‡a 1,18.58â€“82 â€” preparation, `karmÄnteá¹£u dhÄrayet`, `pÅ«jÄrthaá¹ƒ sajalaá¹ƒ bhasma tripuá¹‡á¸reá¹‡aiva dhÄrayet` (79), Åšiva-mantra (81) | S2 | **free, one read** |
| `music` | **NÄá¹­yaÅ›Ästra 1.17** (`sÄmabhyo gÄ«tam eva ca` â€” song taken from the SÄmans) and **ch. 28â€“30** (svara/jÄti/dhruvÄ-gÄna, 141 + 126 + 12 verses), GRETIL. Second candidate: **HYP 4.67â€“93**, nÄdÄnusandhÄna (`nÄda evÄnusandheyo yoga-sÄmrÄjyam icchatÄ`, 4.93) | S6 | **free, both in hand** |
| `cakra` | á¹¢aá¹­-cakra-nirÅ«paá¹‡a via Woodroffe's *Serpent Power* (archive.org `sat_chakra_Nirupana`, `dli.ministry.26996`) | S6 | free but `translation-verified-single`; Sanskrit is page images |
| `devata` | none â€” BPHS 3.18 defective in both Sanskrit witnesses; the only free third witness is an English translation that supplies BrahmÄ with a `(?)` | â€” | **no free path** |

So the honest answer to "can we solve the rest": **yes for 4, with 3 costing only reading time.** `music Ã— S1` stays empty â€” the SÄmaveda saá¹ƒhitÄ carries the verses, not a practice statement â€” but `music Ã— S6` does not.

### Q2 â€” general evidence or specific evidence?

**Mostly general.** Of the 18 audited parameters, only **4 carry per-graha content**, and one of those is a principle rather than a procedure:

| trigger | parameters | what it actually means |
|---|---|---|
| **per-graha** | `japa`, `homa`, `dana` (all BPHS 84, sanskrit-verified) | a real per-planet row: japa counts 7,000â€“16,000; 9 samidh + 108/28 Ähutis; 9 daká¹£iá¹‡Ä items (black cow for Åšani) |
| **per-graha, principle only** | `puja` (BPHS 84.26â€“27, translation) | "appease the planet causing harm" â€” no colour, no bali, no procedure |
| **calendar/occasion** | `abhisheka`, `prayashchitta` | chaturdaÅ›Ä« / amÄvasyÄ procedures â€” timed, not personal |
| **general** | the other 12 â€” `mantra`, `seva`, `vrata`, `upavasa`, `tirtha`, `snana`, `dhyana`, `svadhyaya`, `ratna`, `pranayama`, `asana`, `mudra` | identical for every user; the chart changes nothing |

And strength of the 27 distinct claims:

```
sanskrit-verified        8   (two witnesses, or a verified transcription)
sanskrit-single         11   (one Sanskrit transcription, no second)
translation-verified     7   (no Sanskrit read; BG, BPHS 86/87, BPHS 84.26-27)
modern-compilation       1   (navagraha bÄ«ja set)
```

**Read that as: a personalised report today would personalise 3 parameters properly (`japa`, `homa`, `dana`), 1 by principle (`puja`), 2 by calendar, and would show 12 general practices the chart did not select.** Presenting the 12 as chart-derived would be the lie this matrix exists to prevent.

## Standing label corrections (project-wide)- `permission_status: unresolved` per-desire unless individually verified.
- BAU 6.4.14â€“18 = "ritual-context conception / offering-quality rites," never "vrata."
- ÅšB 2.3.10â€“11 requires four-part audit before use in a universal rule â€” now satisfied; see Item #4.
- Pracetas / Varuá¹‡a = translation-variant pair â€” **RESOLVED (item #9 verdict 3)**: text = `pracetas`; Varuá¹‡a is translation-level identification.

## Source vault

- vedabase.io / vedabase.cc / gitabase.com / vedapath.app â€” ÅšB 2.3.10â€“11 verse text. ÅšB 2.3.2â€“9: **vedabase.io + vedabase.cc only** (gitabase/vedapath 403/404; GRETIL has BhP absent â€” Hellwig mirror checked).
- á¹šgveda (audit item #10): GRETIL live per-mandala files `https://gretil.sub.uni-goettingen.de/gretil/1_sanskr/1_veda/1_sam/1_rv/rv_hn07u.htm` (index page 403 â€” direct file URLs work; byte-verified UTF-8); GitHub mirror `INDOLOGY/GRETIL-mirror` (tree list via GitHub API). VÄjasaneyÄ«-Saá¹ƒhitÄ / TS-Saá¹ƒhitÄ = TITUS-locked on GRETIL ("converted not available"); vedapath.app gives per-verse accented Devanagari + padapatha but **Invoke-WebRequest gets 403 â€” the `webfetch` tool reaches it** (used for VS 3.60 in item #10).
- prabhupadabooks.com / vedabase.net / vanisource.org / vaniquotes.org â€” favoured-lineage translations & purports (rare those pages, use exa snippets).
- wisdomlib.org â€” Tagare AITM translation (verse-page URLs unstable; obtain chapter page then resolve the verse anchor).
- archive.org item `in.ernet.dli.2015.190677` (AITM Vol 7 full-text dump; local: `aitm7.txt` in Temp/opencode â€” treat as disposable; re-download if needed).
- GRETIL, TITUS â€” BAU & SB texts.
- ChÄndogya-Upaniá¹£ad (audit item #11): GRETIL mÅ«la IAST `https://gretil.sub.uni-goettingen.de/gretil/1_sanskr/1_veda/4_upa/chup___u.htm` (+ `chupsb_u.htm` Åšaá¹…karabhÄá¹£ya line available); wisdomlib Devanagari per-verse pages (`doc239174/183/191`-lineage, Motilal/Lokeswarananda ed.) â€” GRETILâ†”commentary khaá¹‡á¸a numbering runs **+1 from GRETIL 5.6.2** in the five-fires stretch (locators cite GRETIL).
- archive.org item `bibek-debroy-the-bhagavata-purana-set-3-vols-srimad-bhagavatam-2018-penguin` â€” possible second independent lineage; classified translation, **not yet audited.**
- MahÄbhÄrata (audit item #12): GRETIL mÅ«la IAST `https://gretil.sub.uni-goettingen.de/gretil/1_sanskr/2_epic/mbh/mbh_13_u.htm` (index 403 â€” direct file URLs work; markers inline `13,135.NNNx` incl. apparatus suffixes `*063x_NN` / `@018_NNNN`); VedKosh `https://www.vedkosh.com/stotram/vishnu-sahasranama-stotram` (full Devanagari+IAST 108-shloka pÄá¹­ha); Ganguli translation: sacred-texts 403 â†’ wisdomlib `doc826474` (Section CXLIX; the standard 108-shloka page run `doc826326+section-1`, book-13 = doc826323).
- Navagraha bÄ«ja set (audit item #13): **no primary-text witness exists.** GRETIL has no navagraha-bÄ«ja file; ÅšÄradÄtilaka Avalon PDF (`aghori.it/Sarada-tilakaTantram%20Arthur%20Avalon.pdf`) is image-only; archive.org `mantra-mahodadhi` Devanagari OCR unusable. Witnesses are compilations: `astrojanampatrika.com/mantra/navagraha-mantra` (Purohit Darpan line) + `astrobhava.com/mantra/navagraha-beej-mantra/` (six scripts; states "tantric formulas of no known author" and the BPHS Vedic-verse distinction). BPHS = Vedic verses + counts, never these bÄ«jas.
- VÄlmÄ«ki RÄmÄyaá¹‡a (audit item #14): GRETIL Baroda Critical Edition mÅ«la `https://gretil.sub.uni-goettingen.de/gretil/1_sanskr/2_epic/ramayana/ram_06_u.htm` (constituted mÅ«la only â€” Ä€ditya-há¹›dayam relegated to Baroda App. I No. 65); Southern/vulgate recension dual witnesses: `https://www.valmikiramayan.net/utf8/yuddha/sarga105/yuddharoman105.htm` (IAST + K. M. K. Murthy translation) + `https://shlokam.org/shloka/aditya-hrudayam.htm` (Devanagari + IAST + English).
- Navagraha-stotra (audit item #15): `https://sanskritdocuments.org/doc_z_misc_navagraha/navanew.html` (Devanagari + English, trans. Vidhyanath Rao & Srinivas Kalyanaraman) + `https://sa.wikisource.org/wiki/à¤¨à¤µà¤—à¥à¤°à¤¹à¤¸à¥à¤¤à¥‹à¤¤à¥à¤°à¤®à¥` (Devanagari, author VedavyÄsa); manuscript records `https://www-archiv.fdm.uni-hamburg.de/ngmcp/A_1117-15_Navagrahastotra.html` and `.../A_1173-28%25282%2529_Navagrahstotra.html` (NGMCP, both "VyÄsa"); variant witnesses `vignanam.org/english/nava-graha-stotram.html`, `devdhun.com/navagraha-stotram`. PurÄá¹‡a-attributed navagraha hymns that are NOT this text: Bá¹›haddharma PurÄá¹‡a UK 11 (`sanskritdocuments navagrahastavaHvyAsakRRitaH.itx`) and BrahmÄá¹‡á¸a PurÄá¹‡a `navagrahapÄ«á¸Äharastotra` (same wikisource page).

## Next steps after this doc

- Audit-persist â†’ **grow anchored cells** one at a time (pick cell â†’ Sanskrit + independent translation â†’ record anchor). Cheap per cell.
- Build is **on hold** until engine-critical cells are covered and labelled. Anchor inventory above is the gate.


## Research task: Fill devata x S5 (NEGATIVE after GRETIL search)

See RESEARCH_TASK_DEVATA_S5.md for the full specification.

- Goal: Register verified S5 (Agama-Tantra) claims for deity-specific worship procedures.
- Priority deities: Subrahmanya/Kartikeya, Vishnu, Shiva, Devi, Ganesha, Navagraha.
- Sources identified on GRETIL: Mrigendra Agama, Satvata Tantra, Vaikhanasa Mantra Prashna, Devi Kalottara Agama, Kirana Tantra, Skanda Purana, and 7 others (~4.5 MB total).
- Rules: No engine data in S5. No general worship-devas verses. Graha link only if verse explicitly names graha. deity_reference route auto-displays registered claims.
- Status: NEGATIVE after targeted GRETIL search (2026-10-27). Four Agama/Tantra sources tested (Mrigendra Agama, Satvata Tantra, Vaikhanasa Mantra Prashna, Devi Kalottara Agama) - no deity-specific worship procedures found. The GRETIL Agama/Tantra corpus is philosophical, not procedural.
- Revised strategy: Track 1 = S2 deity-mapping (Brihat Samhita Adhidevata). Track 2 = S6 deity-practice (stotras, temple manuals). Track 3 = S5 print-edition (only if specifically needed).
- devata x S5 remains 0. devata x S2 is the highest-value next step (0 -> 1 cell, 25 -> 26 filled).
- No code changes required.



## Research task: Fill devata x S6 (deity practice)

See RESEARCH_TASK_DEVATA_S6.md for the full specification.

- Goal: Register verified S6 claims for deity-specific practice material (mantra, dhyana, stotra, puja, upacara) for the nine Adhidevatas from Matsya Purana 93.
- Target deities: Shiva, Uma, Skanda, Vishnu, Brahma, Indra, Yama, Kala, Citragupta.
- Sources: deity stotras, dhyana shlokas, puja paddhati, temple ritual manuals, regional practice texts.
- Rules: graha = null for all S6 claims. No general worship-devas verses. No inference of graha links. Temple manuals labelled S6, never S5.
- Estimated impact: devata x S6 cell: 0 -> 1 if at least one valid claim is registered. Total filled cells: 26 -> 27.
- No code changes required.

