"""Contract tests for the coverage matrix and scripture_grounding.query().

Locks the behaviour the future chart->desire->grounding bridge will consume:
lookup shape, determinism, honest empties, adhikara conservatism, and the
conflict-first cell-status rule. No fixtures, no framework beyond pytest.
"""
import pytest

from vedic_astrology.source_registry import SourceRegistry
from vedic_astrology.scripture_grounding import (
    AdhikaraStatus,
    ANCHORED_CELLS,
    CANONICAL_LAYER_OF,
    CELL_PARAMETER_MAP,
    PRACTICE_PARAMETERS,
    Stratum,
    adhikara_display,
    adhikara_of,
    coverage_matrix,
    most_restrictive,
    query,
    register_grounding,
    surface_conflict,
    _cell_status,
    _claim_conflicts,
    _primary,
)

LAYERS = [c for c in ("S1 Śruti", "S2 Smṛti-Śāstra", "S3 Vedāṅga", "S6 Reception")]


# --- 1. query contract ----------------------------------------------------

def test_query_mantra_returns_three_layers():
    cells = query("mantra")
    assert [c["canonical_layer"] for c in cells] == LAYERS


def test_query_mantra_s1_returns_rv_anchor():
    cells = query("mantra", "S1 Śruti")
    assert len(cells) == 1
    assert cells[0]["claims"] == ["RV_7_59_12"]
    assert cells[0]["status"] == "claim_verified"


def test_query_mantra_s2_returns_three_claims():
    cells = query("mantra", "S2 Sm\u1e5bti-\u015a\u0101stra")
    assert len(cells) == 1
    assert sorted(cells[0]["claims"]) == ["MBH_13_135", "RAM_6_105", "YAJ_1_293_311_GRAHA_SHANTI"]


def test_query_japa_returns_s2_s3_and_s6():
    cells = query("japa")
    assert [c["canonical_layer"] for c in cells] == ["S2 Sm\u1e5bti-\u015a\u0101stra", "S3 Ved\u0101\u1e45ga", "S6 Reception"]
    assert cells[0]["claims"] == ["YAJ_1_293_311_GRAHA_SHANTI"]
    assert cells[1]["claims"] == [
        "BPHS_84_JAPA_WITNESSED",
        "BPHS_84_JAPA_CIPHER_DECODED",
        "BPHS_84_JAPA_UNRESOLVED_DECODE",
    ]
    assert cells[2]["claims"] == ["NAVAGRAHA_BIJA"]


def test_query_vrata_returns_s2_vow_rule():
    cells = query("vrata")
    assert len(cells) == 1
    assert sorted(cells[0]["claims"]) == ["AGNI_195_VARA_VRATA", "MANU_2_189_VRATA"]
    assert cells[0]["canonical_layer"] == "S2 Smṛti-Śāstra"


def test_query_upavasa_spans_s2_and_s4():
    cells = query("upavasa")
    assert len(cells) == 2
    assert cells[0]["claims"] == ["YAJ_3_313_NIYAMAS", "MANU_11_212_UPAVASA"]
    assert cells[1]["claims"] == ["CARAKA_SU_22_LANGHANA"]
    assert cells[1]["canonical_layer"] == "S4 Upaveda"


def test_query_vedanga_mantra_returns_one():
    cells = query("mantra", "S3 Vedāṅga")
    assert len(cells) == 1
    assert cells[0]["claims"] == ["BPHS_84_MANTRA_INCIPITS"]


def test_query_dana_returns_bphs_dakshina():
    cells = query("dana", "S3 Vedāṅga")
    assert len(cells) == 1
    assert cells[0]["claims"] == ["BPHS_84_DANA"]
    assert cells[0]["adhikara_display"] == "conditioned"


def test_query_vedanga_homa_returns_bphs_claims():
    cells = query("homa", "S3 Vedāṅga")
    assert len(cells) == 1
    assert cells[0]["claims"] == ["BPHS_84_HOMA", "BPHS_87_4_13_PROCEDURE"]
    assert cells[0]["status"] == "claim_verified"


