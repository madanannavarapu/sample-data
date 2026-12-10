"""Jaimini chara-kārakas, kārakāṃśa, and iṣṭa-devatā candidates.

Computation only. Nothing here asserts a scriptural claim: every candidate
carries ``status="modern-compilation"`` and an empty ``citations`` list until an
audit registers the derivation as a claim. That keeps an unanchored technique
from looking like grounded evidence — the same rule item #13 applied to the
navagraha bījas.

Input is a mapping ``Planet -> sidereal longitude`` (the form
``chart.planet_positions[p].longitude`` already has). Sign, degree-in-sign and
navāṃśa are all derived from that, so no ephemeris is needed to test this.

Scheme notes (stated, not silently chosen):
- 8-karaka scheme: Sun..Saturn + Rāhu, Ketu excluded (no head); Rāhu's degree
  is counted in reverse (30 - degree) per the standard convention.
- Ties are broken by natural planetary order — deterministic, and the only
  option that does not pretend to a precision the degrees lack.
- Iṣṭa-devatā: two variants are returned side by side, never averaged.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Mapping, Optional, Tuple

from .constants import PLANET_DEITIES, RASHI_NAMES, Rashi, Planet, SIGN_LORDS
from .divisional_charts import DivisionalChartCalculator

# Natural order, also the deterministic tie-break.
_NATURAL_ORDER: Tuple[Planet, ...] = (
    Planet.SUN, Planet.MOON, Planet.MARS, Planet.MERCURY,
    Planet.JUPITER, Planet.VENUS, Planet.SATURN, Planet.RAHU,
)

# (abbreviation, full name) in descending-degree order.
KARAKA_NAMES: Tuple[Tuple[str, str], ...] = (
    ("AK", "ātmakāraka"),
    ("AmK", "amātyakāraka"),
    ("BK", "bhrātṛkāraka"),
    ("MK", "mātṛkāraka"),
    ("PiK", "pitṛkāraka"),
    ("PK", "putrakāraka"),
    ("GK", "jñātikāraka"),
    ("DK", "dārakāraka"),
)

# The 12th-from-kārakāṃśa rule is NOT in BPHS (audit item #19): BPHS ch. 32
# gives the chara-kāraka arithmetic only, and mentions "one's own iṣṭa-devatā"
# in a daśā remedy without ever deriving it. So this is a later paddhati
# convention and must never be presented as a vedāṅga claim.
DERIVATION_STATUS = "modern-compilation"
DERIVATION_SOURCE = (
    "paddhati convention — the 12th-from-kārakāṃśa rule is not located in BPHS "
    "(audit item #19); BPHS ch. 32 supplies only the chara-kāraka scheme"
)

# BPHS 33 vv.2-8, the text's own words, keyed by kārakāṃśa sign. Anchored as
# claim BPHS_33_KARAKAMSA_PHALA (`sanskrit-single`).
# shortcut: the first half of v.7 ("gain from shell, pearl and coral") names no
# sign in the transcription, so it is deliberately unassigned — upgrade when a
# second edition supplies the sign name.
KARAKAMSA_PHALA_CLAIM_ID = "BPHS_33_KARAKAMSA_PHALA"

KARAKAMSA_PHALA: Dict[Rashi, Tuple[int, str]] = {
    Rashi.ARIES: (2, "mice and cats in the house, always causing fear, especially when the ātmakāraka is afflicted"),
    Rashi.TAURUS: (3, "happy, with quadrupeds"),
    Rashi.GEMINI: (3, "diseases such as itching (kaṇḍu) arise"),
    Rashi.CANCER: (4, "fear from water"),
    Rashi.LEO: (4, "fear from beasts"),
    Rashi.VIRGO: (4, "itching and stoutness"),
    Rashi.LIBRA: (5, "born a vaiśya, skilled in cloth-making"),
    Rashi.SCORPIO: (5, "fear from snakes; affliction of the mother's breast"),
    Rashi.SAGITTARIUS: (6, "a fall from a height or from a vehicle"),
    Rashi.CAPRICORN: (6, "creatures born of water, and birds"),
    Rashi.AQUARIUS: (7, "one who becomes a maker of tanks and ponds"),
    Rashi.PISCES: (8, "the kārakāṃśa-born shares in liberation (mukti-bhāk)"),
}

KARAKAMSA_PHALA_GENERAL_RULE = (
    "not inauspicious when well-aspected by benefics; not auspicious when "
    "viewed by malefics (v.8c-d)"
)


def karakamsa_phala(sign: Rashi) -> Dict[str, object]:
    """What BPHS 33 says the kārakāṃśa sign produces, with its citation.

    The result is the text's statement, not a prediction: any rendering must
    show `citation` beside it (audit item #20).
    """
    if sign not in KARAKAMSA_PHALA:
        raise ValueError("no kārakāṃśa-phala entry for sign: {}".format(sign))
    verse, result = KARAKAMSA_PHALA[sign]
    return {
        "sign": sign.name,
        "sign_sanskrit": RASHI_NAMES[sign][0],
        "result": result,
        "verse": "33.{}".format(verse),
        "citation": "BPHS {}.{}".format(33, verse),
        "claim_id": KARAKAMSA_PHALA_CLAIM_ID,
        "confidence": "sanskrit-single",
        "general_rule": KARAKAMSA_PHALA_GENERAL_RULE,
    }


@dataclass(frozen=True)
class CharaKaraka:
    abbreviation: str
    name: str
    planet: Planet
    degrees_in_sign: float   # as used for the ranking (Rāhu already reversed)
    reverse_counted: bool = False


@dataclass(frozen=True)
class IshtaDevataCandidate:
    scheme: str
    deity: str
    planet: Planet
    sign: Rashi
    note: str
    status: str = DERIVATION_STATUS
    citations: Tuple[str, ...] = ()


class _NoEphemeris:
    """Stand-in for the calculator argument: navāṃśa arithmetic is pure math."""


_NAVAMSA = DivisionalChartCalculator(calculator=_NoEphemeris())


def _degrees_in_sign(longitude: float) -> float:
    return float(longitude) % 30.0


def chara_karakas(longitudes: Mapping[Planet, float]) -> Tuple[CharaKaraka, ...]:
    """Rank the 8 chara-kārakas by degree within sign (descending)."""
    rows: List[Tuple[float, int, Planet, bool]] = []
    for idx, planet in enumerate(_NATURAL_ORDER):
        if planet not in longitudes:
            continue
        raw = _degrees_in_sign(longitudes[planet])
        reverse = planet is Planet.RAHU
        effective = (30.0 - raw) if reverse else raw
        rows.append((effective, idx, planet, reverse))

    rows.sort(key=lambda row: (-row[0], row[1]))
    return tuple(
        CharaKaraka(
            abbreviation=KARAKA_NAMES[i][0],
            name=KARAKA_NAMES[i][1],
            planet=planet,
            degrees_in_sign=round(effective, 6),
            reverse_counted=reverse,
        )
        for i, (effective, _idx, planet, reverse) in enumerate(rows)
    )


def atmakaraka(longitudes: Mapping[Planet, float]) -> CharaKaraka:
    return chara_karakas(longitudes)[0]


def karakamsa(longitudes: Mapping[Planet, float]) -> Tuple[CharaKaraka, Rashi]:
    """The navāṃśa sign occupied by the ātmakāraka."""
    ak = atmakaraka(longitudes)
    navamsa = _NAVAMSA.calculate_navamsha(longitudes[ak.planet])
    return ak, navamsa


def _twelfth_from(sign: Rashi) -> Rashi:
    return Rashi((sign.value + 11) % 12)


def ishta_devata_candidates(longitudes: Mapping[Planet, float]) -> Dict[str, object]:
    """Candidate iṣṭa-devatās, each labelled with its scheme.

    Two variants are surfaced rather than one: the 12th-from-kārakāṃśa rule
    (Jaimini/paddhati) and the simpler ātmakāraka-planet rule. They answer the
    same question differently; the engine must not merge them.
    """
    ak, navamsa = karakamsa(longitudes)
    twelfth = _twelfth_from(navamsa)
    twelfth_lord = SIGN_LORDS[twelfth]

    candidates: Tuple[IshtaDevataCandidate, ...] = (
        IshtaDevataCandidate(
            scheme="12th from kārakāṃśa",
            deity=PLANET_DEITIES[twelfth_lord],
            planet=twelfth_lord,
            sign=twelfth,
            note="deity of the 12th sign from the ātmakāraka's navāṃśa; " + DERIVATION_SOURCE,
        ),
        IshtaDevataCandidate(
            scheme="ātmakāraka planet",
            deity=PLANET_DEITIES[ak.planet],
            planet=ak.planet,
            sign=navamsa,
            note="deity of the ātmakāraka planet itself; " + DERIVATION_SOURCE,
        ),
    )
    return {
        "atmakaraka": {"planet": ak.planet.name, "degrees_in_sign": ak.degrees_in_sign},
        "karakamsa": {
            "sign": navamsa.name,
            "sign_sanskrit": RASHI_NAMES[navamsa][0],
        },
        "candidates": [
            {
                "scheme": c.scheme,
                "deity": c.deity,
                "planet": c.planet.name,
                "sign": c.sign.name,
                "note": c.note,
                "status": c.status,
                "citations": list(c.citations),
            }
            for c in candidates
        ],
        "derivation_status": DERIVATION_STATUS,
        "claim_id": None,  # no claim registered for this derivation yet
    }


def from_chart(chart) -> Mapping[Planet, float]:
    """Adapter: sidereal longitudes from a BirthChartData-like object."""
    return {planet: pos.longitude for planet, pos in chart.planet_positions.items()}
