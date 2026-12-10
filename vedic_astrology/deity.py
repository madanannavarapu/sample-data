"""Four deity roles, kept apart.

Why this module exists: the app used to carry a single ``deity`` string per
planet, so "the deity of Śani" and "the deity prescribed for a Śani problem"
were the same field. They are not the same claim — and in the repo they are
already different values (BPHS gives Saturn *Brahmā*, the remedy table gives
*Yama / Hanuman*).

Roles
    graha     deity OF the planet            (descriptive: authorises no practice)
    ishta     deity indicated FOR the native (prescriptive: practice follows)
    mantra    deity a mantra text addresses  (descriptive)
    remedial  deity prescribed for a condition (prescriptive)

Every reference carries its own authority: ``source_class`` (which stratum could
authorise it) and ``source_claim_id`` (which claim actually does — ``None`` where
nothing is registered yet). Identity and authority are never the same field.

``adhikara``: ``None`` means "authorises no practice" (descriptive roles);
``UNKNOWN`` means "a practice follows but eligibility is not yet assessed".
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Mapping, Optional, Tuple

from .constants import PLANET_DEITIES, Planet
from .graha_reference import _BPHS_DEITY
from .remedies import RemediesDatabase
from .scripture_grounding import AdhikaraStatus, PRIORITY, Stratum


class DeityRole(str, Enum):
    GRAHA = "graha"
    ISHTA = "ishta"
    MANTRA = "mantra"
    REMEDIAL = "remedial"


@dataclass(frozen=True)
class DeityRef:
    role: DeityRole
    deity: str
    planet: Optional[Planet] = None
    source_class: Optional[Stratum] = None
    source_claim_id: Optional[str] = None
    adhikara: Optional[AdhikaraStatus] = None   # None = authorises no practice
    note: Optional[str] = None


# Deities named by the anchored mantra claims. Kept beside the claim ids so a
# ref can never be anchored to a claim that does not exist (asserted in tests).
MANTRA_CLAIM_DEITIES: Tuple[Tuple[str, Tuple[str, ...]], ...] = (
    ("RV_7_59_12", ("Tryambaka / Rudra",)),
    ("MBH_13_135", ("Viṣṇu (Keśava)",)),
    ("RAM_6_105", ("Sūrya (Vivasvān)",)),
    ("NAVAGRAHA_STOTRA", ("nine grahas",)),
    ("NAVAGRAHA_BIJA", ("nine grahas",)),
)

# BPHS 3.18 as transmitted in the sanskritdocuments transcription lists SIX
# deity names for SEVEN grahas (audit item #17). Only the first five are
# unambiguous; the sixth token is obscure and the seventh name is absent, so
# Jupiter and Saturn cannot be assigned from that witness. Nothing here is a
# registered claim — these notes say why.
_BPHS_318_STATUS: Dict[Planet, str] = {
    Planet.SUN: "name corroborated in BPHS 3.18 (vahni/Agni), single transcription",
    Planet.MOON: "name corroborated in BPHS 3.18 (ambu), single transcription",
    Planet.MARS: "name corroborated in BPHS 3.18 (śikhijā), single transcription",
    Planet.MERCURY: "name corroborated in BPHS 3.18 (viṣṇu), single transcription",
    Planet.VENUS: "name corroborated in BPHS 3.18 (śacī), single transcription",
    Planet.JUPITER: "BPHS 3.18 as transmitted lists six deities for seven grahas; assignment unresolved (textual defect)",
    Planet.SATURN: "BPHS 3.18 as transmitted lists six deities for seven grahas; assignment unresolved (textual defect)",
    Planet.RAHU: "absent from BPHS 3.18 (seven visible grahas) — modern convention",
    Planet.KETU: "absent from BPHS 3.18 (seven visible grahas) — modern convention",
}


def graha_devata_refs() -> Tuple[DeityRef, ...]:
    """Descriptive: which deity the jyotiṣa corpus assigns to each graha.

    No claim is registered for this verse yet (audit item #17): the trade
    transcription lists six names for seven grahas, so the assignment is
    corroborated for five and unresolved for Jupiter/Saturn.
    """
    return tuple(
        DeityRef(
            role=DeityRole.GRAHA,
            deity=_BPHS_DEITY[planet],
            planet=planet,
            source_class=Stratum.VEDANGA,   # would be authorised by BPHS 3.16-18
            adhikara=None,
            note=_BPHS_318_STATUS[planet],
        )
        for planet in Planet
    )


def mantra_deity_refs() -> Tuple[DeityRef, ...]:
    """Descriptive: which deity each anchored mantra text addresses.

    The only role with registered evidence today.
    """
    return tuple(
        DeityRef(
            role=DeityRole.MANTRA,
            deity=deity,
            source_class=PRIORITY[claim_id][0],
            source_claim_id=claim_id,
            adhikara=None,
        )
        for claim_id, deities in MANTRA_CLAIM_DEITIES
        for deity in deities
    )


def remedial_devata_refs() -> Tuple[DeityRef, ...]:
    """Prescriptive: deities the app's own remedy table recommends.

    Each planet string can name several deities; each becomes its own ref so
    eligibility can differ per deity. These come from the app table, not from a
    registered claim — hence ``reception`` and ``claim_id=None``.
    """
    db = RemediesDatabase()
    refs: List[DeityRef] = []
    for planet in Planet:
        remedy = db.get_remedy(planet)
        for raw in remedy.deity.split(","):
            name = raw.strip()
            if not name:
                continue
            refs.append(
                DeityRef(
                    role=DeityRole.REMEDIAL,
                    deity=name,
                    planet=planet,
                    source_class=Stratum.RECEPTION,
                    adhikara=AdhikaraStatus.UNKNOWN,
                    note="app remedy table; the source text it names is not a registered claim",
                )
            )
    return tuple(refs)


def ishta_devata_refs(longitudes: Mapping[Planet, float]) -> Tuple[DeityRef, ...]:
    """Prescriptive: candidates for this native (computed, not yet anchored)."""
    from .karakas import ishta_devata_candidates

    out = ishta_devata_candidates(longitudes)
    return tuple(
        DeityRef(
            role=DeityRole.ISHTA,
            deity=candidate["deity"],
            planet=Planet[candidate["planet"]],
            # paddhati, not vedāṅga: BPHS has no iṣṭa-devatā derivation (item #19)
            source_class=Stratum.RECEPTION,
            adhikara=AdhikaraStatus.UNKNOWN,
            note="scheme: {} — derivation {} (claim_id=None)".format(
                candidate["scheme"], out["derivation_status"]
            ),
        )
        for candidate in out["candidates"]
    )


def refs_for_planet(planet: Planet, longitudes: Optional[Mapping[Planet, float]] = None) -> Dict[str, List[DeityRef]]:
    """All roles side by side for one planet — the view that shows they differ."""
    grouped: Dict[str, List[DeityRef]] = {role.value: [] for role in DeityRole}
    for ref in graha_devata_refs() + mantra_deity_refs() + remedial_devata_refs():
        if ref.planet is planet:
            grouped[ref.role.value].append(ref)
    if longitudes is not None:
        for ref in ishta_devata_refs(longitudes):
            if ref.planet is planet:
                grouped[DeityRole.ISHTA.value].append(ref)
    return grouped