def test_query_sankalpa_raises_value_error():
    # sankalpa is the intent/desire axis, not a practice parameter
    with pytest.raises(ValueError):
        query("sankalpa")


def test_query_rejects_unknown_layer():
    with pytest.raises(ValueError):
        query("mantra", "S9 Invented")


def test_query_returns_only_cells_that_hold_claims():
    for parameter in PRACTICE_PARAMETERS:
        assert all(cell["claims"] for cell in query(parameter))


# --- 2. determinism -------------------------------------------------------

def test_query_is_deterministic():
    assert query("mantra") == query("mantra")
    assert query("japa") == query("japa")
    assert coverage_matrix() == coverage_matrix()
    assert [c["primary_claim"] for c in coverage_matrix()["cells"]] == [
        c["primary_claim"] for c in coverage_matrix()["cells"]
    ]


def test_primary_claim_rule_is_rank_then_confidence_then_id():
    # both claims are itihasa_purana / sanskrit-verified: id breaks the tie
    assert _primary(["RAM_6_105", "MBH_13_135"]) == "MBH_13_135"
    # rank beats confidence: BG (smrti, translation-verified) over SBH (purana)
    assert _primary(["SBH_2_3_10", "BG_7_22"]) == "BG_7_22"
    assert _primary(["BG_7_22", "SBH_2_3_10"]) == "BG_7_22"


# --- 3. honest empties ----------------------------------------------------

def test_empty_cell_has_no_material_found():
    empty = [c for c in coverage_matrix()["cells"] if not c["claims"]]
    assert empty and all(c["status"] == "no-material-found" for c in empty)
    assert _cell_status([]) == "no-material-found"


def test_empty_cell_adhikara_is_none():
    for cell in coverage_matrix()["cells"]:
        if not cell["claims"]:
            assert cell["adhikara_status"] is None
            assert cell["adhikara_display"] is None


# --- 4. adhikara ---------------------------------------------------------

def test_unknown_adhikara_displays_conditioned():
    assert adhikara_of("RAM_6_105") == AdhikaraStatus.UNKNOWN
    assert adhikara_display(AdhikaraStatus.UNKNOWN) == "conditioned"
    for cell in coverage_matrix()["cells"]:
        if cell["claims"]:
            assert cell["adhikara_display"] != "open"
            assert cell["adhikara_display"] is not None


def test_mudra_cell_requires_guru_and_holds_both_haṭha_witnesses():
    cells = query("mudra")
    assert len(cells) == 1
    assert cells[0]["claims"] == ["HYP_3_6_9_MUDRAS", "GHERANDA_3_MUDRAS"]
    assert cells[0]["adhikara_status"] == "guru_required"


def test_adhikara_is_per_cell_not_per_parameter():
    # two haṭha cells from the same two files: mudrā is restricted, āsana is not
    asana = {c["canonical_layer"]: c for c in query("asana")}
    assert asana["S6 Reception"]["claims"] == [
        "HYP_1_19_36_ASANA", "GHERANDA_2_1_6_ASANA",
    ]
    assert asana["S6 Reception"]["adhikara_status"] == "unknown"
    assert asana["S2 Smṛti-Śāstra"]["adhikara_status"] == "unknown"
    assert query("mudra")[0]["adhikara_status"] == "guru_required"


def test_unknown_adhikara_is_not_open():
    assert most_restrictive([AdhikaraStatus.OPEN, AdhikaraStatus.UNKNOWN]) == AdhikaraStatus.UNKNOWN
    assert most_restrictive([AdhikaraStatus.UNKNOWN]) != AdhikaraStatus.OPEN
    assert adhikara_display(AdhikaraStatus.UNKNOWN) != "open"
    assert most_restrictive([AdhikaraStatus.OPEN, AdhikaraStatus.GURU_REQUIRED]) == (
        AdhikaraStatus.GURU_REQUIRED
    )
    assert most_restrictive([]) is None


# --- 5. conflict ---------------------------------------------------------

