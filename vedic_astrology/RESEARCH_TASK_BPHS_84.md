# Research Task: BPHS Chapter 84 (Grahaśānti) — Full Extraction

**Status:** Pass 1 complete (2026-10-29). **No code changes. No claim registration. No matrix modification.**

**Scope:** Read BPHS 84 end to end from the enjoylearningsanskrit.com transcription, compare
verse by verse against the five claims already registered in this repo, and record every
agreement, divergence and defect found. Nothing here is registered until reviewed.

---

## 0. Method and witness status

**How it was read.** The chapter page serves, per verse: Devanagari, IAST, separated-sandhi
(padaccheda), anvayakrama, and a translation in four languages. All 27 verses were extracted
and read as mūla. No OCR, no transliteration pipeline, no morphological analyser was used —
the page already provides separated sandhi, which is the only preprocessing that would
otherwise be needed.

**Correction to the earlier framing.** I previously described this site as a possible *second*
witness. That was wrong for two of the five claims:

| Claim | Witness already on record | Is this site new evidence? |
|---|---|---|
| `BPHS_84_DHYANA` | `enjoylearningsanskrit.com` (sole) | **No** — re-reading the same witness |
| `BPHS_84_MANTRA_INCIPITS` | `enjoylearningsanskrit.com` (sole) | **No** — re-reading the same witness |
| `BPHS_84_JAPA` | sanskritdocuments par8190 + Chaukhamba/Miśra OCR | **Yes** — independent transcription of the same verse |
| `BPHS_84_DANA` | sanskritdocuments par8190 + Chaukhamba/Miśra OCR | **Yes** — same |
| `BPHS_84_HOMA` | sanskritdocuments par8190 + Chaukhamba/Miśra OCR | **Yes** — same |
| `BPHS_84_26_27` | Santhanam translation + cross-reference | **Yes** — first Sanskrit mūla sighting in this repo |

So the real gap is the reverse of what I said: `BPHS_84_DHYANA` and `BPHS_84_MANTRA_INCIPITS`
are still **`sanskrit-single`**, and this pass does not upgrade them. What *would* upgrade them
is a witness other than this site — the Miśra OCR lacks vv. 6–14 entirely, so that is a genuine
hole, not a formality.

**What this site is, evidentially.** A secondary digital transcription with no edition statement,
no transcriber credit, and no page/line reference to a printed edition. It is S6-grade
corroboration. Two websites agreeing is weaker than one printed critical edition, because they
may share an ancestor. Its **English translations are machine-generated** and must never be
used — see §5.

**Verse numbering.** This site's chapter 84 uses the same numbering the repo calls the
"transcription" numbering (84.17–18 mantra, 84.19–20 japa, 84.21–22 homa, 84.25 dāna,
84.26–27 selection). It is *not* the Miśra numbering (87 / 17–18 / 19–20 / 22).

---

## 1. What matched exactly

Compared against `_BPHS_84_BUNDLES` in `derived_logic.py`:

| Field | Verses | Result |
|---|---|---|
| `dhyana_form` (9 grahas) | 84.6–13 | **9/9 exact**, including the shared Jupiter/Venus verse 84.10 |
| `mantra_incipit` (9 grahas) | 84.17–18 | **9/9 exact**, including which verse each falls in |
| `dana_item` (9 grahas) | 84.25 | **9/9**, see §3 for the one lexical note |
| `homa_samidh` (9 grahas) | 84.21 | **9/9 exact**, same order |
| `homa_ahutis` | 84.22 | 108 present; the verse's alternative 28 is dropped, see §4 |

Mūla for the shared Jupiter/Venus verse, since it is the one place two grahas share a line:

```
गुरुशुक्रौ क्रमात् पीतश्वेतवर्णौ चतुर्भुजौ ।
दण्डिनौ वरदौ कार्यौ साक्षसूत्रकमण्डलू ॥१०॥
guruśukrau kramāt pītaśvetavarṇau caturbhujau |
daṇḍinau varadau kāryau sākṣasūtrakamaṇḍalū ||10||
```

"respectively" (`kramāt`) is what licenses splitting this into two entries — the repo's split is
correct and is the only reading the verse supports.

---

## 2. FINDING 1 — `BPHS_84_JAPA`: three counts are probably wrong

This is the one substantive defect found. **Not fixed, not registered.**

