"""SPEC 8 Phase 1S — internal BirthFacts boundary & invariant audit tests.

Validation-only. Covers the Tithi transition boundary, Krishna Chaturdashi
six-part boundaries, rule-vs-part independence, the timezone invariant,
unknown-value invariants. No production semantics are asserted here beyond
what Phases 1Q/1R already pinned.
"""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from vedic_astrology.astronomical import Location
from vedic_astrology.birth_facts import build_birth_facts, compute_tithi_part
from vedic_astrology.birth_rule_projection import evaluate_birth_facts
from vedic_astrology.panchanga_engine import PanchangaEngine

BLR = Location(12.9716, 77.5946, "Asia/Kolkata")
IST = ZoneInfo("Asia/Kolkata")
UTC = ZoneInfo("UTC")
ENGINE = PanchangaEngine()

# Fixed anchor inside Krishna Chaturdashi, Dec 2026 (tithi 29). The active
# interval is derived from this anchor inside each test, so every derived
# boundary instant is fully deterministic.
CHATURDASHI_ANCHOR = datetime(2026, 12, 7, 4, 0, tzinfo=IST)
AMAVASYA_ANCHOR = datetime(2026, 11, 8, 18, 0, tzinfo=IST)   # tithi 30, part 2
WRONG_TITHI_ANCHOR = datetime(2026, 9, 18, 17, 30, tzinfo=IST)  # tithi 8, part 2


def _chaturdashi_interval():
    p = ENGINE.calculate(CHATURDASHI_ANCHOR, BLR)
    assert p.tithi.number == 29  # sanity: anchor is inside Krishna Chaturdashi
    return p.tithi.start_utc, p.tithi.end_utc


def _probe(dt_utc):
    """Panchanga + part at an instant, as the production path sees it."""
    p = ENGINE.calculate(dt_utc.astimezone(IST), BLR)
    part = compute_tithi_part(p.datetime_utc, p.tithi.start_utc, p.tithi.end_utc)
    return p, part


def _part_midpoint(start_utc, end_utc, part):
    """Exactly halfway through the given 1..6 part — safely inside it."""
    return start_utc + (end_utc - start_utc) * ((part - 0.5) / 6)


class TestTithiTransitionBoundary:
    """1S-B: exact start / just before / exact end / just after."""

    def test_01_exact_start_new_tithi_part_one(self):
        start, _end = _chaturdashi_interval()
        p, part = _probe(start)
        assert p.tithi.number == 29  # Krishna Chaturdashi active at exact start
        assert part == 1

    def test_02_before_start_previous_tithi(self):
        start, _end = _chaturdashi_interval()
        for delta in (timedelta(seconds=1), timedelta(seconds=60)):
            p, part = _probe(start - delta)
            assert p.tithi.number == 28  # Krishna Trayodashi
            assert 1 <= part <= 6       # previous tithi, part stays in range

    def test_03_exact_end_next_tithi_part_one(self):
        _start, end = _chaturdashi_interval()
        p, part = _probe(end)
        assert p.tithi.number == 30  # engine transitioned to Amavasya
        assert part == 1

    def test_04_just_before_end_last_part(self):
        _start, end = _chaturdashi_interval()
        p, part = _probe(end - timedelta(seconds=1))
        assert p.tithi.number == 29  # still Chaturdashi
        assert part == 6

    def test_05_after_end_next_tithi_part_one(self):
        _start, end = _chaturdashi_interval()
        p, part = _probe(end + timedelta(seconds=60))
        assert p.tithi.number == 30
        assert part == 1


