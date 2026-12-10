"""Tests for performance stats + evidence summaries."""

from __future__ import annotations

from finance_mcp import history
from finance_mcp.evidence import summarize


class TestStats:
    def _bars(self, closes):
        return [{"date": f"2025-01-{i + 1:02d}", "close": c}
                for i, c in enumerate(closes)]

    def test_basic(self, tmp_path, monkeypatch):
        monkeypatch.setattr(history, "HISTORY_CSV",
                            str(tmp_path / "h.csv"))
        for i, c in enumerate([100.0, 110.0, 105.0, 120.0]):
            history.record("A", c, "t", date=f"2025-01-0{i + 1}")
        s = history.stats("A")
        assert s["available"] is True
        assert s["total_pct"] == 20.0
        assert s["max_dd_pct"] < 0

    def test_alpha(self, tmp_path, monkeypatch):
        monkeypatch.setattr(history, "HISTORY_CSV",
                            str(tmp_path / "h.csv"))
        for i, c in enumerate([100.0, 120.0]):
            history.record("A", c, "t", date=f"2025-01-0{i + 1}")
        bench = [{"date": "2025-01-01", "close": 100.0},
                 {"date": "2025-01-02", "close": 110.0}]
        assert history.stats("A", benchmark=bench)["alpha_vs_bench"] == 10.0

    def test_empty(self, tmp_path, monkeypatch):
        monkeypatch.setattr(history, "HISTORY_CSV",
                            str(tmp_path / "h.csv"))
        assert history.stats("X")["available"] is False


class TestEvidence:
    def _bars(self, closes):
        return [{"date": f"2025-01-{i + 1:02d}", "close": c}
                for i, c in enumerate(closes)]

    def test_full_brief(self):
        class H:
            def __init__(self, t):
                self.title, self.source = t, "ET"
        out = summarize("X.NS",
                        price_fn=lambda s: 100.0,
                        history_fn=lambda s: self._bars([100.0, 102.0]),
                        news_fn=lambda q: [H("Rally on results")],
                        bench_fn=lambda: self._bars([100.0, 100.6]))
        assert out["move_pct"] == 2.0
        assert out["specific_share_pct"] == 70.0
        assert "stock-specific" in out["lede"]

    def test_gaps_flagged(self):
        out = summarize("X.NS", price_fn=lambda s: 0.0,
                        history_fn=lambda s: [],
                        news_fn=lambda q: [], bench_fn=lambda: [])
        assert "no price history" in out["gaps"]
        assert "nothing to explain" in out["lede"]
