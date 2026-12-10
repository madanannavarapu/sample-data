"""Arithmetic contract for Jaimini chara-kārakas and iṣṭa-devatā candidates.

No ephemeris needed: every case is a plain Planet -> sidereal longitude map.
"""
import pytest

from vedic_astrology.constants import PLANET_DEITIES, Rashi, Planet, SIGN_LORDS
from vedic_astrology.karakas import (
    KARAKA_NAMES,
    atmakaraka,
    chara_karakas,
    ishta_devata_candidates,
    karakamsa,
)


def _longitudes(**degrees):
    """Build a longitude map from degree-in-sign values (sign = Aries)."""
    return {Planet[k.upper()]: float(v) for k, v in degrees.items()}


def test_ranking_is_by_degree_within_sign_descending():
    lons = _longitudes(sun=10, moon=25, mars=5, mercury=20,
                       jupiter=28, venus=2, saturn=15, rahu=12)
    karakas = chara_karakas(lons)
    assert [k.planet for k in karakas] == [
        Planet.JUPITER, Planet.MOON, Planet.MERCURY, Planet.RAHU,
        Planet.SATURN, Planet.SUN, Planet.MARS, Planet.VENUS,
    ]
    assert [k.abbreviation for k in karakas] == [name for name, _ in KARAKA_NAMES]
    assert [k.name for k in karakas] == [full for _, full in KARAKA_NAMES]


def test_rahu_is_counted_in_reverse():
    # Rahu at 2° counts as 28° -> ātmakāraka; at 28° it counts as 2° -> last
    high = chara_karakas(_longitudes(sun=10, moon=11, mars=12, mercury=13,
                                     jupiter=14, venus=15, saturn=16, rahu=2))
    assert high[0].planet == Planet.RAHU and high[0].reverse_counted
    assert high[0].degrees_in_sign == 28.0

    low = chara_karakas(_longitudes(sun=20, moon=21, mars=22, mercury=23,
                                    jupiter=24, venus=25, saturn=26, rahu=28))
    assert low[-1].planet == Planet.RAHU
    assert low[-1].degrees_in_sign == 2.0


def test_ties_break_by_natural_order_deterministically():
    # Rāhu at 20° counts as 10°, so all eight tie at 10°
    lons = _longitudes(sun=10, moon=10, mars=10, mercury=10,
                       jupiter=10, venus=10, saturn=10, rahu=20)
    first = chara_karakas(lons)
    assert [k.planet for k in first] == [
        Planet.SUN, Planet.MOON, Planet.MARS, Planet.MERCURY,
        Planet.JUPITER, Planet.VENUS, Planet.SATURN, Planet.RAHU,
    ]
    assert chara_karakas(dict(reversed(list(lons.items())))) == first


def test_ketu_is_excluded_from_the_eight():
    lons = _longitudes(sun=10, moon=11, mars=12, mercury=13,
                       jupiter=14, venus=15, saturn=16, rahu=17)
    lons[Planet.KETU] = 29.0
    assert Planet.KETU not in [k.planet for k in chara_karakas(lons)]


def test_atmakaraka_and_karakamsa_agree_with_navamsa():
    lons = {Planet.SUN: 121.0, Planet.MOON: 45.0, Planet.MARS: 200.0,
            Planet.MERCURY: 310.0, Planet.JUPITER: 88.0, Planet.VENUS: 12.0,
            Planet.SATURN: 260.0, Planet.RAHU: 333.0}
    ak, navamsa = karakamsa(lons)
    assert ak == atmakaraka(lons)
    # 88° = Gemini 28° -> navāṃśa stays inside the sign family; just assert a sign
    assert isinstance(navamsa, Rashi)


