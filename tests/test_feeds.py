"""Tests for delivery% + smart-money fetchers (mocked network)."""

from __future__ import annotations

import pytest

from finance_mcp.cache import TTLCache
from finance_mcp.delivery import _parse, fetch_delivery
from finance_mcp.smartmoney import _mentions, fetch_smart_money


_BHAV = ("SYMBOL,SERIES,OPEN,HIGH,LOW,CLOSE,TOTTRDQTY,DELIVQTY,DELIVPER\n"
         "HDFCBANK,EQ,700,710,695,705,1000000,580000,58.0\n"
         "RELIANCE,EQ,2500,2520,2490,2510,2000000,900000,45.0\n")

_BLK = ("SYMBOL,CLIENT,BUYSELL,QTY,PRICE,DATE\n"
        "RELIANCE,ABC FUND,BUY,500000,2510,01-09-2026\n")


class _Resp:
    def __init__(self, status=200, text=""):
        self.status_code = status
        self.text = text


class TestDeliveryParse:
    def test_hit(self):
        assert _parse(_BHAV, "HDFCBANK.NS") == 58.0

    def test_suffix_stripped(self):
        assert _parse(_BHAV, "reliance") == 45.0

    def test_miss(self):
        assert _parse(_BHAV, "NOPE.NS") is None

    def test_no_deliv_column(self):
        assert _parse("SYMBOL,CLOSE\nA,1\n", "A") is None


class TestFetchDelivery:
    def test_ok_and_cached(self, monkeypatch):
        monkeypatch.setattr("finance_mcp.delivery.requests.get",
                            lambda *a, **k: _Resp(200, _BHAV))
        c = TTLCache()
        assert fetch_delivery("HDFCBANK.NS", cache=c) == (58.0,
                                                          c.get("delivery", "HDFCBANK.NS").data_source)

    def test_cache_hit_skips_network(self, monkeypatch):
        c = TTLCache()
        c.put("delivery", "HDFCBANK.NS", 58.0, data_source="d")
        def boom(*a, **k):
            raise AssertionError("no network")
        monkeypatch.setattr("finance_mcp.delivery.requests.get", boom)
        assert fetch_delivery("HDFCBANK.NS", cache=c) == (58.0, "d")

    def test_all_miss_raises_and_flags(self, monkeypatch):
        monkeypatch.setattr("finance_mcp.delivery.requests.get",
                            lambda *a, **k: _Resp(404, ""))
        c = TTLCache()
        with pytest.raises(ConnectionError):
            fetch_delivery("HDFCBANK.NS", cache=c)
        assert c.get("delivery", "HDFCBANK.NS").empty


class TestMentions:
    def test_hit(self):
        assert _mentions(_BLK, "RELIANCE.NS") is True

    def test_miss(self):
        assert _mentions(_BLK, "HDFCBANK.NS") is False


class TestBatch:
    def test_fetch_many(self, monkeypatch):
        from finance_mcp.delivery import fetch_many
        monkeypatch.setattr("finance_mcp.delivery.requests.get",
                            lambda *a, **k: _Resp(200, _BHAV))
        out = fetch_many(["HDFCBANK.NS", "RELIANCE.NS", "NOPE.NS"])
        assert out["HDFCBANK.NS"][0] == 58.0
        assert out["RELIANCE.NS"][0] == 45.0
        assert "NOPE.NS" not in out

    def test_check_many(self, monkeypatch):
        from finance_mcp.smartmoney import check_many
        monkeypatch.setattr("finance_mcp.smartmoney.requests.get",
                            lambda *a, **k: _Resp(200, _BLK))
        out = check_many(["RELIANCE.NS", "HDFCBANK.NS"])
        assert set(out) == {"RELIANCE.NS"}


class TestFetchSmartMoney:
    def test_deal_seen(self, monkeypatch):
        monkeypatch.setattr("finance_mcp.smartmoney.requests.get",
                            lambda *a, **k: _Resp(200, _BLK))
        c = TTLCache()
        seen, _ = fetch_smart_money("RELIANCE.NS", cache=c)
        assert seen is True

    def test_no_deal_empty(self, monkeypatch):
        monkeypatch.setattr("finance_mcp.smartmoney.requests.get",
                            lambda *a, **k: _Resp(200, _BLK))
        c = TTLCache()
        seen, _ = fetch_smart_money("HDFCBANK.NS", cache=c)
        assert seen is False
        assert c.get("smartmoney", "HDFCBANK.NS").empty