### The mūla (84.19–20)

```
सप्त रुद्रा दिशो नन्दा नवचन्द्रा नृपास्तथा ।
त्रिपक्षा अष्टचन्द्राश्च सप्तचन्द्रास्तथैव च ॥१९॥
इमाः संख्याः सहस्रघ्ना जपसंख्याः प्रकीर्तिताः ।
क्रमादर्कादिखेटानां प्रीत्यर्थं द्विजपुङ्गव ॥२०॥

sapta rudrā diśo nandā navacandrā nṛpās tathā |
tripakṣā aṣṭacandrāś ca saptacandrās tathaiva ca ||19||
imāḥ saṃkhyāḥ sahasraghnā japasaṃkhyāḥ prakīrtitāḥ |
kramād arkādikheṭānāṃ prītyarthaṃ dvijapuṅgava ||20||
```

The text is **not in dispute** — this transcription and the repo's quoted transcription are
character-for-character the same. The disagreement is purely the **decode** of three compounds.

### Two decodes

| Graha | Cipher word | Repo decode (in `BPHS_84_JAPA` notes) | Alternative decode |
|---|---|---|---|
| Sun | `sapta` | 7 → 7,000 | 7 → 7,000 |
| Moon | `rudrā` | 11 → 11,000 | 11 → 11,000 |
| Mars | `diśo` | 10 → 10,000 | 10 → 10,000 |
| Mercury | `nandā` | 9 → 9,000 | 9 → 9,000 |
| **Jupiter** | `navacandrā` | **9 → 9,000** | **19 → 19,000** |
| Venus | `nṛpā` | 16 → 16,000 | 16 → 16,000 |
| Saturn | `tripakṣā` | 15 → 15,000 | 15 → 15,000 |
| **Rāhu** | `aṣṭacandrā` | **8 → 8,000** | **18 → 18,000** |
| **Ketu** | `saptacandrā` | **7 → 7,000** | **17 → 17,000** |

Both readings yield exactly nine numbers, so the "eight numbers for nine grahas" problem the
repo already corrected does not decide it.

### Why the alternative is probably right

**The verse itself distinguishes bare `sapta` from `sapta-candra`.** Sun is `sapta` (7). Ketu is
`sapta-candra`. If `candra` contributed nothing, the author would have written `sapta` twice and
given the Sun and Ketu the same count. Writing a longer compound for the same value, in the same
line, in a list explicitly ordered `kramāt` (84.20), serves no purpose.

**The repo's decode produces two collisions.** Under it, Sun = Ketu = 7,000 and Mercury =
Jupiter = 9,000. A nine-item ordered prescription in which two pairs of planets share a count,
and in which three suffixes are inert, is implausible. The alternative gives nine distinct values.

**`candra` = 1 is standard code-word usage**, which is what makes 19/18/17 parse. The repo's own
note uses this convention for the first four (`rudrā` 11, `diśo` 10, `nandā` 9, `nṛpa` 16) and
then abandons it for the last three.

**Independent decode agrees.** The site's English rendering reads `nava-candra` as "nineteen",
`aṣṭa-candra` as "eighteen", `sapta-candra` as "seventeen". Its overall list is internally
inconsistent (§5) and cannot be relied on, but on these three compounds it decoded the same way.

### What is *not* claimed here

I am not asserting the repo is wrong. I am asserting it is **unresolved**, because:

- the Miśra Hindi gloss, which is the stronger witness, states only the **first four** counts
  (Sun 7,000; Moon 11,000; Mars 10,000; Mercury 9,000). The repo's own note admits Jupiter→Ketu
  "follow the standard cipher-word values" — i.e. they were **inferred, not witnessed**.
- resolving it needs either the Miśra gloss for Jupiter–Ketu, or a printed edition with a
  Sanskrit commentary that unpacks the cipher, or a published translation that states all nine.

### Blast radius if it is confirmed

`derived_logic._BPHS_84_BUNDLES` Jupiter/Rāhu/Ketu `japa_count`, surfaced through
`/api/report` → `sections.derived`, and through the `BPHS_84_JAPA` claim, which was labelled
**`sanskrit-verified`** in `PRIORITY`. A `sanskrit-verified` claim carrying an unwitnessed
inference is the exact failure mode the confidence ladder exists to prevent.

