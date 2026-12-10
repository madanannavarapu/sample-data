"""
SPEC 8 Phase 2B tests: POST /api/procedures thin adapter
=========================================================
The SPEC 7 ProcedureResolver is exposed without modification: the route
passes inputs through, serializes the ProcedureInstruction with full
provenance, and never invents values (unresolved fields stay listed).

Run: py -m pytest test_procedures_api.py -q
"""

from vedic_astrology.web.app import app

client = app.test_client()


def _post(**overrides):
    body = {"planet": "Jupiter", "category": "general", "remedy_name": "Yellow Sapphire"}
    body.update(overrides)
    return client.post("/api/procedures", json=body)


def test_01_resolve_jupiter_general():
    """Known planet+category resolves with provenance; deferred fields
    stay explicitly unresolved."""
    resp = _post()
    assert resp.status_code == 200, resp.get_json()
    payload = resp.get_json()
    assert payload["status"] == "success", payload
    assert payload["planet"] == "Jupiter"
    assert payload["category"] == "general"
    assert payload["procedure_status"] in (
        "resolved", "partially_resolved", "unresolved", "conflict",
    )
    assert payload["resolved"]["mantra"] == "Om Gram Greem Groum Sah Guruve Namaha"
    assert payload["resolved"]["metal"] == "Gold"
    assert payload["associations"]["day"] == "Thursday"
    for deferred in ("tithi", "nakshatra", "muhurta"):
        assert deferred in payload["unresolved_fields"]
    rule_ids = [s["rule_id"] for s in payload["sources"]]
    assert "JUPITER_MANTRA" in rule_ids
    assert payload["references"]["claim"] == "BPHS_87_4_13_PROCEDURE"


def test_02_unknown_planet_is_400():
    """Unknown planet fails explicitly instead of resolving garbage."""
    resp = _post(planet="Pluto")
    assert resp.status_code == 400
    assert resp.get_json()["status"] == "error"


def test_03_response_shape_keys():
    """Contract keys the UI renderer depends on are all present."""
    resp = _post()
    assert resp.status_code == 200, resp.get_json()
    payload = resp.get_json()
    for key in (
        "status", "planet", "category", "remedy_name", "procedure_status",
        "resolved", "associations", "unresolved_fields", "conflicts",
        "sources", "priority", "references",
    ):
        assert key in payload, key
