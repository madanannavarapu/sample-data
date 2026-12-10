"""Tests for volume-z + ask router."""

from __future__ import annotations

from finance_mcp import history
from finance_mcp.qa import answer


class TestVolumeZ:
    def test_unusual(self, monkeypatch):
        import pandas as pd

        class T:
            def __init__(self, s):
                pass
            def history(self, period="1mo"):
                vols = [100.0] * 19 + [500.0]
                return pd.DataFrame({"Volume": vols})
        monkeypatch.setattr("yfinance.Ticker", T)
        v = history.volume_z("A.NS")
        assert v["available"] is True and v["verdict"] == "unusual"

    def test_thin(self, monkeypatch):
        import pandas as pd

        class T:
            def __init__(self, s):
                pass
            def history(self, period="1mo"):
                return pd.DataFrame({"Volume": [1.0, 2.0]})
        monkeypatch.setattr("yfinance.Ticker", T)
        assert history.volume_z("A.NS")["available"] is False


def _hooks(**kw):
    d = {"scorecard": lambda: {"hit_rate": 100.0, "brier": 0.12,
                               "counts": {"hits": 1, "misses": 0,
                                          "resolved": 1}},
         "ledger": lambda: {"total": 1, "pending": 0, "resolved": 1},
         "watchlist": lambda: [{"rank": 1, "instrument": "HDFCBANK"}],
         "alerts": lambda: {"pending": 2},
         "quote": lambda s: "719.05",
         "news": lambda s: [{"title": "Bank rallies"}],
         "picks": lambda: [{"symbol": "WELCORP.NS", "composite": 0.3}],
         "symbols": lambda: ["HDFCBANK.NS"]}
    d.update(kw)
    return d


class TestAsk:
    def test_scorecard(self):
        assert answer("what is my hit rate", _hooks())["intent"] == "scorecard"

    def test_picks(self):
        a = answer("best stocks to invest now", _hooks())
        assert a["intent"] == "picks" and "WELCORP" in a["answer"]

    def test_instrument(self):
        a = answer("why did hdfcbank move", _hooks())
        assert a["intent"] == "instrument"

    def test_help(self):
        assert answer("tell me a joke", _hooks())["intent"] == "help"
