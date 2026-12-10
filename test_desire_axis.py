"""Contract tests for the desire axis over the anchored ŚB 2.3.2–9 catalogue."""
import pytest

from vedic_astrology.desire_axis import (
    CLAIM_ID,
    DESIRE_TAGS,
    DESIRE_TO_DEITY,
    DEITY_TO_PLANETS,
    UNMAPPED_DESIRES,
    deities_for,
    planetary_routes,
    routes_for_desire,
)
from vedic_astrology.scripture_grounding import (
    ANCHORED_CELLS,
    GROUNDING_CLAIMS,
    PRIORITY,
)


def _claim():
    return next(c for c in GROUNDING_CLAIMS if c.claim_id == CLAIM_ID)


def test_claim_is_anchored_and_registered():
    assert CLAIM_ID in PRIORITY
    assert any(CLAIM_ID in claim_ids for claim_ids in ANCHORED_CELLS.values())


def test_every_verse_cited_exists_in_the_audited_claim_text():
    summary = _claim().claim_text_or_summary
    verses = {p.verse for pairs in DESIRE_TO_DEITY.values() for p in pairs}
    verses |= {p.verse for p in UNMAPPED_DESIRES}
    assert verses == {"2.3.2", "2.3.3", "2.3.4", "2.3.5", "2.3.6", "2.3.7", "2.3.8", "2.3.9"}
    for verse in verses:
        assert verse + ":" in summary, verse


def test_every_desire_tag_has_at_least_one_catalogue_pair():
    assert set(DESIRE_TO_DEITY) == set(DESIRE_TAGS)
    for tag in DESIRE_TAGS:
        assert DESIRE_TO_DEITY[tag]
        assert deities_for(tag) == DESIRE_TO_DEITY[tag]


def test_progeny_is_text_only():
    # Prajāpatis and Pitṛs have no planetary remedy row — do not stretch one
    route = routes_for_desire("progeny")
    assert route["status"] == "text-only"
    assert route["planetary"] == []
    assert [d["deity"] for d in route["deities"]] == ["Prajāpatis", "Pitṛs"]


def test_wealth_reaches_rahu_via_durga():
    route = routes_for_desire("wealth")
    assert route["status"] == "grounded"
    assert {"deity": "Māyā (Durgā)", "verse": "2.3.3", "planets": ["RAHU"]} in route["planetary"]


def test_relationship_reaches_moon_via_uma():
    route = routes_for_desire("relationship")
    assert {"deity": "Umā (Satī/Parvati)", "verse": "2.3.7", "planets": ["MOON"]} in route["planetary"]
    # Urvaśī and Gandharvas stay text-only
    assert {d["deity"] for d in route["text_only"]} == {"Urvaśī", "Gandharvas"}


def test_moksha_is_text_only_and_points_at_the_attainment_claim():
    route = routes_for_desire("moksha")
    assert route["status"] == "text-only"
    assert route["deities"][0]["deity"] == "Puruṣaṃ Param"
    assert "SBH_2_3_10" in route["deities"][0]["note"]


def test_unknown_desire_raises():
    with pytest.raises(ValueError):
        deities_for("immortality")
    with pytest.raises(ValueError):
        routes_for_desire("sankalpa")


def test_planetary_map_only_names_planets_this_app_carries():
    from vedic_astrology.constants import Planet

    assert set(DEITY_TO_PLANETS) <= {
        pair.deity for pairs in DESIRE_TO_DEITY.values() for pair in pairs
    }
    for planets in DEITY_TO_PLANETS.values():
        assert planets and all(isinstance(p, Planet) for p in planets)


def test_unmapped_desires_are_declared_not_dropped():
    assert [p.term for p in UNMAPPED_DESIRES] == ["svarga-kāma"]
    assert all(p.deity not in DEITY_TO_PLANETS for p in UNMAPPED_DESIRES)


def test_routes_are_deterministic():
    assert routes_for_desire("wealth") == routes_for_desire("wealth")
    assert planetary_routes("status_renown") == planetary_routes("status_renown")