**Resolved 2026-10-29:** the claim is now split three ways and the decoded counts carry
`sanskrit-single` / `locator_verified`. Engine values are unchanged. See §8.

---

## 3. Checked and NOT a defect — `anaḍvān` vs `vṛṣabha`

I flagged this in the previous message as a possible variant. It is not.

Mūla 84.25: `dhenuḥ śaṅkhas tathānaḍvān hema vāso hayaḥ kramāt` — third item `anaḍvān` (ox).
Bundle: Mars → `bull (vrishabha)`.

`BPHS_84_DANA` already quotes the mūla with `anaḍvān` **and** records the Miśra Hindi gloss as
`मंगल के लिए वृषभदान`. So the mūla/gloss divergence is already documented in the claim. `anaḍvān`
and `vṛṣabha` both denote a bull/ox; the bundle follows the gloss. No action.

Recording it here only so the next reader does not re-open it.

---

## 4. Minor completeness note — the 28-āhuti alternative

84.22: `ekaikasya tvaṣṭā śatam aṣṭāviṃśatir eva vā` — "for each one, 108 **or** 28".

`BPHS_84_HOMA` records both correctly. `_BPHS_84_BUNDLES` carries only `homa_ahutis: 108`, so the
lower-effort alternative never reaches a user. Not an error, but the verse explicitly offers a
reduced count for someone of limited capacity, which is exactly the kind of option
`financial_capacity` / `time_availability` filtering exists to surface. Low priority.

**Applied 2026-10-29:** the derived bundle now carries `alternative_capacity: 28` alongside
`homa_ahutis`, so 28 is offered and never the primary.

**Open question — Rāhu/Ketu already carry `homa_ahutis: 28`.** 84.22 gives "108 **or** 28" for
every graha; it does not differentiate by graha. Two nodes sit at 28 and the other seven at 108
with no textual basis recorded anywhere. This predates the `alternative_capacity` change and was
**not** altered — changing a remedy number needs a source, not an inference. Flagged for a
decision.

---

## 5. The site's English translation is machine-generated — do not use it

Demonstrated by 84.19, where the rendering is self-contradictory:

> "The specified numbers are seven (from Rudras), ten (from directions), nine (from Nandas),
> nineteen (from nava-candra), sixteen (from kings); and similarly, three (from fortnights),
> eighteen (from aṣṭa-candra), and seventeen (from sapta-candra)."

It offers **eight** numbers for **nine** grahas, silently collapses `sapta rudrā` and `diśo nandā`
into one value each, and reads `tripakṣā` as 3 where the count requires 15. It also glosses
`nṛpā` as "sixteen" without stating where 16 comes from. A human translator with a commentary
would not produce this.

**Rule confirmed:** Devanagari/IAST mūla only, from any source. Never the English.

This matters beyond this chapter: `BPHS_84_DHYANA` and `BPHS_84_MANTRA_INCIPITS` both carry
`translation="enjoylearningsanskrit.com English translation"` in their `SourceClaim`. Their
`claim_text_or_summary` is built from the mūla and is correct, but the stored `translation` field
holds machine output. Those two fields should be replaced with a human translation or set to
`None` — the same discipline `BPHS_84_HOMA` already applies (`translation="none consulted —
read directly from the Sanskrit"`).

---

## 6. Confirmatory — 84.26 IS the selection rule, and the repo already knows

```
यस्य यश्च यदा दुःस्थः स तं यत्नेन पूजयेत् ।
एषां धात्रा वरो दत्तः पूजिताः पूजयिष्यथ ॥२६॥

yasya yaś ca yadā duḥsthaḥ sa taṃ yatnena pūjayet |
eṣāṃ dhātrā varo dattaḥ pūjitāḥ pūjayiṣyatha ||26||
```

"Whichever [planet] is ill-situated for a person at any time — that one he should worship with
effort."

This is the chart-condition → planet → worship rule that the whole derived pipeline rests on,
and it **is already registered** as `BPHS_84_26_27` with the correct caveat in its notes: *"The
source does NOT itself define 'adverse effects' as debilitation; equating them is an application
decision, not a textual claim."*

So the repo's position is sound, and this pass confirms it against the mūla for the first time.
Two points worth keeping straight:

