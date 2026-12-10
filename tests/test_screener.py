"""Tests for market screener (mocked network)."""

from __future__ import annotations

import pytest

from finance_mcp import screener


_NIFTY_CSV = ("Company Name,Industry,Symbol,Series,ISIN Code\n"
              "HDFC Bank,Financial Services,HDFCBANK,EQ,INE001\n"
              "Reliance,Energy,RELIANCE,EQ,INE002\n")

_MF = [{"schemeCode": 119051, "schemeName": "Test Flexi Cap Fund"},
       {"schemeCode": 99, "schemeName": "Other Debt Fund"}]


class _Resp:
    def __init__(self, status=200, text="", payload=None):
        self.status_code = status
        self.text = text
        self._payload = payload
    def json(self):
        return self._payload


class TestNifty500:
    def test_parses_symbols(self, monkeypatch):
        monkeypatch.setattr("finance_mcp.screener.requests.get",
                            lambda *a, **k: _Resp(200, _NIFTY_CSV))
        assert screener.nifty500() == ["HDFCBANK.NS", "RELIANCE.NS"]

    def test_http_error(self, monkeypatch):
        monkeypatch.setattr("finance_mcp.screener.requests.get",
                            lambda *a, **k: _Resp(404, ""))
        with pytest.raises(ConnectionError):
            screener.nifty500()


class TestScreen:
    def _frame(self):
        import pandas as pd
        idx = pd.date_range("2024-01-01", periods=250, freq="B")
        up = pd.Series([100 + i * 0.5 for i in range(250)], index=idx)
        down = pd.Series([100 - i * 0.2 for i in range(250)], index=idx)
        return pd.concat({"A.NS": up, "B.NS": down}, axis=1)

    def test_ranks_up_first(self, monkeypatch):
        import pandas as pd
        frame = self._frame()
        monkeypatch.setattr(
            "yfinance.download",
            lambda *a, **k: pd.concat({"Close": frame}, axis=1))
        board = screener.screen(["A.NS", "B.NS"])
        assert [r["symbol"] for r in board] == ["A.NS", "B.NS"]
        assert board[0]["screen_score"] > board[1]["screen_score"]
        assert board[0]["above_200dma"] is True

    def test_empty(self, monkeypatch):
        import pandas as pd
        monkeypatch.setattr("yfinance.download",
                            lambda *a, **k: pd.DataFrame())
        assert screener.screen(["A.NS"]) == []

    def test_period_passthrough(self, monkeypatch):
        import pandas as pd
        seen = {}
        def fake(symbols, period="1y", **k):
            seen["period"] = period
            return pd.DataFrame()
        monkeypatch.setattr("yfinance.download", fake)
        screener.screen(["A.NS"], period="3mo")
        assert seen["period"] == "3mo"


class TestSweepFile:
    def test_roundtrip(self, tmp_path, monkeypatch):
        monkeypatch.setattr(screener, "_SWEEP_PATH",
                            tmp_path / "sweep.json")
        screener.save_sweep([{"symbol": "A.NS"}], "2025-01-01")
        assert screener.load_sweep()["board"] == [{"symbol": "A.NS"}]

    def test_missing(self, tmp_path, monkeypatch):
        monkeypatch.setattr(screener, "_SWEEP_PATH",
                            tmp_path / "no.json")
        assert screener.load_sweep() == {"as_of": None, "period": "1y",
                                         "board": []}


class TestMfSearch:
    def test_search(self, monkeypatch, tmp_path):
        monkeypatch.setattr(screener, "_MF_PATH", tmp_path / "m.json")
        monkeypatch.setattr("finance_mcp.screener.requests.get",
                            lambda *a, **k: _Resp(200, payload=_MF))
        out = screener.mf_search("flexi")
        assert len(out) == 1 and out[0]["schemeCode"] == 119051

    def test_blank_query(self, monkeypatch, tmp_path):
        assert screener.mf_search("   ") == []
