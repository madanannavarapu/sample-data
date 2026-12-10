"""Tests for con-call briefs, seasonality, F&O gauge (mocked)."""

from __future__ import annotations

import pytest

from finance_mcp.concall import get_brief
from finance_mcp.fo import pcr


class TestConcall:
    def test_qoq_math(self, monkeypatch):
        import pandas as pd
        q = pd.DataFrame({"2025Q1": [100.0, 20.0], "2024Q4": [80.0, 10.0]},
                         index=["Total Revenue", "Net Income"])

        class T:
            def __init__(self, s):
                pass
            @property
            def calendar(self):
                return {"Earnings Date": "2025-01-20"}
            @property
            def quarterly_income_stmt(self):
                return q
        monkeypatch.setattr("yfinance.Ticker", T)
        b = get_brief("X.NS", news_fn=lambda q: [])
        assert b["revenue_qoq_pct"] == 25.0
        assert b["profit_qoq_pct"] == 100.0
        assert b["earnings_date"] == "2025-01-20"

    def test_total_failure_honest(self, monkeypatch):
        class T:
            def __init__(self, s):
                raise ConnectionError("down")
        monkeypatch.setattr("yfinance.Ticker", T)
        b = get_brief("X.NS")
        assert b["revenue_qoq_pct"] is None and b["news"] == []


class TestSeasonality:
    def test_monthly_avg(self, tmp_path, monkeypatch):
        from finance_mcp import history
        monkeypatch.setattr(history, "HISTORY_CSV",
                            str(tmp_path / "h.csv"))
        history.record("A.NS", 100.0, "t", date="2025-01-30")
        history.record("A.NS", 110.0, "t", date="2025-01-31")
        history.record("A.NS", 121.0, "t", date="2025-02-01")
        s = history.seasonality("A.NS")
        assert s["months"]["2025-01"]["avg_pct"] == 10.0
        assert s["months"]["2025-02"]["n"] == 1

    def test_empty(self, tmp_path, monkeypatch):
        from finance_mcp import history
        monkeypatch.setattr(history, "HISTORY_CSV",
                            str(tmp_path / "h.csv"))
        assert history.seasonality("X")["months"] == {}


class TestPcr:
    def test_bands(self, monkeypatch):
        import pandas as pd

        class Ch:
            calls = pd.DataFrame({"openInterest": [100.0],
                                  "volume": [10.0]})
            puts = pd.DataFrame({"openInterest": [150.0],
                                 "volume": [5.0]})

        class T:
            def __init__(self, s):
                pass
            @property
            def options(self):
                return ["2025-01-30"]
            def option_chain(self, e):
                return Ch()
        monkeypatch.setattr("yfinance.Ticker", T)
        g = pcr("X.NS")
        assert g["pcr_oi"] == 1.5 and "bullish" in g["band"]

    def test_no_chain(self, monkeypatch):
        class T:
            def __init__(self, s):
                pass
            @property
            def options(self):
                return []
        monkeypatch.setattr("yfinance.Ticker", T)
        assert pcr("X.NS")["available"] is False