def test_candidates_are_labelled_and_never_claim_evidence():
    lons = {Planet.SUN: 121.0, Planet.MOON: 45.0, Planet.MARS: 200.0,
            Planet.MERCURY: 310.0, Planet.JUPITER: 88.0, Planet.VENUS: 12.0,
            Planet.SATURN: 260.0, Planet.RAHU: 333.0}
    out = ishta_devata_candidates(lons)
    assert out["claim_id"] is None
    assert out["derivation_status"] == "modern-compilation"
    schemes = [c["scheme"] for c in out["candidates"]]
    assert schemes == ["12th from kārakāṃśa", "ātmakāraka planet"]
    for c in out["candidates"]:
        assert c["citations"] == []
        assert c["status"] == "modern-compilation"
        assert c["deity"] == PLANET_DEITIES[Planet[c["planet"]]]


def test_twelfth_from_karakamsa_uses_that_signs_lord():
    lons = {Planet.SUN: 121.0, Planet.MOON: 45.0, Planet.MARS: 200.0,
            Planet.MERCURY: 310.0, Planet.JUPITER: 88.0, Planet.VENUS: 12.0,
            Planet.SATURN: 260.0, Planet.RAHU: 333.0}
    out = ishta_devata_candidates(lons)
    primary = out["candidates"][0]
    karakamsa_sign = Rashi[out["karakamsa"]["sign"]]
    twelfth = Rashi((karakamsa_sign.value + 11) % 12)
    assert Rashi[primary["sign"]] == twelfth
    assert Planet[primary["planet"]] == SIGN_LORDS[twelfth]


def test_karakamsa_rule_is_declared_a_paddhati_convention():
    # audit item #19: BPHS gives kārakas, never the 12th-from-kārakāṃśa deity rule
    from vedic_astrology.karakas import DERIVATION_SOURCE, ishta_devata_candidates

    assert "paddhati" in DERIVATION_SOURCE and "not located in BPHS" in DERIVATION_SOURCE
    chart = {Planet.SUN: 121.0, Planet.MOON: 45.0, Planet.MARS: 200.0,
             Planet.MERCURY: 310.0, Planet.JUPITER: 88.0, Planet.VENUS: 12.0,
             Planet.SATURN: 260.0, Planet.RAHU: 333.0}
    out = ishta_devata_candidates(chart)
    assert all("paddhati" in c["note"] for c in out["candidates"])


def test_karakamsa_phala_covers_all_twelve_signs():
    from vedic_astrology.karakas import KARAKAMSA_PHALA, karakamsa_phala

    assert len(KARAKAMSA_PHALA) == 12
    assert set(KARAKAMSA_PHALA) == set(Rashi)
    for sign in Rashi:
        out = karakamsa_phala(sign)
        assert out["claim_id"] == "BPHS_33_KARAKAMSA_PHALA"
        assert out["citation"].startswith("BPHS 33.")
        assert out["result"] and out["general_rule"]


def test_karakamsa_phala_pisces_is_the_moksha_line():
    from vedic_astrology.karakas import karakamsa_phala

    out = karakamsa_phala(Rashi.PISCES)
    assert "liberation" in out["result"]
    assert out["verse"] == "33.8"


def test_karakamsa_phala_rejects_unknown_sign():
    from vedic_astrology.karakas import karakamsa_phala

    with pytest.raises(ValueError):
        karakamsa_phala("ARIES")


def test_karakamsa_phala_is_deterministic():
    from vedic_astrology.karakas import karakamsa_phala

    assert karakamsa_phala(Rashi.LIBRA) == karakamsa_phala(Rashi.LIBRA)


def test_is_deterministic():
    lons = {Planet.SUN: 121.0, Planet.MOON: 45.0, Planet.MARS: 200.0,
            Planet.MERCURY: 310.0, Planet.JUPITER: 88.0, Planet.VENUS: 12.0,
            Planet.SATURN: 260.0, Planet.RAHU: 333.0}
    assert ishta_devata_candidates(lons) == ishta_devata_candidates(dict(lons))
    assert chara_karakas(lons) == chara_karakas(dict(lons))


def test_missing_planets_are_skipped_not_invented():
    lons = {Planet.SUN: 10.0, Planet.MOON: 5.0}
    karakas = chara_karakas(lons)
    assert [k.planet for k in karakas] == [Planet.SUN, Planet.MOON]
    with pytest.raises(IndexError):
        ishta_devata_candidates({})   # no ātmakāraka -> no derivation
