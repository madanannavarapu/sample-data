"""Tests for finance_mcp data pipeline — M2: fallback chain + cache integration."""

from __future__ import annotations

from unittest.mock import patch

import pytest

from finance_mcp.cache import TTLCache
from finance_mcp.quotes import fetch_quote, _fallback_chain, _fetch_yfinance, _fetch_yahoo_json, _fetch_stooq
from finance_mcp.amfi import fetch_nav


# ---------------------------------------------------------------- quotes --

class TestQuoteFallback:
    def test_yfinance_returns_quote(self):
        with patch("finance_mcp.quotes._fetch_yfinance", return_value=(719.05, "yfinance", True)):
            result = _fallback_chain("HDFCBANK.NS")
        assert result == (719.05, "yfinance", True)

    def test_yahoo_json_fallback(self):
        with patch("finance_mcp.quotes._fetch_yfinance", return_value=None), \
             patch("finance_mcp.quotes._fetch_yahoo_json", return_value=(718.9, "yahoo-json", True)):
            result = _fallback_chain("HDFCBANK.NS")
        assert result[1] == "yahoo-json"

    def test_stooq_final_fallback(self):
        with patch("finance_mcp.quotes._fetch_yfinance", return_value=None), \
             patch("finance_mcp.quotes._fetch_yahoo_json", return_value=None), \
             patch("finance_mcp.quotes._fetch_stooq", return_value=(717.5, "stooq", True)):
            result = _fallback_chain("AAPL.US")
        assert result[1] == "stooq"

    def test_no_source_returns_none(self):
        with patch("finance_mcp.quotes._fetch_yfinance", return_value=None), \
             patch("finance_mcp.quotes._fetch_yahoo_json", return_value=None), \
             patch("finance_mcp.quotes._fetch_stooq", return_value=None):
            result = _fallback_chain("BAD.XXX")
        assert result is None

    def test_fetch_quote_caches_fresh(self):
        c = TTLCache(ttls={"quotes": 100.0})
        with patch("finance_mcp.quotes._fallback_chain", return_value=(1712.0, "yfinance", True)):
            value, source, fresh = fetch_quote("HDFCBANK.NS", cache=c)
        assert value == 1712.0 and source == "yfinance" and fresh is True
        # second call returns from cache, no network
        value2, source2, fresh2 = fetch_quote("HDFCBANK.NS", cache=c)
        assert value2 == value and source2 == source

    def test_fetch_quote_stale_refetches(self):
        import time
        c = TTLCache(ttls={"quotes": 0.02})
        c.put("quotes", "HDFCBANK.NS", 1000.0)
        time.sleep(0.05)
        assert c.get("quotes", "HDFCBANK.NS").stale is True
        with patch("finance_mcp.quotes._fallback_chain", return_value=(1712.0, "yfinance", True)):
            value, _, _ = fetch_quote("HDFCBANK.NS", cache=c)
        assert value == 1712.0

    def test_fetch_quote_none_puts_empty(self):
        c = TTLCache()
        with patch("finance_mcp.quotes._fallback_chain", return_value=None):
            with pytest.raises(ConnectionError):
                fetch_quote("BAD.XXX", cache=c)
        assert c.get("quotes", "BAD.XXX") is not None and c.get("quotes", "BAD.XXX").empty


# ---------------------------------------------------------------- amfi ----

class TestAmfi:
    def test_fetch_nav_caches(self):
        c = TTLCache(ttls={"nav": 100.0})
        with patch("finance_mcp.amfi.requests.get") as mock_get:
            mock_get.return_value.status_code = 200
            mock_get.return_value.json.return_value = {
                "data": [{"nav": 125.4, "date": "2026-09-27"}]
            }
            nav, source, fresh = fetch_nav(146826, cache=c)
        assert nav == 125.4 and source == "amfi" and fresh is True
        # second call returns from cache
        nav2, source2, _ = fetch_nav(146826, cache=c)
        assert nav2 == nav and source2 == source

    def test_fetch_nav_stale_refetches(self):
        import time
        c = TTLCache(ttls={"nav": 0.02})
        c.put("nav", "146826", 100.0)
        time.sleep(0.05)
        with patch("finance_mcp.amfi.requests.get") as mock_get:
            mock_get.return_value.status_code = 200
            mock_get.return_value.json.return_value = {
                "data": [{"nav": 125.4, "date": "2026-09-27"}]
            }
            nav, _, _ = fetch_nav(146826, cache=c)
        assert nav == 125.4

    def test_fetch_nav_http_error(self):
        c = TTLCache()
        with patch("finance_mcp.amfi.requests.get") as mock_get:
            mock_get.return_value.status_code = 500
            with pytest.raises(ConnectionError):
                fetch_nav(999999, cache=c)
        assert c.get("nav", "999999") is not None and c.get("nav", "999999").empty

    def test_fetch_nav_no_data(self):
        c = TTLCache()
        with patch("finance_mcp.amfi.requests.get") as mock_get:
            mock_get.return_value.status_code = 200
            mock_get.return_value.json.return_value = {"data": []}
            with pytest.raises(ValueError):
                fetch_nav(999999, cache=c)