class TestChaturdashiSixParts:
    """1S-C: tithi_part classification around the five 1/6 boundaries."""

    def test_06_part_boundaries_shift_by_1s(self):
        start, end = _chaturdashi_interval()
        for i in range(1, 6):
            b = start + (end - start) * (i / 6)
            _, part_exact = _probe(b)
            _, part_before = _probe(b - timedelta(seconds=1))
            _, part_after = _probe(b + timedelta(seconds=1))
            assert part_exact == i + 1      # boundary belongs to the next part
            assert part_before == i          # 1s earlier: previous part
            assert part_after == i + 1       # 1s later: next part

    def test_07_all_six_parts_classified(self):
        start, end = _chaturdashi_interval()
        for part in range(1, 7):
            p, got = _probe(_part_midpoint(start, end, part))
            assert p.tithi.number == 29
            assert got == part

    def test_08_parts_2_to_6_match_parts_1_does_not(self):
        start, end = _chaturdashi_interval()
        for part in range(1, 7):
            bf = build_birth_facts(_part_midpoint(start, end, part).astimezone(IST), BLR)
            result = evaluate_birth_facts(bf)
            if part == 1:
                assert result.rule_id is None  # NO MATCH
                assert result.status.value == "rule_not_matched"
            else:
                assert result.rule_id == "BPHS_87_KRISHNA_CHATURDASHI_PARTS_2_6"
                assert result.status.value == "matched"

    def test_09_rule_requires_tithi_and_part_not_part_alone(self):
        # Same part value, non-matching tithi -> rule must NOT fire.
        bf = build_birth_facts(AMAVASYA_ANCHOR, BLR)       # tithi 30, part 2
        r = evaluate_birth_facts(bf)
        assert bf.tithi.number == 30 and bf.tithi_part == 2
        assert r.rule_id != "BPHS_87_KRISHNA_CHATURDASHI_PARTS_2_6"

        bf = build_birth_facts(WRONG_TITHI_ANCHOR, BLR)    # tithi 8, part 2
        r = evaluate_birth_facts(bf)
        assert bf.tithi.number == 8 and bf.tithi_part == 2
        assert r.rule_id != "BPHS_87_KRISHNA_CHATURDASHI_PARTS_2_6"

        bf = build_birth_facts(datetime(2026, 12, 7, 2, 23, tzinfo=IST), BLR)  # Chaturdashi, part 1
        r = evaluate_birth_facts(bf)
        assert bf.tithi.number == 29 and bf.tithi_part == 1
        assert r.rule_id != "BPHS_87_KRISHNA_CHATURDASHI_PARTS_2_6"


class TestTimezoneInvariant:
    """1S-E: same physical instant, two timezone representations."""

    def test_10_equivalent_instants_agree(self):
        a = build_birth_facts(datetime(2026, 12, 7, 2, 23, tzinfo=IST), BLR)
        b = build_birth_facts(datetime(2026, 12, 6, 20, 53, tzinfo=UTC), BLR)
        assert a.datetime_utc == b.datetime_utc
        assert (a.tithi.number, a.tithi.name) == (b.tithi.number, b.tithi.name)
        assert a.tithi_part == b.tithi_part
        assert a.nakshatra.name == b.nakshatra.name
        assert a.pada == b.pada
        assert a.yoga.number == b.yoga.number and a.yoga.name == b.yoga.name
        assert a.karana.number == b.karana.number
        assert a.gandanta.is_gandanta == b.gandanta.is_gandanta
        assert a.abhukta_mula.status == b.abhukta_mula.status
        assert a.sankranti.is_sankranti == b.sankranti.is_sankranti


class TestUnknownValueInvariants:
    """1S-K: explicitly unknown values remain unknown."""

    def test_11_abhukta_mula_stays_unknown(self):
        for anchor in (CHATURDASHI_ANCHOR, AMAVASYA_ANCHOR, WRONG_TITHI_ANCHOR):
            bf = build_birth_facts(anchor, BLR)
            assert bf.abhukta_mula.status == "unknown"
            assert isinstance(bf.abhukta_mula.nakshatra_is_mula, bool)

    def test_12_sankranti_exposes_tolerance_not_exact_ingress(self):
        bf = build_birth_facts(AMAVASYA_ANCHOR, BLR)
        # Tolerance semantics: bool flag + a measured distance field. A far
        # instant must not be relabeled as exact ingress.
        assert isinstance(bf.sankranti.is_sankranti, bool)
        assert isinstance(bf.sankranti.distance_to_ingress, float)
        assert bf.sankranti.distance_to_ingress > 0.5
        assert bf.sankranti.is_sankranti is False