def test_conflict_preserves_all_claims():
    sides = surface_conflict("CONF_SANCTION_VS_TEXT", register_grounding(SourceRegistry()))
    ids = [side["claim_id"] for side in sides if "claim_id" in side]
    assert ids == ["SBH_2_3_10", "SBH_2_3_10_PURPORT", "BG_7_22"]
    # every side keeps its own summary; nothing is merged or dropped
    assert all(side["summary"] for side in sides if "claim_id" in side)


def test_conflict_sets_conflicting_material():
    assert _claim_conflicts(["SBH_2_3_10"]) == ["CONF_SANCTION_VS_TEXT"]
    assert _cell_status(["SBH_2_3_10"]) == "conflicting-material"
    # a conflicting set still yields a deterministic primary
    claim_ids = ["SBH_2_3_10", "SBH_2_3_10_PURPORT", "BG_7_22"]
    assert _primary(claim_ids) == _primary(list(reversed(claim_ids))) == "BG_7_22"
    # today every conflict-bearing claim is doctrine-scoped, so no grid cell
    # is conflicting -- assert that rather than pretending one exists
    conflicting = [c for c in coverage_matrix()["cells"] if c["conflicts"]]
    assert conflicting == []


# --- 6. regression snapshot ---------------------------------------------

def test_cell_classification_is_complete():
    m = coverage_matrix()
    assert m["counts"]["by_classification"] == {
        "audited": 35,
        "no-material": 9,
        "blocked-witness": 21,
        "backlog": 73,
    }
    # audited <=> has claims; nothing is both
    for c in m["cells"]:
        assert (c["classification"] == "audited") == bool(c["claims"])


def test_every_empty_cell_states_a_reason():
    for c in coverage_matrix()["cells"]:
        if not c["claims"]:
            assert c["classification"] in {"no-material", "blocked-witness", "backlog"}
            assert c["classification_reason"], (c["parameter"], c["canonical_layer"])


def test_blocked_witness_cells_name_their_text_family():
    m = coverage_matrix()
    blocked = [c for c in m["cells"] if c["classification"] == "blocked-witness"]
    assert blocked
    assert all(len(c["classification_reason"]) > 10 for c in blocked)
    devata_s3 = next(
        c for c in m["cells"]
        if c["parameter"] == "devata" and c["canonical_layer"] == "S3 Vedāṅga"
    )
    assert "BPHS 3.18" in devata_s3["classification_reason"]


def test_no_material_is_declared_only_where_argued():
    m = coverage_matrix()
    no_mat = {(c["parameter"], c["canonical_layer"]) for c in m["cells"]
              if c["classification"] == "no-material"}
    # the conservative core: tantric-only practices never in smrti/vedanga/upaveda
    assert ("cakra", "S3 Vedāṅga") in no_mat
    assert ("mudra", "S1 Śruti") in no_mat
    assert ("tirtha", "S1 Śruti") in no_mat
    # NOT declared no-material where the corpus might in fact speak
    assert ("cakra", "S1 Śruti") not in no_mat      # minor yoga-upanisads
    assert ("music", "S2 Smṛti-Śāstra") not in no_mat


def test_coverage_counts_remain_138_32_9_106_9():
    m = coverage_matrix()
    assert m["counts"] == {
        "cells": 138,
        "filled": 35,
        "claims": 59,
        "empty": 103,
        "doctrine_anchors": 9,
        "distinct_claims": 48,
        "by_classification": {
            "audited": 35,
            "no-material": 9,
            "blocked-witness": 21,
            "backlog": 73,
        },
    }
    assert len(PRACTICE_PARAMETERS) == 23
    assert "muhurta" not in PRACTICE_PARAMETERS
    assert "yantra" not in PRACTICE_PARAMETERS and "ausadha" not in PRACTICE_PARAMETERS
    # the 7 practices the app serves but the first vocabulary omitted
    assert {"ratna", "rudraksha", "bhasma", "snana", "pranayama",
            "asana", "mudra"} <= set(PRACTICE_PARAMETERS)
    assert set(CELL_PARAMETER_MAP) == set(ANCHORED_CELLS)
    assert len({CANONICAL_LAYER_OF[s] for s in Stratum}) == 6
