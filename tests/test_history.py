"""Tests for finance_mcp price history store."""

from __future__ import annotations

import pytest

from finance_mcp import history


@pytest.fixture
def store(tmp_path, monkeypatch):
    monkeypatch.setattr(history, "HISTORY_CSV", str(tmp_path / "h.csv"))
    return history


class TestRecordSeries:
    def test_empty_series(self, store):
        assert store.series("X.NS") == []

    def test_roundtrip(self, store):
        assert store.record("A.NS", 100.0, "t", date="2025-01-01") is True
        assert store.record("A.NS", 101.0, "t", date="2025-01-02") is True
        s = store.series("A.NS")
        assert [p["close"] for p in s] == [100.0, 101.0]
        assert s[0]["date"] == "2025-01-01"

    def test_dedup_same_day(self, store):
        assert store.record("A.NS", 100.0, "t", date="2025-01-01") is True
        assert store.record("A.NS", 999.0, "t", date="2025-01-01") is False
        assert store.series("A.NS")[0]["close"] == 100.0

    def test_symbols_isolated(self, store):
        store.record("A.NS", 1.0, "t", date="2025-01-01")
        store.record("B.NS", 2.0, "t", date="2025-01-01")
        assert len(store.series("A.NS")) == 1
        assert len(store.series("B.NS")) == 1

    def test_days_limit(self, store):
        for i in range(1, 6):
            store.record("A.NS", float(i), "t",
                         date=f"2025-01-0{i}")
        assert len(store.series("A.NS", days=3)) == 3
        assert store.series("A.NS", days=3)[0]["close"] == 3.0


class TestWindowReturn:
    def test_basic(self, store):
        store.record("A.NS", 100.0, "t", date="2025-01-01")
        store.record("A.NS", 110.0, "t", date="2025-01-02")
        w = store.window_return("A.NS", 30)
        assert w["available"] is True and w["ret_pct"] == 10.0

    def test_empty(self, store):
        assert store.window_return("X", 30)["available"] is False


class TestBackfill:
    def test_backfill_uses_yfinance(self, store, monkeypatch):
        import pandas as pd
        df = pd.DataFrame(
            {"Close": [10.0, 11.0]},
            index=pd.to_datetime(["2025-01-01", "2025-01-02"]))
        class T:
            def __init__(self, s):
                pass
            def history(self, period="3mo"):
                return df
        monkeypatch.setattr("yfinance.Ticker", T)
        assert store.backfill("A.NS") == 2
        assert len(store.series("A.NS")) == 2

    def test_backfill_empty(self, store, monkeypatch):
        import pandas as pd
        class T:
            def __init__(self, s):
                pass
            def history(self, period="3mo"):
                return pd.DataFrame()
        monkeypatch.setattr("yfinance.Ticker", T)
        assert store.backfill("A.NS") == 0


class TestBreadth:
    def test_counts(self, store):
        store.record("A.NS", 10.0, "t", date="2025-01-01")
        store.record("A.NS", 11.0, "t", date="2025-01-02")
        store.record("B.NS", 20.0, "t", date="2025-01-01")
        store.record("B.NS", 19.0, "t", date="2025-01-02")
        store.record("C.NS", 5.0, "t", date="2025-01-01")
        b = store.breadth(["A.NS", "B.NS", "C.NS", "D.NS"])
        assert (b["advances"], b["declines"]) == (1, 1)
        assert b["missing"] == ["C.NS", "D.NS"]
        assert b["ratio"] == 0.5

    def test_empty(self, store):
        b = store.breadth(["X"])
        assert b["counted"] == 0 and b["ratio"] == 0.0


class TestBackfillNav:
    def test_converts_dates(self, store, monkeypatch):
        class R:
            status_code = 200
            def json(self):
                return {"data": [
                    {"date": "01-09-2026", "nav": "10.10"},
                    {"date": "02-09-2026", "nav": "10.20"},
                    {"date": "bad", "nav": "x"}]}
        monkeypatch.setattr("requests.get", lambda *a, **k: R())
        assert store.backfill_nav(119051) == 2
        s = store.series("NAV:119051")
        assert [p["date"] for p in s] == ["2026-09-01", "2026-09-02"]
        assert s[-1]["close"] == 10.2

    def test_http_error(self, store, monkeypatch):
        import pytest as _pt

        class R:
            status_code = 500
            def json(self):
                return {}
        monkeypatch.setattr("requests.get", lambda *a, **k: R())
        with _pt.raises(ConnectionError):
            store.backfill_nav(119051)
