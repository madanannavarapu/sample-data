# Architecture — current state (2026-10-24)

Two engines and one shared vocabulary:

- **Chart engine** — deterministic astronomy → facts → indications. Complete, unchanged.
- **Evidence engine** — `TEXT → RECENSION → ANCHOR → CLAIM → EVIDENCE → CONFLICT`, generated coverage matrix. Read-only, complete for its scope.
- **Shared vocabulary** — 23 practice parameters × 6 canonical layers = 138 cells. The only place the two engines meet.

Companion record: `scripture_audit.md` (items #1–#30) holds the evidence and the decisions. This file holds the shape.

## Pipeline

```
DOB ─► L0 astronomy ─► L1 engines ─► L2 judgment ─► chart facts        built
                                                        │
                     desire axis (USER-DECLARED)                        built
                                                        │
                     SBH_2_3_2_9  desire → deity         (S2)           anchored
                                                        │
                     deity → planet routes (9 pairs)                    partial: 5/11 desires
                                                        │
        iṣṭa-devatā derivation: AK → kārakāṃśa → 12th → lord           computed, unanchored
                                                        │
                     23 parameters × 6 layers = 138 cells               built, 32 filled
                                                        │
                     remedy_router / procedure_engine                   GATED
                                                        │
                     UI route cards + citations                         GATED
```

## Layer model — 7 internal strata, 6 canonical layers

| internal | rank | canonical | holds | claims |
|---|---|---|---|---|
| `sruti` | 1 | S1 Śruti | Veda, Brāhmaṇa, Āraṇyaka, Upaniṣad | 4 |
| `smrti_shastra` | 2 | S2 Smṛti-Śāstra | Dharmaśāstra, technical śāstra, Bhagavad Gītā | 2 |
| `itihasa_purana` | 3 | S2 Smṛti-Śāstra | Itihāsa + Purāṇa (deliberately merged) | 5 |
| `vedanga` | 4 | S3 Vedāṅga | jyotiṣa-śāstra class: BPHS, Jaimini, Saravali | 7 |
| `upaveda` | 5 | S4 Upaveda | Āyurveda, Dhanurveda, Gāndharva, Vāstu | 0 |
| `agama_tantra` | 6 | S5 Āgama-Tantra-Nigama | Śaiva / Vaiṣṇava / Śākta paddhati | 0 |
| `reception` | 7 | S6 Reception | stotra, commentary, paddhati, modern tables | 3 |

Rules:
- Ordinal is metadata, never part of the id (`sruti`, not `s1_sruti`) — two strata cannot share a number.
- `itihasa_purana` stays at rank 3 so `BG_7_22` (smṛti, rank 2) outranks `SBH_2_3_11` (purāṇa, rank 3); promoting it would flip an audited example.
- `vedanga` = rank 4. Jyotiṣa is a limb of the Veda historically; its authority for a claim is **instrumental, not revelatory**. Rejected: ranking Vedāṅga as Śruti (would put BPHS above the Gītā).
- No "six levels" ladder for deities. Classes are labels; ranking applies to claims only, and conflicts surface.

## Parameter axis — 23 rows

16 core: `devata mantra japa puja homa abhisheka dana seva vrata upavasa tirtha dhyana svadhyaya prayashchitta cakra music`

`muhurta` was removed 2026-10-25 (item #30): six predicted verdicts, no text ever read. The astronomical `muhurta_engine` (rahu-kāla, abhijit, brahma-muhūrta) is untouched — chart-engine output, not a scripture claim.

7 app-served (added when they were found to be invisible to the matrix): `ratna rudraksha bhasma snana pranayama asana mudra`

`yantra` and `ausadha` were removed 2026-10-26 (item #31): yantra's only source is image-only, and a herb row must never render as advice. Both still exist as **chart-engine correspondence data** in `graha_reference.py` — they are no longer audited claims, which is a different thing from being absent from the app.

Excluded: `saṅkalpa` (desire axis), `guru_sampradāya` and `deśa-kāla-pātra` (route context), `colors/numbers/days/plants/metals/foods` (correspondences), `naivedya` (inside pūjā), `dīkṣā` (governance).

## Desire axis — declared, not inferred

11 user-facing tags over 28 catalogue pairs from `SBH_2_3_2_9` (ŚB 2.3.2–9, S2, sanskrit-verified) + 1 declared-unmapped (`svarga`).

| grounded | text-only |
|---|---|
| wealth→RAHU, learning→SUN/MOON, relationship→MOON, status_renown→SUN/MERCURY/JUPITER, enjoyment→MOON, dharma→MERCURY/JUPITER | progeny, protection, health_longevity, victory, moksha |

`text-only` = deity named by the catalogue, no practice row in this app. Nothing is stretched to fit.

**R1–R5 (chart→desire) is not on the path.** Item #1 amended: design reference delivered, recoverable spec missing; not reconstructed.

## Four deity roles — fields, not rows

| role | speaks for | stratum | authority today |
|---|---|---|---|
| `graha_devatā` | deity of the planet | `vedanga` S3 (BPHS 3.16–18); Purāṇa S2; modern table S6 | 9 refs, all `claim_id=None` |
| `iṣṭa-devatā` | deity for this native | **paddhati → S6** (not BPHS — item #19); identity S2/S5 | computed, `claim_id=None` |
| `mantra-deity` | deity a mantra addresses | `sruti` S1, `itihasa_purana` S2, `agama_tantra` S5, `reception` S6 | **5 refs, 5 anchored claims** |
| `remedial_devatā` | deity prescribed for a condition | `vedanga` S3 (BPHS 85–98), S2, S5, S6 | 18 refs, `claim_id=None` |

Identity ≠ practice authorisation. A mantra claim never authorises a remedial role. `upaveda` carries no deity role. `adhikara=None` = descriptive (no practice); `UNKNOWN` = prescriptive, eligibility unassessed.

## Iṣṭa-devatā (computed, unanchored)

```
8 chara-kārakas (Rāhu reverse-counted, Ketu excluded, ties by natural order)
  → ātmakāraka → kārakāṃśa (navāṃśa of AK)
  → 12th sign → its lord → deity      [scheme 1]
  → deity of the AK planet            [scheme 2]
both returned and labelled; status = modern-compilation; claim_id = None
```
Not built: ārūḍha-lagna variant, strongest-graha variant (needs ṣaḍbala).

## Evidence rules

```
confidence  modern-compilation < commentary < translation-single
            < translation-independent < sanskrit-verified
dual-rank   hard stratum order first; confidence only within a stratum
adhikāra    OPEN < CONDITIONED < UNKNOWN < INITIATION < GURU < TEMPLE < NOT_SUPPORTED
            default UNKNOWN; display capped at CONDITIONED; explicit value per claim
conflict    surface side by side; only review-required accepts a human override
```

State: 14 claims · 12 verifications · 12 anchored cells · 3 conflicts.

## Coverage today

```
138 cells · 35 filled · 103 empty · 59 cell-claims (48 distinct) · 9 doctrine anchors
S1: mantra
S2: devata mantra japa puja homa dana seva vrata upavasa tirtha snana dhyana
    svadhyaya prayashchitta ratna rudraksha bhasma pranayama asana
S3: mantra japa puja homa abhisheka dana dhyana prayashchitta svadhyaya
S4: upavasa
S5: pranayama
S6: mantra japa asana mudra
doctrine: bau6.4.13-21 · sb14.9.1 · sb2.3.2-9 · sb2.3.10 · sb2.3.10-purport
          · sb2.3.11 · bg7.20/7.22 · jyotisha-chara-karakas · jyotisha-karakamsa-phala
adhikara: 2 claims guru_required (HYP/Gheranda mudra), all others unknown -> conditioned
classification: audited 35 · no-material 9 · blocked-witness 21 · backlog 73
japa (S3) is three claims: witnessed (4 grahas) · cipher-decoded (Venus, Saturn)
    · decode-unresolved (Jupiter, Rāhu, Ketu) — see RESEARCH_TASK_BPHS_84.md
S4, S5 entirely empty — missing evidence, not missing capability
```

## Modules

| file | responsibility |
|---|---|
| `scripture_grounding.py` | strata, claims, verifications, conflicts, `coverage_matrix()`, `query()`; adopts the SPEC-8 BPHS claims from `source_evidence.py` |
| `desire_axis.py` | 11 tags ↔ 28 ŚB pairs ↔ 9 planet routes |
| `karakas.py` | chara-kārakas, kārakāṃśa, iṣṭa-devatā candidates |
| `deity.py` | four deity roles as separate refs (`graha / ishta / mantra / remedial`) |
| `graha_reference.py` | 9 × 31 correspondence grid with per-cell provenance |
| `remedies.py` | candidate practice data — not scriptural assertions |
| `web/app.py` | `/scripture` + `/api/scripture` (read-only) |

## Checks

```
py -m vedic_astrology.scripture_grounding        # self-check (counts + rules)
py -m pytest test_scripture_grounding.py test_desire_axis.py test_karakas.py -q
```

## Next phases

```
0  integrity + naming                         DONE
1  deity roles (DeityRole + DeityRef)         DONE — deity.py
2  BPHS 3.16–18  → graha_devatā               AUDITED — verse defective in witness, NOT registered (item #17)
3  BPHS 85–98    → remedial_devatā            PARTIAL — 4 existing claims adopted + homa block added (item #18)
4  BPHS 34 / Jaimini → iṣṭa-devatā            AUDITED — not in BPHS (item #19); kāraka arithmetic anchored instead
5  breadth audits (Ekādaśī, BG, YS, Durgā, tīrtha, Caraka, Āgama)
6  classify the remainder (declared no-material + reason)
7  wire router (grounded/conditional only) then UI cards
```

Gates: after 1 (roles clean), 2 (first S3), 5 (breadth), 7 (user-facing). Nothing crosses early.
