"""Deity resolution — chart trigger → active graha → S2 deity.

This module implements the derived_deity_reference rule:
    IF graha G is selected by chart trigger
    AND S2 contains graha G → deity D
    THEN display deity D as "scriptural Adhidevatā for active graha G"

This is a DERIVED composition, not a scripture claim. It combines:
- chart trigger (daśā lord, affliction, etc.) from the chart engine
- S2 deity mapping (Matsya Purāṇa 93) for the active graha
- S3 graha remedies (BPHS 84) for the active graha
- S5 worship procedure (if a verified claim exists)
- Temple options (app_curated)

The output is labelled 'derived_deity_reference' — it is personalized
(chart trigger selects the graha) but the deity-remedy link is inferred,
not sourced. Only a direct 'for graha X, worship deity Y' verse can
upgrade it to 'scripture-selected'.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from .constants import Planet, PLANET_NAMES
from .deity_reference import deity_reference, resolve_graha


def deity_resolution(chart_trigger: str, graha_id: Any) -> Dict[str, Any]:
    """Resolve a deity reference from a chart trigger.

    Parameters
    ----------
    chart_trigger : str
        The chart condition that selected this graha (e.g., "Mars mahādaśā active",
        "Mars affliction", "current daśā lord").
    graha_id : str | int | Planet
        The graha selected by the chart trigger.

    Returns
    -------
    dict with keys:
        chart_trigger, active_graha, active_graha_sanskrit, resolution_type,
        deity, graha_remedy, deity_specific_worship, type_b_bridge,
        temple_options, temple_source_type, summary, source_types_present
    """
    graha = resolve_graha(graha_id)
    sanskrit_name = PLANET_NAMES[graha][0]
    profile = deity_reference(graha)

    # Determine if there's a Type B bridge claim (graha → deity → procedure)
    # Currently none exist — S5 has 0 claims
    has_type_b = False
    type_b_claim_id = None

    # Check if any S5 claim explicitly links this graha to the deity
    s5_results = profile["s5_worship"].get("procedures", [])
    for proc in s5_results:
        if isinstance(proc, dict) and proc.get("graha") == graha.name:
            has_type_b = True
            type_b_claim_id = proc.get("claim_id")
            break

    deity_name = profile["associated_deity"]
    deity_source = profile["deity_source_type"]

    source_label = "Matsya Purāṇa 93" if deity_source == "scripture_s2" else "engine"

    return {
        "chart_trigger": chart_trigger,
        "active_graha": graha.name,
        "active_graha_sanskrit": sanskrit_name,
        "resolution_type": "derived_deity_reference",
        "deity": {
            "name": deity_name,
            "source_type": deity_source,
            "source_claim": profile["s2_claim"],
            "status_note": profile["s2_status_note"],
        },
        "graha_remedy": {
            "claims": profile["per_graha_claims"],
            "source_type": "scripture_s3",
            "note": "BPHS 84 graha-specific remedies (japa, homa, dāna, puja principle)",
        },
        "deity_specific_worship": {
            "available": profile["s5_source_type"] == "scripture_s5",
            "source_type": profile["s5_source_type"],
            "message": profile["s5_worship"]["message"],
            "procedures": profile["s5_worship"].get("procedures", []),
        },
        "type_b_bridge": {
            "available": has_type_b,
            "claim_id": type_b_claim_id,
            "note": (
                "No Type B bridge claim (graha → deity → procedure) is registered. "
                "Only a direct 'for graha X, worship deity Y' verse can upgrade "
                "this to a deity-specific personalized remedy."
            ),
        },
        "temple_options": profile["temple_options"],
        "temple_source_type": profile["temple_source_type"],
        "summary": (
            "{trigger} is active. {source} maps {graha} to {deity}. "
            "BPHS 84 provides {graha}-specific japa, homa, and d\\u0101na. "
            "No verified deity-specific worship procedure is currently registered."
        ).format(
            trigger=chart_trigger,
            source=source_label,
            graha=graha.name,
            deity=deity_name,
        ),
        "source_types_present": profile["source_types_present"],
    }
