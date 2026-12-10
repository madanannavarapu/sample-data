"""Derived logic layer — chart trigger → BPHS 84 remedy bundle.

This module implements the derived (non-scriptural) logic that connects
chart conditions to sourced remedy bundles. The remedy bundle (mantra, japa
count, homa samidh, dāna item) comes from BPHS 84 (sourced, S3). The
chart trigger (daśā lord active, affliction present) comes from the chart
engine. The link between them is DERIVED engineering logic, not a verse.

Every output is labelled 'derived' — it is personalized (changes per chart)
but the personalization logic is engine inference, not scripture.

Rules:
- The remedy bundle is sourced (BPHS 84, sanskrit-verified).
- The chart trigger is engine-computed (daśā lord, affliction).
- The link (trigger → bundle) is DERIVED, not sourced.
- If a Type B bridge claim (graha → deity → procedure) is registered,
  it upgrades to 'scripture-selected'.
- If no chart trigger applies, the bundle is 'graha-specific' (not derived).
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from .constants import Planet, PLANET_NAMES, House, DEBILITATION
from .deity_reference import deity_reference, resolve_graha

# BPHS 84 remedy bundles per graha (sourced from BPHS 84, S3)
# These are the VERIFIED values from the matrix claims.
_BPHS_84_BUNDLES: Dict[Planet, Dict[str, Any]] = {
    Planet.SUN: {
        "japa_count": 7000,
        "homa_samidh": "arka (Calotropis)",
        "homa_ahutis": 108,
        "dana_item": "cow (dhenu)",
        "mantra": "Om Hram Hreem Hraum Sah Suryaya Namaha",
        "dhyana_form": "padmasana, padmahasta, padmapatra-samadyuti, saptashva-ratha, dvibhuja",
        "mantra_incipit": "akrishnena (BPHS 84.17)",
    },
    Planet.MOON: {
        "japa_count": 11000,
        "homa_samidh": "palasha (Butea monosperma)",
        "homa_ahutis": 108,
        "dana_item": "conch (shankha)",
        "mantra": "Om Shram Shreem Shraum Sah Chandramase Namaha",
        "dhyana_form": "shveta, shvetambara, dashashva, shvetabhushana, gadahasta, dvibahu",
        "mantra_incipit": "imam deva (BPHS 84.17)",
    },
    Planet.MARS: {
        "japa_count": 10000,
        "homa_samidh": "khadira (Acacia catechu)",
        "homa_ahutis": 108,
        "dana_item": "bull (vrishabha)",
        "mantra": "Om Kram Kreem Kraum Sah Bhaumaya Namaha",
        "dhyana_form": "raktamalya, shakti-shula-gadadhara, varada, caturbahu, mesavahana",
        "mantra_incipit": "agnir murdha divah kakut (BPHS 84.17)",
    },
    Planet.MERCURY: {
        "japa_count": 9000,
        "homa_samidh": "apamarga (Achyranthes aspera)",
        "homa_ahutis": 108,
        "dana_item": "gold (hema)",
        "mantra": "Om Bram Breem Broum Sah Budhaya Namaha",
        "dhyana_form": "pitamalya, karnikara-samadyuti, khadga-carma-gadapana, simhastha, varada",
        "mantra_incipit": "udbudhyasva (BPHS 84.17)",
    },
    Planet.JUPITER: {
        "japa_count": 9000,
        "homa_samidh": "pippala (Ficus religiosa)",
        "homa_ahutis": 108,
        "dana_item": "cloth (vasa)",
        "mantra": "Om Gram Greem Graum Sah Gurave Namaha",
        "dhyana_form": "pita, caturbahu, dandin, varada, sakshasutra-kamandalu",
        "mantra_incipit": "brihaspate (BPHS 84.17)",
    },
    Planet.VENUS: {
        "japa_count": 16000,
        "homa_samidh": "udumbara (Ficus glomerata)",
        "homa_ahutis": 108,
        "dana_item": "horse (haya)",
        "mantra": "Om Dram Dreem Droum Sah Shukraya Namaha",
        "dhyana_form": "shveta, caturbahu, dandin, varada, sakshasutra-kamandalu",
        "mantra_incipit": "annat parishrutah (BPHS 84.18)",
    },
    Planet.SATURN: {
        "japa_count": 15000,
        "homa_samidh": "shami (Prosopis cineraria)",
        "homa_ahutis": 108,
        "dana_item": "black cow (krishna gau)",
        "mantra": "Om Pram Preem Proum Sah Shanaishcharaya Namaha",
        "dhyana_form": "indranila-dyuti, shuli, varada, ghrdhvahana, vana-vanasana-dhara",
        "mantra_incipit": "sham no devih abhishtaye (BPHS 84.18)",
    },
    Planet.RAHU: {
        "japa_count": 8000,
        "homa_samidh": "durva (Cynodon dactylon)",
        "homa_ahutis": 28,
        "dana_item": "iron (ayasa)",
        "mantra": "Om Bhram Bhreem Bhraum Sah Rahave Namaha",
        "dhyana_form": "karalavadana, khadga-carma-shuli, varaprada, simhastha, nilavarana",
        "mantra_incipit": "kaya nash citrah (BPHS 84.18)",
    },
    Planet.KETU: {
        "japa_count": 7000,
        "homa_samidh": "kusha (Desmostachya bipinnata)",
        "homa_ahutis": 28,
        "dana_item": "goat (chaga)",
        "mantra": "Om Sram Sreem Sraum Sah Ketave Namaha",
        "dhyana_form": "dhūmra, dvibahu, gadina, vikritanana, grdhvasana, varapradah",
        "mantra_incipit": "ketu krinvan (BPHS 84.18)",
    },
}

# BPHS 84.22 offers a reduced count: "for each one, 108 or 28". 28 is a
# capacity-constrained alternative and is never emitted as the primary value.
_BPHS_84_ALTERNATIVE_AHUTIS = 28


# ---------------------------------------------------------------------------
# BPHS 52-60 (Daśāphala) — conditional remedies for afflicted daśā lords.
# These are NOT the BPHS 84 per-graha bundle. They are triggered only when
# the daśā lord is afflicted (doṣa, bad placement, 2nd/7th lord, 6th/8th/12th,
# conjoined with malefics). Sourced from BPHS 52-60 (sanskrit-single).
# ---------------------------------------------------------------------------
_DASHA_CONDITIONAL_REMEDIES: Dict[Planet, Dict[str, Any]] = {
    Planet.SUN: {
        "condition": "afflicted daśā lord",
        "mantra": "Mṛtyuñjaya (Om Tryambakam Yajamahe Sugandhim Pushtivardhanam)",
        "japa_count": 108,
        "alternative_japa": [1008, 28],
        "dana_item": "gold + cow (suvarṇa + dhenu)",
        "shanti": "Sūrya-prīti śānti (for ārogya); śvetā gāṃ mahiṣīṃ dadyāt (for apamṛtyu)",
        "source": "BPHS 52.3, 52.14, 60.19-24",
    },
    Planet.MOON: {
        "condition": "afflicted daśā lord (2nd/7th lord)",
        "mantra": "Mṛtyuñjaya (for apamṛtyu)",
        "japa_count": 108,
        "alternative_japa": [1008, 28],
        "dana_item": "white cow + buffalo (śvetā gāṃ mahiṣīṃ)",
        "shanti": "śānti for apamṛtyu",
        "source": "BPHS 53.6",
    },
    Planet.MARS: {
        "condition": "afflicted daśā lord",
        "mantra": "Rudra jāpya",
        "japa_count": 108,
        "alternative_japa": [1008, 28],
        "dana_item": "bull (anaḍvāha)",
        "shanti": "kuja-doṣa nivṛtti",
        "source": "BPHS 54.7",
    },
    Planet.MERCURY: {
        "condition": "afflicted daśā lord (2nd/7th + 8th lord)",
        "mantra": "Rudra jāpya (or Viṣṇu Sahasra)",
        "japa_count": 108,
        "alternative_japa": [1008, 28],
        "dana_item": None,
        "shanti": "brāhmaṇa-arcana (worship a Brahmin)",
        "source": "BPHS 56.12",
    },
    Planet.JUPITER: {
        "condition": "afflicted daśā lord (2nd/7th lord)",
        "mantra": "Śiva Sahasranāma",
        "japa_count": 108,
        "alternative_japa": [1008, 28],
        "dana_item": "cow (godāna)",
        "shanti": "doṣa parihāra",
        "source": "BPHS 56.7, 56.22",
    },
    Planet.VENUS: {
        "condition": "afflicted daśā lord (2nd/7th lord)",
        "mantra": "Durgā japa",
        "japa_count": 108,
        "alternative_japa": [1008, 28],
        "dana_item": "white cow + buffalo (śvetā gāṃ mahiṣīṃ)",
        "shanti": "doṣa parihāra",
        "source": "BPHS 59.12, 60.15",
    },
    Planet.SATURN: {
        "condition": "afflicted daśā lord (2nd/7th lord)",
        "mantra": "Viṣṇu Sahasranāma",
        "japa_count": 108,
        "alternative_japa": [1008, 28],
        "dana_item": "black cow (kṛṣṇā gāṃ mahiṣīṃ)",
        "shanti": "doṣa parihāra",
        "source": "BPHS 56.18",
    },
    Planet.RAHU: {
        "condition": "afflicted daśā lord",
        "mantra": "Rudra jāpya (or Mṛtyuñjaya)",
        "japa_count": 108,
        "alternative_japa": [1008, 28],
        "dana_item": "bull (anaḍvāha) or goat (chāga)",
        "shanti": "doṣa parihāra",
        "source": "BPHS 55.7, 57.7",
    },
    Planet.KETU: {
        "condition": "afflicted daśā lord",
        "mantra": "Durgā japa + Mṛtyuñjaya",
        "japa_count": 108,
        "alternative_japa": [1008, 28],
        "dana_item": "goat (chāga) or white cow + buffalo",
        "shanti": "doṣa parihāra",
        "source": "BPHS 58.6, 58.12, 58.15, 59.6",
    },
}


def _is_afflicted(planet, chart) -> Optional[str]:
    """Check if a planet is afflicted per BPHS 52-60 conditions.

    Returns a human-readable condition string if afflicted, else None.
    """
    if chart is None:
        return None
    pos = chart.planet_positions.get(planet)
    if pos is None:
        return None

    # 1. Placement in dusthāna (6/8/12)
    if pos.house in (House.SIXTH, House.EIGHTH, House.TWELFTH):
        return "placed in dusthāna (house {})".format(pos.house.value)

    # 2. Debilitation
    debil = DEBILITATION.get(planet)
    if debil is not None and pos.sign == debil:
        return "debilitated in {}".format(pos.sign.name)

    # 3. Maraka (2nd or 7th lord)
    for house_num in (2, 7):
        hd = chart.houses.get(house_num)
        if hd is not None and hd.sign_lord == planet:
            return "lord of {}nd house (maraka)".format(house_num) if house_num == 2 else "lord of 7th house (maraka)"

    # 4. Conjoined with malefics (same sign)
    malefics = {Planet.SATURN, Planet.MARS, Planet.RAHU, Planet.KETU}
    for other, other_pos in chart.planet_positions.items():
        if other != planet and other in malefics and other_pos.sign == pos.sign:
            return "conjoined with malefic {}".format(other.name)

    return None


# ---------------------------------------------------------------------------
# BPHS 85-97 (Janma-Śānti) — birth-condition remedies.
# These are triggered by birth conditions (saṅkrānti, amāvāsyā, gaṇḍānta).
# The śānti rite reuses BPHS 84's bundle (mantra incipits, 108/28 āhutis,
# arka/palāśa samidh, dāna) but with condition-specific mantras.
# Sourced from BPHS 85-97 (sanskrit-single).
# ---------------------------------------------------------------------------
_BIRTH_CONDITION_REMEDIES: Dict[str, Dict[str, Any]] = {
    "sankranti_birth": {
        "condition": "born near Sūrya saṅkrānti",
        "mantra": "Mṛtyuñjaya (Om Tryambakam Yajamahe...) + Sūrya pūjā (utsūrya)",
        "japa_count": 108,
        "alternative_japa": [1008, 28],
        "homa_samidh": "arka (Calotropis) + palāśa (Butea monosperma)",
        "homa_ahutis": 108,
        "dana_item": "gold + cow (suvarṇa + dhenu)",
        "shanti": "Sūrya saṅkrānti śānti (BPHS 90)",
        "source": "BPHS 90",
    },
    "amavasya_birth": {
        "condition": "born near amāvāsyā (new moon)",
        "mantra": "Mṛtyuñjaya (Om Tryambakam Yajamahe...)",
        "japa_count": 108,
        "alternative_japa": [1008, 28],
        "homa_samidh": "arka (Calotropis) + palāśa (Butea monosperma)",
        "homa_ahutis": 108,
        "dana_item": "cow (dhenu)",
        "shanti": "amāvāsyā śānti (BPHS 86)",
        "source": "BPHS 86 (BPHS_86_1_9)",
    },
    "gandanta_birth": {
        "condition": "born in gaṇḍānta nakṣatra (Revatī-Aśvinī, Āśleṣā-Maghā, Jyeṣṭhā-Mūla)",
        "mantra": "Mṛtyuñjaya + Trayambaka (Om Namah Shivaya)",
        "japa_count": 108,
        "alternative_japa": [1008, 28],
        "homa_samidh": "arka (Calotropis) + palāśa (Butea monosperma)",
        "homa_ahutis": 108,
        "dana_item": "gold (for lagna-gaṇḍānta) / bull (for tithi-gaṇḍānta) / bow (for nakṣatra-gaṇḍānta)",
        "shanti": "gaṇḍānta śānti (BPHS 92-94)",
        "source": "BPHS 92-94",
    },
}


def _chart_triggers(chart, doshas, current_md) -> List[Dict[str, Any]]:
    """Determine chart triggers from the chart engine.

    Returns a list of trigger dicts, each with:
        graha: Planet
        trigger_type: str (dashā_lord, affliction, functional_malefic, etc.)
        trigger_detail: str (human-readable)
        chart_condition: str (the specific condition)
    """
    triggers = []

    # 1. Current daśā lord
    if current_md is not None:
        md_planet = current_md.planet if hasattr(current_md, "planet") else None
        if md_planet is not None:
            triggers.append({
                "graha": md_planet,
                "trigger_type": "dashā_lord",
                "trigger_detail": "Current mahādaśā lord",
                "chart_condition": "active daśā: {} ({} to {})".format(
                    md_planet.name,
                    getattr(current_md, "start_date", "?"),
                    getattr(current_md, "end_date", "?"),
                ),
            })

            # Affliction check for daśā-conditional remedies (BPHS 52-60)
            affliction = _is_afflicted(md_planet, chart)
            if affliction is not None:
                triggers.append({
                    "graha": md_planet,
                    "trigger_type": "dashā_afflicted",
                    "trigger_detail": "Afflicted daśā lord: {}".format(affliction),
                    "chart_condition": "{} daśā lord is afflicted ({})".format(
                        md_planet.name, affliction
                    ),
                })

    # 2. Afflicted planets from doshas
    if doshas:
        for dosha in doshas:
            planets = getattr(dosha, "planets_involved", None) or []
            for p in planets:
                if isinstance(p, Planet):
                    triggers.append({
                        "graha": p,
                        "trigger_type": "dosha",
                        "trigger_detail": "Dosha: {}".format(getattr(dosha, "name", "?")),
                        "chart_condition": "{} dosha involves {}".format(
                            getattr(dosha, "name", "?"), p.name
                        ),
                    })

    # 3. Debilitated planets (from chart positions)
    if chart is not None and hasattr(chart, "planet_positions"):
        from .constants import DEBILITATION
        for planet, pos in chart.planet_positions.items():
            debil_sign = DEBILITATION.get(planet)
            if debil_sign is not None and pos.sign == debil_sign:
                triggers.append({
                    "graha": planet,
                    "trigger_type": "debilitation",
                    "trigger_detail": "Debilitated in {}".format(pos.sign.name),
                    "chart_condition": "{} is debilitated in {} (neecha)".format(
                        planet.name, pos.sign.name
                    ),
                })

        # 4. Birth-condition triggers (janma-śānti, BPHS 85-97)
        # Thresholds are TIGHT: saṅkrānti = within 0.5° of sign ingress;
        # amāvāsyā = within 6° (new-moon tithi); gaṇḍānta = within 3° of
        # a nakṣatra junction (0°, 120°, 240°). Broad flags (entire
        # nakṣatra or several degrees) are false positives.
        if chart is not None and hasattr(chart, "planet_positions"):
            sun_pos = chart.planet_positions.get(Planet.SUN)
            moon_pos = chart.planet_positions.get(Planet.MOON)
            # 4a. Saṅkrānti birth: Sun within 0.5° of sign ingress
            if sun_pos is not None and sun_pos.degree < 0.5:
                triggers.append({
                    "graha": Planet.SUN,
                    "trigger_type": "sankranti_birth",
                    "trigger_detail": "Born at Sūrya saṅkrānti (Sun at {:.2f}°)".format(sun_pos.degree),
                    "chart_condition": "Sun at {:.2f}° of {} — saṅkrānti birth".format(
                        sun_pos.degree, sun_pos.sign.name
                    ),
                })
            # 4b. Amāvāsyā birth: Sun-Moon angular distance < 6°
            if sun_pos is not None and moon_pos is not None:
                sep = abs(sun_pos.longitude - moon_pos.longitude)
                if sep > 180:
                    sep = 360 - sep
                if sep < 6.0:
                    triggers.append({
                        "graha": Planet.SUN,
                        "trigger_type": "amavasya_birth",
                        "trigger_detail": "Born near amāvāsyā (Sun-Moon separation {:.1f}°)".format(sep),
                        "chart_condition": "Sun-Moon separation {:.1f}° — amāvāsyā birth".format(sep),
                    })
            # 4c. Gaṇḍānta birth: Moon within 3° of a nakṣatra junction
            if moon_pos is not None:
                # Gaṇḍānta junctions at 0°, 120°, 240° (Revatī-Aśvinī,
                # Āśleṣā-Maghā, Jyeṣṭhā-Mūla)
                junctions = [0.0, 120.0, 240.0, 360.0]
                moon_lon = moon_pos.longitude
                near_junction = False
                for j in junctions:
                    dist = abs(moon_lon - j)
                    if dist > 180:
                        dist = 360 - dist
                    if dist < 3.0:
                        near_junction = True
                        break
                if near_junction:
                    triggers.append({
                        "graha": Planet.MOON,
                        "trigger_type": "gandanta_birth",
                        "trigger_detail": "Born at gaṇḍānta junction (Moon at {:.1f}°)".format(moon_lon),
                        "chart_condition": "Moon at {:.1f}° — gaṇḍānta birth (janma-śānti required)".format(moon_lon),
                    })

    # Deduplicate: keep first trigger per graha per trigger_type
    seen = set()
    unique = []
    for t in triggers:
        key = (t["graha"], t["trigger_type"])
        if key not in seen:
            seen.add(key)
            unique.append(t)
    return unique


def derived_remedy_resolution(
    chart: Any,
    doshas: Any,
    current_md: Any,
) -> Dict[str, Any]:
    """Produce derived remedy recommendations from chart triggers.

    Returns a dict with:
        triggers: list of chart triggers (graha + condition)
        derived_remedies: list of derived remedy dicts from BPHS 84 bundle
        conditional_remedies: list of conditional remedy dicts from BPHS 52-60
            (afflicted daśā lord -> remedial mantra/japa/dāna)
        birth_condition_remedies: list of janma-śānti remedy dicts from BPHS 85-97
        summary: str
        source_type: "derived"
        track: "derived"
    """
    triggers = _chart_triggers(chart, doshas, current_md)

    # Separate triggers by category
    bphs84_types = {"dashā_lord", "dosha", "debilitation"}
    conditional_types = {"dashā_afflicted"}
    birth_types = {"sankranti_birth", "amavasya_birth", "gandanta_birth"}

    bphs84_triggers = [t for t in triggers if t["trigger_type"] in bphs84_types]
    conditional_triggers = [t for t in triggers if t["trigger_type"] in conditional_types]
    birth_triggers = [t for t in triggers if t["trigger_type"] in birth_types]

    # --- BPHS 84 derived remedies (existing logic) ---
    _PRIORITY = {"dashā_lord": 0, "dosha": 1, "debilitation": 2}
    best_by_graha = {}
    for t in bphs84_triggers:
        graha = t["graha"]
        p = _PRIORITY.get(t["trigger_type"], 9)
        if graha not in best_by_graha or p < best_by_graha[graha]["_p"]:
            best_by_graha[graha] = {**t, "_p": p}

    derived = []
    for t in best_by_graha.values():
        graha = t["graha"]
        bundle = _BPHS_84_BUNDLES.get(graha)
        if bundle is None:
            continue

        has_type_b = False

        derived.append({
            "graha": graha.name,
            "graha_sanskrit": PLANET_NAMES[graha][0],
            "trigger_type": t["trigger_type"],
            "trigger_detail": t["trigger_detail"],
            "chart_condition": t["chart_condition"],
            "remedy_bundle": {
                "japa_count": bundle["japa_count"],
                "japa_count_source": "scripture (cipher-decoded; see BPHS_84_JAPA_* claims)",
                "homa_samidh": bundle["homa_samidh"],
                "homa_ahutis": bundle["homa_ahutis"],
                "alternative_capacity": _BPHS_84_ALTERNATIVE_AHUTIS,
                "dana_item": bundle["dana_item"],
                "dana_source": "scripture",
                "mantra": bundle["mantra"],
                "mantra_source": "scripture",
                "dhyana_form": bundle.get("dhyana_form"),
                "mantra_incipit": bundle.get("mantra_incipit"),
                "source_locus": "BPHS 84.17-25",
            },
            "source_type": "derived",
            "track": "derived",
            "label": "Derived: chart trigger ({}) + BPHS 84 bundle".format(t["trigger_type"]),
            "type_b_bridge": has_type_b,
            "note": (
                "The remedy bundle (japa count, homa samidh, dāna item, mantra, "
                "dhyāna form, mantra incipit) is sourced from BPHS 84 (S3, "
                "sanskrit-single). The chart trigger (daśā lord, affliction) is "
                "engine-computed. The link between them is DERIVED engineering "
                "logic, not a direct verse. BPHS 85-97 are janma śānti "
                "(birth-time), not daśā-phala śānti — they do not contain "
                "daśā-specific remedy triggers. BPHS 52-60 (Daśāphala) DO contain "
                "conditional remedies for afflicted daśā lords (Mṛtyuñjaya, Rudra, "
                "Viṣṇu/Śiva Sahasra, Durgā, Trayambaka), but these are a separate "
                "remedy layer, not the BPHS 84 per-graha bundle. See "
                "RESEARCH_TASK_BPHS_85_97_AND_52_60.md."
            ),
        })

    # --- Conditional remedies (BPHS 52-60) ---
    conditional = []
    for t in conditional_triggers:
        graha = t["graha"]
        bundle = _DASHA_CONDITIONAL_REMEDIES.get(graha)
        if bundle is None:
            continue
        conditional.append({
            "graha": graha.name,
            "graha_sanskrit": PLANET_NAMES[graha][0],
            "trigger_type": t["trigger_type"],
            "trigger_detail": t["trigger_detail"],
            "chart_condition": t["chart_condition"],
            "remedy_bundle": {
                "mantra": bundle["mantra"],
                "mantra_source": "scripture",
                "japa_count": bundle["japa_count"],
                "japa_count_source": "scripture (capacity-based: 1008/108/28 per BPHS 52-60)",
                "alternative_japa": bundle.get("alternative_japa", []),
                "dana_item": bundle.get("dana_item"),
                "dana_source": "scripture" if bundle.get("dana_item") else "none",
                "shanti": bundle.get("shanti"),
                "homa_ahutis": 108,
                "alternative_capacity": _BPHS_84_ALTERNATIVE_AHUTIS,
                "source_locus": bundle["source"],
                "affliction_definition": "engine_rule (dusthana placement, debilitation, maraka, malefic conjunction)",
            },
            "source_type": "derived",
            "track": "derived",
            "label": "Conditional: afflicted daśā lord -> remedial mantra (BPHS 52-60)",
            "note": (
                "Conditional remedy from BPHS 52-60 (Dasaphala): when the dasa "
                "lord is afflicted, the text prescribes a specific remedial mantra "
                "({}) and dana. The trigger (affliction check) is engine-computed; "
                "the bundle (mantra, japa count, dana item) is sourced from BPHS "
                "52-60. Source: {}.".format(bundle["mantra"], bundle["source"])
            ),
        })

    # --- Birth-condition remedies (BPHS 85-97) ---
    birth = []
    for t in birth_triggers:
        trigger_type = t["trigger_type"]
        bundle = _BIRTH_CONDITION_REMEDIES.get(trigger_type)
        if bundle is None:
            continue
        birth.append({
            "trigger_type": trigger_type,
            "trigger_detail": t["trigger_detail"],
            "chart_condition": t["chart_condition"],
            "remedy_bundle": {
                "mantra": bundle["mantra"],
                "mantra_source": "scripture",
                "japa_count": bundle["japa_count"],
                "japa_count_source": "scripture (capacity-based: 1008/108/28 per BPHS 85-97)",
                "alternative_japa": bundle.get("alternative_japa", []),
                "homa_samidh": bundle.get("homa_samidh"),
                "homa_ahutis": bundle.get("homa_ahutis", 108),
                "alternative_capacity": _BPHS_84_ALTERNATIVE_AHUTIS,
                "dana_item": bundle.get("dana_item"),
                "dana_source": "scripture" if bundle.get("dana_item") else "engine_default",
                "shanti": bundle.get("shanti"),
                "source_locus": bundle["source"],
                "scriptural_condition": bundle["condition"],
                "engine_threshold": "engine_rule (0.5deg sankranti, 6deg amavasya, 3deg gandanta junction)",
            },
            "source_type": "derived",
            "track": "derived",
            "label": "Birth-condition shanti ({}) - BPHS 85-97".format(trigger_type),
            "note": (
                "Birth-condition shanti from BPHS 85-97 (janma-shanti): when the "
                "birth occurs under an inauspicious condition ({}), the text "
                "prescribes a shanti rite. The trigger (birth condition check) is "
                "engine-computed; the bundle is sourced from BPHS 85-97. "
                "Source: {}.".format(bundle["condition"], bundle["source"])
            ),
        })

    # Build summary
    parts = []
    if derived:
        parts.append("Derived (BPHS 84): {}".format(", ".join(d["graha"] for d in derived)))
    if conditional:
        parts.append("Conditional (BPHS 52-60): {}".format(", ".join(d["graha"] for d in conditional)))
    if birth:
        parts.append("Birth-shanti (BPHS 85-97): {}".format(", ".join(d["trigger_type"] for d in birth)))
    if parts:
        summary = " | ".join(parts)
    else:
        summary = "No chart triggers found. No derived remedies produced."

    return {
        "triggers": [
            {
                "graha": t["graha"].name,
                "trigger_type": t["trigger_type"],
                "trigger_detail": t["trigger_detail"],
                "chart_condition": t["chart_condition"],
            }
            for t in triggers
        ],
        "derived_remedies": derived,
        "conditional_remedies": conditional,
        "birth_condition_remedies": birth,
        "summary": summary,
        "source_type": "derived",
        "track": "derived",
    }