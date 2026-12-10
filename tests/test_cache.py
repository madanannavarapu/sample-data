"""Tests for finance_mcp.cache — M1: TTL + data_stale flags."""

import time

import pytest

from finance_mcp.cache import TTLCache


def fresh_entry(e):
    return e is not None and not e.stale and not e.empty


class TestTTLCache:
    def test_put_get_returns_fresh(self):
        c = TTLCache(ttls={"quotes": 100.0})
        c.put("quotes", "HDFCBANK", 1712.0)
        e = c.get("quotes", "HDFCBANK")
        assert fresh_entry(e)
        assert e.value == 1712.0

    def test_get_unknown_returns_none(self):
        c = TTLCache()
        assert c.get("quotes", "MISSING") is None

    def test_expiry_sets_stale(self):
        c = TTLCache(ttls={"quotes": 0.02})  # 20 ms TTL
        c.put("quotes", "RELIANCE", 2400.0)
        assert fresh_entry(c.get("quotes", "RELIANCE"))
        time.sleep(0.05)
        e = c.get("quotes", "RELIANCE")
        assert e is not None and e.stale and not e.empty

    def test_put_empty_flags_empty(self):
        c = TTLCache(ttls={"news": 100.0})
        c.put_empty("news", "NO_NEWS_ITEM")
        e = c.get("news", "NO_NEWS_ITEM")
        assert e is not None and e.empty and not e.stale

    def test_invalidate_removes(self):
        c = TTLCache()
        c.put("quotes", "INFY", 1500.0)
        c.invalidate("quotes", "INFY")
        assert c.get("quotes", "INFY") is None

    def test_health_report_counts(self):
        c = TTLCache(ttls={"quotes": 100.0, "nav": 100.0, "news": 100.0})
        c.put("quotes", "HDFCBANK", 1712.0)
        c.put_empty("nav", "PPFLEX")
        r = c.health_report()
        assert r["quotes"]["fresh"] == 1 and r["quotes"]["stale"] == 0
        assert r["nav"]["empty"] == 1 and r["nav"]["total"] == 1
        assert r["news"]["total"] == 0 and r["news"]["fresh"] == 0  # zero-count source is reported

    def test_source_ttl(self):
        c = TTLCache()
        assert c.source_ttl("quotes") == pytest.approx(15 * 60)
        assert c.source_ttl("unknown") is None

    def test_clear(self):
        c = TTLCache()
        c.put("quotes", "HDFCBANK", 1.0)
        c.clear()
        assert len(c) == 0

    def test_ages(self):
        c = TTLCache()
        c.put("quotes", "HDFCBANK", 1.0)
        ages = c.ages()
        assert "quotes:HDFCBANK" in ages
        assert ages["quotes:HDFCBANK"] >= 0.0
