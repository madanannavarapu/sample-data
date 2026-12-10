"""Tests for user-set alert rules (pure evaluation)."""

from __future__ import annotations

import pytest

from finance_mcp import useralerts as ua


def _store():
    return {"rules": [], "fired": []}


class TestRules:
    def test_add_price(self):
        s = _store()
        r = ua.add_rule(s, "price_below", "reliance.ns", 2800.0)
        assert r["id"] == "R001" and r["symbol"] == "RELIANCE.NS"

    def test_bad_kind(self):
        with pytest.raises(ValueError):
            ua.add_rule(_store(), "nope")

    def test_remove(self):
        s = _store()
        ua.add_rule(s, "price_below", "A", 1.0)
        assert ua.remove_rule(s, "R001") is True
        assert ua.remove_rule(s, "R001") is False

    def test_save_load(self, tmp_path):
        p = tmp_path / "u.json"
        s = _store()
        ua.add_rule(s, "event", note="results day")
        ua.save_store(s, p)
        assert ua.load_rules(p)["rules"][0]["kind"] == "event"

    def test_missing_file(self, tmp_path):
        assert ua.load_rules(tmp_path / "no.json") == {"rules": [],
                                                       "fired": []}


class TestEvaluate:
    def test_price_below_fires(self):
        s = _store()
        ua.add_rule(s, "price_below", "RELIANCE.NS", 2800.0)
        out = ua.evaluate(s, {"RELIANCE.NS": 2790.0}, {}, today="2025-01-01")
        assert len(out) == 1 and "2790" in out[0]["message"]

    def test_no_refire_same_day(self):
        s = _store()
        ua.add_rule(s, "price_below", "A", 10.0)
        ua.evaluate(s, {"A": 9.0}, {}, today="2025-01-01")
        assert ua.evaluate(s, {"A": 9.0}, {}, today="2025-01-01") == []
        assert len(ua.evaluate(s, {"A": 9.0}, {},
                               today="2025-01-02")) == 1

    def test_daymove(self):
        s = _store()
        ua.add_rule(s, "daymove", "A", 5.0)
        out = ua.evaluate(s, {}, {"A": -6.2}, today="2025-01-01")
        assert len(out) == 1 and "-6.2%" in out[0]["message"]
        s2 = _store()
        ua.add_rule(s2, "daymove", "A", 5.0)
        assert ua.evaluate(s2, {}, {"A": 2.0},
                           today="2025-01-01") == []

    def test_event_due(self):
        s = _store()
        ua.add_rule(s, "event", note="RBI policy")
        s["rules"][0]["level"] = "2025-01-01"
        out = ua.evaluate(s, {}, {}, today="2025-01-02")
        assert len(out) == 1 and "RBI" in out[0]["message"]

    def test_unknown_symbol_silent(self):
        s = _store()
        ua.add_rule(s, "price_below", "ZZZ", 1.0)
        assert ua.evaluate(s, {}, {}, today="2025-01-01") == []