- `duḥstha` = "ill-placed". It authorises **affliction** triggers (debilitation, dusthāna
  placement, dosha). It does **not** say "daśā". The `dashā_lord` trigger in `derived_logic.py`
  remains **derived, not sourced** — the existing note in that module is correct and should stay.
- The verse is a general principle, not a per-parameter rule. It does not select a *practice*
  (mantra vs dāna vs snāna); it selects a *planet*, and BPHS 84 then gives that planet's bundle.
  That is why `mantra` and `dhyana` reach Level 3–4 while `pranayama`, `tirtha`, `vrata`,
  `upavasa` and `svadhyaya` stay at Level 1: BPHS 84 has nothing to say about them.

---

## 7. What this pass did NOT close

| Still open | Why |
|---|---|
| `BPHS_84_DHYANA` → `sanskrit-verified` | Site is already the sole witness; Miśra OCR lacks vv. 6–14. Needs a different witness. |
| `BPHS_84_MANTRA_INCIPITS` → `sanskrit-verified` | Same. |
| `BPHS_84_JAPA` Jupiter/Rāhu/Ketu | Needs a witness that states all nine counts, or a commentary unpacking the cipher. |
| daśā → remedy | Not in BPHS 84, and 84.26 does not supply it. Unchanged. |
| `pranayama`, `vrata`, `upavasa`, `tirtha`, `svadhyaya` | BPHS 84 contains nothing relevant. Different texts required. |
| `cakra`, `music` | Zero cells; nothing here. |

Pass 2 (BPHS 85–97 sweep for daśā-śānti) is unaffected by this and still worth running — but note
that `derived_logic.py` already asserts none exists, so the value is in either confirming it with
a locator or overturning it, not in new output.

---

## 8. Actions — decisions and status

| # | Action | Decision | Status |
|---|---|---|---|
| 1 | Split/relabel `BPHS_84_JAPA` | **approved** | **applied** |
| 2 | Replace machine `translation` fields | **approved** | **applied** |
| 3 | Adopt 19,000 / 18,000 / 17,000 | **deferred** | recorded only, engine values untouched |
| 4 | Surface the 28-āhuti alternative | **approved as non-default** | **applied** (`alternative_capacity`) |

### What was applied

**Claim split.** `BPHS_84_JAPA` is gone, replaced by three non-overlapping claims:

| Claim | Grahas | `verification_status` | `PRIORITY` confidence |
|---|---|---|---|
| `BPHS_84_JAPA_WITNESSED` | Sun, Moon, Mars, Mercury | `claim_verified` | `sanskrit-verified` |
| `BPHS_84_JAPA_CIPHER_DECODED` | Venus, Saturn | `locator_verified` | `sanskrit-single` |
| `BPHS_84_JAPA_UNRESOLVED_DECODE` | Jupiter, Rāhu, Ketu | `locator_verified` | `sanskrit-single` |

The `japa × S3 Vedāṅga` cell therefore now reports `locator_verified` instead of
`claim_verified`, because `_cell_status` takes the weakest claim. That is the intended effect:
the cell no longer claims more than the evidence supports.

`deity_reference._per_graha_claims()` surfaces all three, so a caller reading
`/api/deity-resolution` sees the split with per-claim confidence rather than one authoritative
japa number.

**Translations.** `BPHS_84_DHYANA` and `BPHS_84_MANTRA_INCIPITS` now carry
`translation=None`, and their `locator.translation` is `None` with the edition string reduced to
"Devanagari + transliteration + anvaya". Their `claim_text_or_summary` is unchanged — it was
always read from the mūla.

**Homa alternative.** `_BPHS_84_ALTERNATIVE_AHUTIS = 28`; every derived `remedy_bundle` now
carries `alternative_capacity: 28` next to `homa_ahutis`. 108 remains primary.

### What was not applied

Engine japa values are unchanged: Jupiter 9,000 / Rāhu 8,000 / Ketu 7,000 stay in
`_BPHS_84_BUNDLES`. They are now labelled as an unresolved decode rather than a verified reading.
Adopting 19/18/17 needs a printed critical edition or an independent witness — internal
consistency cannot settle it, because both readings yield nine values.

---

*Source: `https://enjoylearningsanskrit.com/scriptures/parashara/chapter-84`, read 2026-10-29.
27 verses, complete chapter. Devanagari + IAST mūla only; English disregarded per §5.*
