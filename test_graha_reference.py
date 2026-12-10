"""Shape + primary-source spot checks for the Graha Reference grid."""
from vedic_astrology.constants import PLANET_MANTRAS, Planet
from vedic_astrology.graha_reference import COLUMN_ORDER, build_grid


def test_grid_shape():
    rows = build_grid()
    assert len(rows) == 9
    keys = [k for k, _ in COLUMN_ORDER]
    assert len(keys) == 31
    assert keys[0] == "planet"
    for r in rows:
        assert list(r["columns"].keys()) == keys
        for cell in r["columns"].values():
            assert set(cell) == {"value", "stratum", "confidence", "source"}


def test_sun_primary_sources():
    sun = build_grid()[0]
    assert sun["planet"] == "SUN"
    c = sun["columns"]
    assert "Rama" in c["avatar"]["value"]
    assert "Agni" in c["graha_devata"]["value"]
    assert c["stotra_verse"]["value"].startswith("Verse 1")
    assert "blood-red" in c["complexion"]["value"]
    assert "extension" in c["tattva"]["value"]
    assert "Savitr" in c["prakriti_kala"]["value"]
    assert c["mudra"]["stratum"] == "modern"
    assert c["chakra"]["stratum"] == "modern"
    assert c["abhisheka"]["stratum"] == "temple-practice"


def test_graha_chant_matches_app_constants():
    for r in build_grid():
        pl = Planet[r["planet"]]
        assert r["columns"]["graha_chant"]["value"] == PLANET_MANTRAS[pl]


def test_bphs_deity_spot_checks():
    rows = {r["planet"]: r["columns"] for r in build_grid()}
    assert "Varuna" in rows["MOON"]["graha_devata"]["value"]
    assert "Indra" in rows["JUPITER"]["graha_devata"]["value"]
    assert "not in BPHS" in rows["RAHU"]["graha_devata"]["value"]
    assert "4th & 8th" in rows["MARS"]["special_aspect"]["value"]
    assert "3rd & 7th" in rows["SATURN"]["special_aspect"]["value"]
    assert rows["VENUS"]["tattva"]["value"].startswith("water")


def test_ista_and_symptoms():
    from vedic_astrology.graha_reference import SYMPTOM_COLUMNS, build_symptoms
    sun = build_grid()[0]
    assert "authority" in sun["columns"]["ista_fulfillment"]["value"]
    assert len(SYMPTOM_COLUMNS) == 6
    sym = build_symptoms()
    assert len(sym) == 9
    assert sym[0]["graha"] == "Sun"
    assert "Libra" in sym[0]["triggers"]
    assert "Ashwini" in sym[8]["triggers"]


def test_api_route():
    from vedic_astrology.web.app import app
    c = app.test_client()
    r = c.get("/api/graha-reference")
    j = r.get_json()
    assert r.status_code == 200
    assert len(j["rows"]) == 9
    assert len(j["columns"]) == 31
    assert len(j["symptoms"]) == 9
