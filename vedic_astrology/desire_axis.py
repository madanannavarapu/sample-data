"""Desire axis — user-facing desire tags over the anchored ŚB 2.3.2–9 catalog.

Evidence: claim ``SBH_2_3_2_9`` (Śrīmad-Bhāgavatam 2.3.2–9, S3 itihāsa-purāṇa,
sanskrit-verified, dual Devanagari witness — audit item #9). The catalogue runs
desire → deity; it says nothing about which desire a chart produces. So the
desire here is DECLARED by the person, never inferred from the chart (audit
item #1 is a lost spec — see theorem in scripture_audit.md).

Vocabulary discipline:
- every entry cites one verse of that claim;
- entries with no planetary practice row in this app are kept as text-only, not
  stretched onto a nearby graha (``planetary_routes`` returns [] for them);
- desires the catalogue carries but this app has no route for are listed in
  ``UNMAPPED_DESIRES`` instead of being dropped silently.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from .constants import Planet

CLAIM_ID = "SBH_2_3_2_9"
SOURCE_SHORTCODE = "ŚB"  # Śrīmad-Bhāgavatam

# Order is the display order; keep the product list small and literal.
DESIRE_TAGS: Tuple[str, ...] = (
    "progeny",
    "wealth",
    "protection",
    "learning",
    "relationship",
    "health_longevity",
    "victory",
    "status_renown",
    "enjoyment",
    "dharma",
    "moksha",
)


@dataclass(frozen=True)
class DesireDeity:
    """One desire→deity pair exactly as the anchored catalogue gives it."""

    term: str      # the catalogue's own word for the desire (IAST)
    deity: str
    verse: str     # verse within SBH 2.3
    note: Optional[str] = None


DESIRE_TO_DEITY: Dict[str, Tuple[DesireDeity, ...]] = {
    "progeny": (
        DesireDeity("prajā-kāma", "Prajāpatis", "2.3.2"),
        DesireDeity(
            "tantuḥ tanvan (race continuity)", "Pitṛs", "2.3.8",
            note="pitṛ-tarpaṇa class — not a graha practice",
        ),
    ),
    "wealth": (
        DesireDeity("śrī-kāma", "Māyā (Durgā)", "2.3.3"),
        DesireDeity("vasu-kāma", "Vasus", "2.3.3"),
        DesireDeity(
            "kośa-kāma", "Pracetas (Varuṇa)", "2.3.7",
            note="text reads pracetas; 'Varuṇa' is a translation-level identification",
        ),
    ),
    "protection": (
        DesireDeity("rakṣā-kāma", "Punyajana (Yakṣas)", "2.3.8"),
    ),
    "learning": (
        DesireDeity("brahma-varcasa", "Brahmā", "2.3.2"),
        DesireDeity("vidyā-kāma", "Giriśa (Śiva)", "2.3.7"),
    ),
    "relationship": (
        DesireDeity("strī-kāma", "Urvaśī", "2.3.6"),
        DesireDeity("dāmpatya-artha", "Umā (Satī/Parvati)", "2.3.7"),
        DesireDeity("rūpābhi-kāma (form)", "Gandharvas", "2.3.6"),
    ),
    "health_longevity": (
        DesireDeity("āyuṣ-kāma", "Aśvins", "2.3.5"),
        DesireDeity("puṣṭi-kāma", "Ilā (Earth)", "2.3.5"),
        DesireDeity("ojas-kāma", "Maruts", "2.3.8"),
        DesireDeity("vīrya-kāma", "Rudras", "2.3.3"),
        DesireDeity("annādya-kāma (food)", "Aditi", "2.3.4"),
    ),
    "victory": (
        DesireDeity("abhi-caraṇa / vijaya-kāma", "Nirṛti", "2.3.9"),
        DesireDeity(
            "indriya-kāma", "Indra", "2.3.2",
            note="Tagare: 'power/skill of sense-organs'; BBT: 'powerful sex' — translation-class split, not a conflict",
        ),
    ),
    "status_renown": (
        DesireDeity("yaśas-kāma", "Yajña (Viṣṇu)", "2.3.7"),
        DesireDeity("pratiṣṭhā-kāma", "Rodasī (Sky & Earth)", "2.3.5"),
        DesireDeity("ādhipatya-kāma", "Parameṣṭhin (Brahmā)", "2.3.6"),
        DesireDeity("rājya-kāma", "Viśvedevas", "2.3.4"),
        DesireDeity("viśāṃ saṃsādhaka (popularity)", "Sādhyas", "2.3.4"),
        DesireDeity("(manu-)rājya-kāma", "Manus", "2.3.9"),
        DesireDeity("tejas-kāma", "Agni (vibhāvasu)", "2.3.3"),
    ),
    "enjoyment": (
        DesireDeity("kāma-kāma", "Soma", "2.3.9"),
    ),
    "dharma": (
        DesireDeity("dharma-artha (the fourth object)", "Uttamaśloka (Viṣṇu)", "2.3.8"),
    ),
    "moksha": (
        DesireDeity(
            "akāmaḥ (no desire)", "Puruṣaṃ Param", "2.3.9",
            note="the catalogue's own close; granted-attainment governed by SBH_2_3_10 / SBH_2_3_11",
        ),
    ),
}

# In the catalogue, but with no user-facing route in this app — listed, not lost.
UNMAPPED_DESIRES: Tuple[DesireDeity, ...] = (
    DesireDeity(
        "svarga-kāma", "Ādityas (12)", "2.3.4",
        note="classical higher-world aim; no practice route surfaced here",
    ),
)

# Deity -> planets that this app actually carries a remedy row for. A deity
# absent from this map has a textual route but no planetary one; do not invent
# one (e.g. Aditi, Viśvedevas, Sādhyas, Aśvins, Urvaśī, Maruts, Manus, Nirṛti).
DEITY_TO_PLANETS: Dict[str, Tuple[Planet, ...]] = {
    "Brahmā": (Planet.SUN,),                    # PLANET_DEITIES: Surya (Lord Brahma)
    "Parameṣṭhin (Brahmā)": (Planet.SUN,),
    "Agni (vibhāvasu)": (Planet.SUN,),          # Sūrya's adhi-devata
    "Māyā (Durgā)": (Planet.RAHU,),             # remedies.py: Rahu deity = Goddess Durga
    "Yajña (Viṣṇu)": (Planet.MERCURY, Planet.JUPITER),
    "Uttamaśloka (Viṣṇu)": (Planet.MERCURY, Planet.JUPITER),
    "Giriśa (Śiva)": (Planet.MOON,),
    "Umā (Satī/Parvati)": (Planet.MOON,),
    "Soma": (Planet.MOON,),
}


def deities_for(desire: str) -> Tuple[DesireDeity, ...]:
    """Catalogue pairs for one declared desire. Raises on an unknown tag."""
    if desire not in DESIRE_TO_DEITY:
        raise ValueError(
            "unknown desire tag: {} (tags: {})".format(desire, list(DESIRE_TAGS))
        )
    return DESIRE_TO_DEITY[desire]


def planetary_routes(desire: str) -> List[Dict[str, object]]:
    """Only the pairs this app can actually carry into a remedy row."""
    return [
        {
            "deity": pair.deity,
            "verse": pair.verse,
            "planets": [p.name for p in DEITY_TO_PLANETS[pair.deity]],
        }
        for pair in deities_for(desire)
        if pair.deity in DEITY_TO_PLANETS
    ]


def routes_for_desire(desire: str) -> Dict[str, object]:
    """Read-only route candidate set for one declared desire.

    status: 'grounded' (at least one planetary row) | 'text-only' (the
    catalogue gives a deity but this app has no practice row for it).
    """
    pairs = deities_for(desire)
    planetary = planetary_routes(desire)
    return {
        "desire": desire,
        "claim_id": CLAIM_ID,
        "source": SOURCE_SHORTCODE,
        "deities": [
            {"term": p.term, "deity": p.deity, "verse": p.verse, "note": p.note}
            for p in pairs
        ],
        "planetary": planetary,
        "text_only": [
            {"deity": p.deity, "verse": p.verse}
            for p in pairs
            if p.deity not in DEITY_TO_PLANETS
        ],
        "status": "grounded" if planetary else "text-only",
    }
