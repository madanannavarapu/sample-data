"""Contract tests for the four deity roles.

The point of the module is that the roles stay separate, so the tests mostly
assert *non-equality* between roles plus the authority fields.
"""
import pytest

from vedic_astrology.constants import Planet
from vedic_astrology.deity import (
    DeityRole,
    MANTRA_CLAIM_DEITIES,
    graha_devata_refs,
    ishta_devata_refs,
    mantra_deity_refs,
    refs_for_planet,
    remedial_devata_refs,
)
from vedic_astrology.scripture_grounding import AdhikaraStatus, PRIORITY, Stratum

CHART = {
    Planet.SUN: 121.0, Planet.MOON: 45.0, Planet.MARS: 200.0,
    Planet.MERCURY: 310.0, Planet.JUPITER: 88.0, Planet.VENUS: 12.0,
    Planet.SATURN: 260.0, Planet.RAHU: 333.0,
}


def test_all_four_roles_are_represented():
    refs = (
        graha_devata_refs()
        + mantra_deity_refs()
        + remedial_devata_refs()
        + ishta_devata_refs(CHART)
    )
    assert {r.role for r in refs} == set(DeityRole)


def test_graha_role_is_descriptive_and_unanchored():
    refs = graha_devata_refs()
    assert len(refs) == 9
    for r in refs:
        assert r.role is DeityRole.GRAHA
        assert r.source_class is Stratum.VEDANGA
        assert r.source_claim_id is None
        assert r.adhikara is None            # authorises no practice
    assert "corroborated" in next(r.note for r in refs if r.planet is Planet.SUN)
    assert "unresolved" in next(r.note for r in refs if r.planet is Planet.JUPITER)
    assert "absent from BPHS" in next(r.note for r in refs if r.planet is Planet.RAHU)


def test_mantra_role_is_the_only_anchored_one():
    refs = mantra_deity_refs()
    assert len(refs) == len(MANTRA_CLAIM_DEITIES)
    for r in refs:
        assert r.role is DeityRole.MANTRA
        assert r.source_claim_id in PRIORITY
        assert r.source_class is PRIORITY[r.source_claim_id][0]
        assert r.adhikara is None
    assert all(r.adhikara is not AdhikaraStatus.OPEN for r in refs)


def test_remedial_role_is_prescriptive_and_splits_multi_deity_strings():
    refs = remedial_devata_refs()
    assert len(refs) > 9                       # several planets name 2 deities
    assert {r.planet for r in refs} == set(Planet)
    for r in refs:
        assert r.role is DeityRole.REMEDIAL
        assert r.adhikara is AdhikaraStatus.UNKNOWN   # assessed later, never OPEN
        assert r.source_class is Stratum.RECEPTION
        assert r.source_claim_id is None
    assert {"Lord Yama", "Lord Hanuman"} <= {r.deity for r in refs if r.planet is Planet.SATURN}


def test_ishta_role_carries_both_schemes_and_no_claim():
    refs = ishta_devata_refs(CHART)
    assert len(refs) == 2
    assert {r.role for r in refs} == {DeityRole.ISHTA}
    assert all(r.source_claim_id is None and r.adhikara is AdhikaraStatus.UNKNOWN for r in refs)
    # paddhati convention, NOT vedāṅga: BPHS has no iṣṭa-devatā derivation (#19)
    assert all(r.source_class is Stratum.RECEPTION for r in refs)
    assert len({r.note for r in refs}) == 2    # schemes stay distinguishable


def test_graha_and_remedial_deities_actually_differ():
    """The whole reason for the split: same planet, different deity."""
    sun = refs_for_planet(Planet.SUN)
    graha = {r.deity for r in sun["graha"]}
    remedial = {r.deity for r in sun["remedial"]}
    assert graha == {"Agni (Fire) — translator-flagged uncertain"}
    assert remedial == {"Lord Surya", "Lord Brahma"}
    assert graha.isdisjoint(remedial)

    saturn = refs_for_planet(Planet.SATURN)
    assert {r.deity for r in saturn["graha"]} != {r.deity for r in saturn["remedial"]}


def test_no_graha_ref_pretends_to_be_anchored():
    # audit item #17: BPHS 3.18 lists six names for seven grahas, so nothing
    # from that verse is registered yet — every note must say what is missing.
    for r in graha_devata_refs():
        assert r.source_claim_id is None
        assert r.note, "an unanchored assignment must state why"


def test_no_descriptive_ref_claims_practice_eligibility():
    for r in graha_devata_refs() + mantra_deity_refs():
        assert r.adhikara is None, "descriptive roles must not carry eligibility"
    for r in remedial_devata_refs() + ishta_devata_refs(CHART):
        assert r.adhikara is not None, "prescriptive roles must carry an eligibility status"
        assert r.adhikara is not AdhikaraStatus.OPEN, "OPEN requires an explicit source statement"


def test_refs_are_deterministic():
    assert graha_devata_refs() == graha_devata_refs()
    assert remedial_devata_refs() == remedial_devata_refs()
    assert mantra_deity_refs() == mantra_deity_refs()
    assert ishta_devata_refs(CHART) == ishta_devata_refs(dict(CHART))


def test_refs_for_planet_groups_by_role():
    grouped = refs_for_planet(Planet.SATURN, CHART)
    assert set(grouped) == {role.value for role in DeityRole}
    assert all(isinstance(v, list) for v in grouped.values())
    # iṣṭa-devatā is derived for the NATIVE: it lands on the derived planets only,
    # never on all nine. Result depends on the chart, so assert the shape.
    by_planet = {p: refs_for_planet(p, CHART)["ishta"] for p in Planet}
    assert any(by_planet.values()), "some planet must carry the derived candidates"
    assert sum(1 for v in by_planet.values() if v) <= 2
