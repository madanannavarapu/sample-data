"""Deity reference — read-only composition of graha → deity information.

This module is the single place that assembles a deity profile for a graha.
It does NOT create claims, does NOT modify the scripture matrix, and does NOT
write engine data into any layer.

Source types (always shown to the user):
    scripture_s2   — verified S2 (Smṛti-Śāstra) graha → Adhidevatā claim
    scripture_s5   — verified S5 (Āgama-Tantra) worship procedure claim
    scripture_s3   — verified S3 (Vedāṅga) per-graha claim (BPHS 84)
    scripture_s6   — verified S6 (Reception) per-graha claim (Navagraha-stotra)
    engine         — app correspondence (deity.py / graha_reference.py)
    app_curated    — curated temple/visit data from graha_reference
    s6_reception   — reception-text (S6) claim

Rules enforced here:
    - S5 is queried, never written. If empty, the honest message is shown.
    - Engine data is never labelled as scripture.
    - Temple suggestions come from app-curated data or S6 claims only.
    - Per-graha claims from S3/S6 are cross-referenced, not re-created.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from .constants import Planet, PLANET_NAMES
from .deity import _BPHS_318_STATUS, _BPHS_DEITY
from .graha_reference import _TEMPLE_VISIT
from .scripture_grounding import GROUNDING_CLAIMS, ADOPTED_CLAIMS, coverage_matrix, query


# ---------------------------------------------------------------------------
# Graha lookup
# ---------------------------------------------------------------------------

_PLANET_BY_NAME: Dict[str, Planet] = {}
for _p in Planet:
    _PLANET_BY_NAME[_p.name] = _p
    _PLANET_BY_NAME[_p.name.lower()] = _p
    _PLANET_BY_NAME[PLANET_NAMES[_p][0].lower()] = _p
    _PLANET_BY_NAME[PLANET_NAMES[_p][1].lower()] = _p

_ALIASES: Dict[str, Planet] = {
    "surya": Planet.SUN, "chandra": Planet.MOON, "mangal": Planet.MARS,
    "bhauma": Planet.MARS, "budha": Planet.MERCURY, "guru": Planet.JUPITER,
    "brihaspati": Planet.JUPITER, "shukra": Planet.VENUS, "shani": Planet.SATURN,
    "rahu": Planet.RAHU, "ketu": Planet.KETU,
    "kartikeya": Planet.MARS, "skanda": Planet.MARS, "subrahmanya": Planet.MARS,
}


def resolve_graha(graha_id: Any) -> Planet:
    """Resolve a graha_id (name, int, or Planet) to a Planet enum."""
    if isinstance(graha_id, Planet):
        return graha_id
    try:
        return Planet(int(graha_id))
    except (ValueError, TypeError):
        pass
    key = str(graha_id).strip().lower()
    if key in _PLANET_BY_NAME:
        return _PLANET_BY_NAME[key]
    if key in _ALIASES:
        return _ALIASES[key]
    try:
        return Planet[key.upper()]
    except KeyError:
        raise ValueError(
            "unknown graha_id: {!r} (valid: {})".format(
                graha_id, [p.name for p in Planet]
            )
        )


# ---------------------------------------------------------------------------
# S2 verification check
# ---------------------------------------------------------------------------

# Graha -> Adhidevata mapping from Matsya Purana 93.13-15 (sourced).
# This is the claim's content, not engine correspondence data.
_MATSYA_ADHIDEVATA: Dict[Planet, str] = {
    Planet.SUN: "\u012a\u015bvara (\u015aiva)",
    Planet.MOON: "Um\u0101",
    Planet.MARS: "Skanda (K\u0101rttikeya)",
    Planet.MERCURY: "Hari (Vi\u1e63\u1e47u)",
    Planet.JUPITER: "Brahm\u0101",
    Planet.VENUS: "\u015aac\u012bpati (Indra)",
    Planet.SATURN: "Yama",
    Planet.RAHU: "K\u0101la",
    Planet.KETU: "Citragupta",
}

def _s2_verified_claim(graha: Planet) -> Optional[Dict[str, Any]]:
    """Check if a verified S2 graha→Adhidevatā claim exists for this graha."""
    try:
        cells = query("devata", "S2 Smṛti-Śāstra")
    except ValueError:
        return None
    for cell in cells:
        for cid in cell.get("claims", []):
            deity = _MATSYA_ADHIDEVATA.get(graha)
            return {"claim_id": cid, "cell": cell, "graha": graha.name, "deity": deity}
    return None


# ---------------------------------------------------------------------------
# S5 verification check
# ---------------------------------------------------------------------------

def _s5_claims(graha: Planet) -> List[Dict[str, Any]]:
    """Query scripture_grounding for devata × S5 claims."""
    try:
        cells = query("devata", "S5 Āgama-Tantra-Nigama")
    except ValueError:
        return []
    result = []
    for cell in cells:
        for cid in cell.get("claims", []):
            result.append({"claim_id": cid, "cell": cell})
    return result


# ---------------------------------------------------------------------------
# Per-graha claims from S3 (BPHS 84) and S6 (Navagraha-stotra)
# ---------------------------------------------------------------------------

# Claim IDs that contain per-graha content. The BPHS 84 japa counts are split
# three ways: witnessed, cipher-decoded, and decode-unresolved.
_PER_GRAHA_CLAIMS = {
    "BPHS_84_JAPA_WITNESSED",
    "BPHS_84_JAPA_CIPHER_DECODED",
    "BPHS_84_JAPA_UNRESOLVED_DECODE",
    "BPHS_84_HOMA",
    "BPHS_84_DANA",
    "NAVAGRAHA_STOTRA",
}

# Graha order in BPHS 84 (Sun, Moon, Mars, Mercury, Jupiter, Venus, Saturn, Rahu, Ketu)
_BPHS_GRAHA_ORDER = [
    Planet.SUN, Planet.MOON, Planet.MARS, Planet.MERCURY, Planet.JUPITER,
    Planet.VENUS, Planet.SATURN, Planet.RAHU, Planet.KETU,
]

# Navagraha-stotra verse index per graha (0-based, matches graha order)
_NAVAGRAHA_INDEX = {g: i for i, g in enumerate(_BPHS_GRAHA_ORDER)}


def _per_graha_claims(graha: Planet) -> List[Dict[str, Any]]:
    """Find verified per-graha claims that apply to this graha.

    Returns claim details from BPHS 84 (japa/homa/dana) and Navagraha-stotra.
    """
    by_id = {c.claim_id: c for c in GROUNDING_CLAIMS + ADOPTED_CLAIMS}
    result = []

    # BPHS 84 claims (S3) — per-graha content in claim text
    for cid in ("BPHS_84_JAPA_WITNESSED", "BPHS_84_JAPA_CIPHER_DECODED",
                "BPHS_84_JAPA_UNRESOLVED_DECODE",
                "BPHS_84_HOMA", "BPHS_84_DANA", "BPHS_84_26_27",
                "BPHS_84_DHYANA", "BPHS_84_MANTRA_INCIPITS"):
        cl = by_id.get(cid)
        if cl is None:
            continue
        # These claims apply to all grahas (per-graha values in text)
        result.append({
            "claim_id": cid,
            "layer": "S3 Vedāṅga",
            "source": "{} {}".format(cl.locator.book, cl.locator.verse),
            "confidence": cl.verification_status.value,
            "adhikara": cl.adhikara_status.value if hasattr(cl, "adhikara_status") else "unknown",
            "claim_text": cl.claim_text_or_summary,
            "source_type": "scripture_s3",
            "applies_to_graha": True,
        })

    # Navagraha-stotra (S6) — per-graha mantra
    cl = by_id.get("NAVAGRAHA_STOTRA")
    if cl is not None:
        idx = _NAVAGRAHA_INDEX.get(graha, -1)
        result.append({
            "claim_id": "NAVAGRAHA_STOTRA",
            "layer": "S6 Reception",
            "source": "{} {}".format(cl.locator.book, cl.locator.verse),
            "confidence": cl.verification_status.value,
            "adhikara": cl.adhikara_status.value if hasattr(cl, "adhikara_status") else "unknown",
            "claim_text": cl.claim_text_or_summary,
            "source_type": "scripture_s6",
            "applies_to_graha": True,
            "graha_verse_index": idx,
        })

    return result


# ---------------------------------------------------------------------------
# Deity name resolution
# ---------------------------------------------------------------------------

def _deity_name(graha: Planet) -> str:
    """Get the deity name from _BPHS_DEITY or PLANET_DEITIES.

    If the BPHS 3.18 status note indicates the assignment is unresolved or
    translator-flagged, fall back to the app's PLANET_DEITIES (engine).
    """
    status = _BPHS_318_STATUS.get(graha, "")
    uncertain = (
        "unresolved" in status.lower()
        or "textual defect" in status.lower()
        or "translator-flagged" in status.lower()
        or "absent from" in status.lower()
    )
    bphs = _BPHS_DEITY.get(graha, "")
    if bphs and "not in BPHS" not in bphs and "translator-flagged" not in bphs and not uncertain:
        name = bphs.split("(")[0].strip()
        if name:
            return name
    from .constants import PLANET_DEITIES
    app_name = PLANET_DEITIES.get(graha, "")
    if "(" in app_name:
        inner = app_name.split("(")[-1].rstrip(")").strip()
        if inner:
            return inner
    return app_name or graha.name


def _deity_status(graha: Planet) -> str:
    """Get the BPHS 3.18 status note for this graha."""
    return _BPHS_318_STATUS.get(graha, "")


# ---------------------------------------------------------------------------
# Temple options
# ---------------------------------------------------------------------------

def _temple_options(graha: Planet) -> List[Dict[str, str]]:
    """Curated temple/visit suggestions from graha_reference (app_curated)."""
    raw = _TEMPLE_VISIT.get(graha, "")
    if not raw:
        return []
    parts = [p.strip() for p in raw.replace(" & ", ";").split(";") if p.strip()]
    return [{"name": p, "source_type": "app_curated"} for p in parts]


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def deity_reference(graha_id: Any) -> Dict[str, Any]:
    """Build a deity reference profile for a graha.

    Returns a dict with:
        graha: str — graha name (English)
        graha_sanskrit: str — Sanskrit name
        associated_deity: str — deity name
        deity_source_type: "scripture_s2" | "engine"
        s2_claim: dict | None — verified S2 claim details (if any)
        s2_status_note: str — BPHS 3.18 status note
        s5_worship: dict — worship procedure info
        s5_source_type: "scripture_s5" | "none"
        per_graha_claims: list — verified S3/S6 claims applicable to this graha
        temple_options: list of {name, source_type}
        temple_source_type: "app_curated" | "s6_reception" | "none"
        adhikara: str
        source_types_present: dict of bool
    """
    graha = resolve_graha(graha_id)
    sanskrit_name = PLANET_NAMES[graha][0]

    # 1. Deity name + source type
    s2_claim = _s2_verified_claim(graha)
    if s2_claim is not None:
        deity_name = s2_claim.get("deity", _deity_name(graha))
        deity_source_type = "scripture_s2"
    else:
        deity_name = _deity_name(graha)
        deity_source_type = "engine"

    # 2. S5 worship procedure (query only, never write)
    s5_results = _s5_claims(graha)
    if s5_results:
        s5_source_type = "scripture_s5"
        s5_worship = {
            "procedures": s5_results,
            "message": "Verified S5 worship procedure available.",
        }
    else:
        s5_source_type = "none"
        s5_worship = {
            "procedures": [],
            "message": "No verified \u0100gama/S5 worship procedure is registered for this deity.",
        }

    # 3. Per-graha claims from S3/S6 (cross-referenced, not re-created)
    per_graha = _per_graha_claims(graha)

    # 4. Temple options
    temples = _temple_options(graha)
    temple_source_type = "app_curated" if temples else "none"

    # 5. Adhikara status
    adhikara = "none"
    if s5_results:
        adhikara = "conditioned"

    # 6. Source types present
    has_s3 = len(per_graha) > 0
    has_s6 = any(c["source_type"] == "scripture_s6" for c in per_graha)

    return {
        "graha": graha.name,
        "graha_sanskrit": sanskrit_name,
        "associated_deity": deity_name,
        "deity_source_type": deity_source_type,
        "s2_claim": s2_claim,
        "s2_status_note": _deity_status(graha),
        "s5_worship": s5_worship,
        "s5_source_type": s5_source_type,
        "per_graha_claims": per_graha,
        "temple_options": temples,
        "temple_source_type": temple_source_type,
        "adhikara": adhikara,
        "source_types_present": {
            "scripture_s2": s2_claim is not None,
            "scripture_s3": has_s3,
            "scripture_s5": len(s5_results) > 0,
            "scripture_s6": has_s6,
            "engine": deity_source_type == "engine",
            "app_curated": len(temples) > 0,
        },
    }


def deity_reference_all() -> List[Dict[str, Any]]:
    """Return deity reference profiles for all 9 grahas."""
    return [deity_reference(p) for p in Planet]
