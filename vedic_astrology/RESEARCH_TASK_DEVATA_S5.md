# Research Task: Fill devata (Three Tracks)

**Status:** Revised strategy (2026-10-27). No code changes. No matrix modifications. No route changes.

**Finding:** Four GRETIL Agama/Tantra sources tested (Mrigendra Agama, Satvata Tantra, Vaikhanasa Mantra Prashna, Devi Kalottara Agama) — all negative for deity-specific worship procedures. The GRETIL Agama/Tantra corpus is philosophical and general-liturgical, not procedural. Broad GRETIL searches are discontinued.

**Goal:** Register verified claims for graha → deity mapping (S2), deity-specific practice (S6), and procedural Agama (S5, optional).

**Constraint:** The scripture matrix and `deity_reference` route must NOT be modified. New claims are added only through the standard registration pipeline. Engine data is never written into S5.

---

## TRACK 1 — S2 deity mapping (highest priority)

**Source:** Brihat Samhita (Varahamihira) — graha-devata / Adhidevata-Pratyadhidevata section.
**Goal:** Register graha → deity claims for all nine grahas.
**Output:** `devata × S2` cell (currently 0).
**Layer:** S2 (Smriti-Sastra).

### Rules
1. Register only verses that explicitly name the graha and deity.
2. Record Adhidevata and Pratyadhidevata separately.
3. Do not infer a deity from an app mapping (deity.py, graha_reference.py).
4. Each graha-deity pair is a separate claim with full locus, Sanskrit text, translation status, witness count, confidence, adhikara.

### What it would produce
- `devata × S2` moves from 0 → 1 cell
- Total filled cells: 25 → 26
- Deity names would be `scripture_s2` instead of `engine` in deity_reference
- 9 claims (one per graha) if all Adhidevata/Pratyadhidevata pairs are registered

### Source details
- Brihat Samhita is on GRETIL (Varahamihira corpus)
- The Adhidevata/Pratyadhidevata section is typically in chapter 2 or the graha-devata section
- Need to verify against a second witness (Chaukhamba edition) for sanskrit-verified confidence

---

## TRACK 2 — S6 deity practice (user-facing value)

**Sources:** Deity stotras, pathavidhi, temple puja paddhati, regional practice manuals.
**Goal:** Register deity-specific mantra, dhyana, puja, or temple-practice claims.
**Output:** `devata × S6` or a separate deity-practice reference.
**Layer:** S6 (Reception).

### Rules
1. Label temple/manual material as S6 reception unless it is demonstrably Agama.
2. Do not label it S5.
3. Only register verses that explicitly prescribe a practice (mantra, dhyana, puja, temple visit).
4. Graha link only if the verse explicitly names the graha.

### What it would produce
- `devata × S6` moves from 0 → 1 cell (if any S6 claim is registered)
- Additional deity-specific mantra/dhyana/puja claims
- Temple-practice claims (currently app_curated, could become S6 reception if sourced)

### Candidate sources
- Navagraha-stotra (already registered at S6 for mantra — per-graha mantras)
- Deity stotras (Yamuna-stotra, Abhinavagupta stotras, etc.)
- Temple manuals (printed pujavidhi texts)
- Regional practice texts (Sthala Purana, Ksetra Mahatmya)
- Hathayogapradipika, Gherandasamhita (already S6 — mudra, asana)

---

## TRACK 3 — S5 procedural Agama (optional, slower)

**Sources:** Printed Pancaratra, Vaikhansa, Saiva Agama, or temple-agama editions with extractable text.
**Goal:** Find deity-specific arcana/upacara/puja procedures.
**Output:** `devata × S5` only if the source is genuinely Agama/Tantra and the verse explicitly prescribes worship.
**Layer:** S5 (Agama-Tantra-Nigama).

### Rules
1. Do NOT use GRETIL negative results as S5 evidence.
2. Do NOT infer graha links.
3. Register graha only when the verse explicitly names it.
4. Only register verses that explicitly prescribe: deity worship procedure, upacaras, mantra/dhyana, arcana/puja sequence, or graha-to-deity remedy link.
5. Do not register a general "worship devas" verse as a devata x S5 claim.
6. Each verse is a separate claim with full locus, Sanskrit text, translation status, witness count, confidence, adhikara.

### What it would produce (if successful)
- `devata × S5` moves from 0 → 1 cell
- Total filled cells: 25 → 26
- S5 worship procedure displayed in deity_reference route automatically

### Candidate sources (NOT on GRETIL — printed editions)
- Chaukhamba Saivagama series (printed)
- IFP (Institut Français de Pondichéry) critical editions
- Temple-agama editions (printed pujavidhi texts)
- Pancaratra samhitas (printed)

---

## Tested sources (negative results)

| source | downloaded? | Subrahmanya/Karttikeya | upacara/puja/arcana | verdict |
|---|---|---|---|---|
| Mrigendra Agama (sa_mRgendrAgama.xml, 250 KB) | yes | 0 hits | 0 upacara, 0 puja, 2 arcana (general) | No usable S5 claim |
| Satvata Tantra (sa_sAtvatatantra.xml, 120 KB) | yes | 0 hits | 0 upacara, 0 puja, 0 arcana | No usable S5 claim |
| Vaikhanasa Mantra Prashna (sa_vaikhAnasamantraprazna5-8.xml, 403 KB) | yes | 0 hits | 0 upacara, 0 puja, 0 arcana, 0 devata | No usable S5 claim |
| Devi Kalottara Agama (sa_devIkAlottarAgama.xml, 32 KB) | yes | n/a (Devi text) | 0 upacara, 0 puja, 0 arcana, 0 dhyana | No usable S5 claim |

### Conclusion from testing

The GRETIL Agama/Tantra corpus is predominantly philosophical and general-liturgical, not procedural. No source tested contains deity-specific worship procedures with upacaras, puja sequences, or graha-to-deity remedy links. Broad GRETIL searches are discontinued.

---

## What NOT to do

1. Do NOT continue broad GRETIL Tantra searches for devata x S5.
2. Do NOT modify the deity_reference route or matrix logic.
3. Do NOT write engine data into S5.
4. Do NOT infer a graha link from the deity name.
5. Do NOT relabel general parameters as S5.
6. Do NOT increase devata x S5 coverage without a real S5 verse.

---

## Expected impact

| track | if successful | devata cells | filled cells | claims |
|---|---|---|---|---|
| Track 1 (S2) | Brihat Samhita verified | 0 -> 1 (S2) | 25 -> 26 | +9 (one per graha) |
| Track 2 (S6) | stotra/paddhati verified | 0 -> 1 (S6) | 25 -> 26 | +N |
| Track 3 (S5) | printed Agama verified | 0 -> 1 (S5) | 25 -> 26 | +N |

Note: devata moves from 0 to 1 cell per layer. Each layer is a separate cell. A graha with S2 + S6 claims would have 2 devata cells (S2 and S6), but the zero count for devata becomes 0 as soon as any layer has at least 1 cell.

---

## Current state (unchanged)

- Parameters: 23
- Cells: 138
- Filled cells: 25
- Empty cells: 113
- Zero parameters: 5 (devata, rudraksha, bhasma, cakra, music)
- Tests: 63 passed, self-check PASS

---

*This is a research task specification, not a code change. No files were modified except this document. The deity_reference route and scripture matrix logic remain untouched. The route will automatically display any claims registered through the standard pipeline.*
