"""Tests for finance_mcp ranking + alerts — M8.

Covers: composite score blending, watchlist ordering, alert
thresholds, cooldown, and delivery tracking.
"""

from __future__ import annotations

import pytest

from finance_mcp.ranking import RankingEngine, RankedCall, DEFAULT_WEIGHTS
from finance_mcp.alerts import AlertEngine, Alert, AlertSeverity


# ---------------------------------------------------------------- ranking --

class TestRankingEngine:
    def test_composite_score(self):
        engine = RankingEngine()
        factors = [
            type("F", (), {"name": "momentum", "score": 0.5, "n": 1})(),
            type("F", (), {"name": "trend", "score": 0.3, "n": 1})(),
        ]
        call = engine.rank("T1", "HDFCBANK", factors, "high")
        assert -1.0 <= call.composite_score <= 1.0
        assert call.alert_level in ("none", "watch", "alert", "urgent")

    def test_watchlist_ordering(self):
        engine = RankingEngine()
        for i, score in enumerate([0.1, 0.8, 0.4]):
            factors = [type("F", (), {"name": "momentum", "score": score, "n": 1})()]
            engine.rank(f"T{i}", f"INST{i}", factors)
        wl = engine.watchlist(2)
        assert len(wl) == 2
        assert wl[0].composite_score >= wl[1].composite_score
        assert wl[0].rank == 1 and wl[1].rank == 2

    def test_watchlist_top_n(self):
        engine = RankingEngine()
        for i in range(5):
            factors = [type("F", (), {"name": "momentum", "score": 0.1 * (i + 1), "n": 1})()]
            engine.rank(f"T{i}", f"INST{i}", factors)
        assert len(engine.watchlist(3)) == 3
        assert len(engine.watchlist(10)) == 5

    def test_default_weights_sum(self):
        assert abs(sum(DEFAULT_WEIGHTS.values()) - 1.0) < 0.01

    def test_alert_thresholds(self):
        w = {"momentum": 0.5, "trend": 0.3, "regime": 0.2}
        engine = RankingEngine(weights=w)
        factors = [type("F", (), {"name": "momentum", "score": 0.9, "n": 1})(),
                   type("F", (), {"name": "trend", "score": 0.9, "n": 1})(),
                   type("F", (), {"name": "regime", "score": 0.9, "n": 1})()]
        call = engine.rank("T1", "X", factors)
        assert call.alert_level == "urgent"
        factors = [type("F", (), {"name": "momentum", "score": 0.2, "n": 1})()]
        call2 = engine.rank("T2", "X", factors)
        assert call2.alert_level == "watch"
        factors = [type("F", (), {"name": "momentum", "score": 0.0, "n": 1})()]
        call3 = engine.rank("T3", "X", factors)
        assert call3.alert_level == "none"

    def test_all_factors_clamped(self):
        """Even with extreme factor inputs, composite stays in [-1, 1]."""
        engine = RankingEngine()
        extreme = [type("F", (), {"name": n, "score": 1.5, "n": 1})()
                   for n in DEFAULT_WEIGHTS]
        call = engine.rank("T1", "X", extreme)
        assert -1.0 <= call.composite_score <= 1.0

    def test_empty_rank(self):
        engine = RankingEngine()
        assert engine.watchlist(5) == []
        assert engine.count() == 0

    def test_ranked_at_stamped(self):
        import datetime as _dt
        engine = RankingEngine()
        factors = [type("F", (), {"name": "momentum", "score": 0.5, "n": 1})()]
        call = engine.rank("T1", "X", factors)
        assert call.ranked_at == _dt.date.today().isoformat()


# ---------------------------------------------------------------- alerts --

class TestAlertEngine:
    def test_no_alert_below_threshold(self):
        engine = AlertEngine()
        call = type("C", (), {"alert_level": "none", "thesis_id": "T1",
                               "instrument": "X", "composite_score": 0.0})()
        assert engine.check(call) == []

    def test_alert_fires(self):
        engine = AlertEngine(cooldown_minutes=0)
        call = type("C", (), {"alert_level": "urgent", "thesis_id": "T1",
                               "instrument": "X", "composite_score": 0.6})()
        alerts = engine.check(call)
        assert len(alerts) == 1
        assert alerts[0].severity == AlertSeverity.URGENT
        assert not alerts[0].delivered

    def test_cooldown(self):
        engine = AlertEngine(cooldown_minutes=60)
        call = type("C", (), {"alert_level": "alert", "thesis_id": "T1",
                               "instrument": "X", "composite_score": 0.4})()
        engine.check(call)
        assert len(engine.check(call)) == 0  # still in cooldown

    def test_cooldown_expires(self):
        engine = AlertEngine(cooldown_minutes=0)
        call = type("C", (), {"alert_level": "alert", "thesis_id": "T1",
                               "instrument": "X", "composite_score": 0.4})()
        engine.check(call)
        assert len(engine.check(call)) == 1  # cooldown expired

    def test_mark_delivered(self):
        engine = AlertEngine(cooldown_minutes=0)
        call = type("C", (), {"alert_level": "alert", "thesis_id": "T1",
                               "instrument": "X", "composite_score": 0.4})()
        engine.check(call)
        assert engine.mark_delivered("T1") == 1
        assert len(engine.pending_alerts()) == 0

    def test_alert_summary(self):
        engine = AlertEngine(cooldown_minutes=0)
        call1 = type("C", (), {"alert_level": "urgent", "thesis_id": "T1",
                                "instrument": "X", "composite_score": 0.6})()
        call2 = type("C", (), {"alert_level": "watch", "thesis_id": "T2",
                                "instrument": "Y", "composite_score": 0.2})()
        engine.check(call1)
        engine.check(call2)
        s = engine.alert_summary()
        assert s["pending"] == 2
        assert s["by_severity"]["urgent"] == 1
        assert s["by_severity"]["watch"] == 1

    def test_pending_after_deliver(self):
        engine = AlertEngine(cooldown_minutes=0)
        call = type("C", (), {"alert_level": "alert", "thesis_id": "T1",
                               "instrument": "X", "composite_score": 0.4})()
        engine.check(call)
        assert len(engine.pending_alerts()) == 1
        engine.mark_delivered("T1")
        assert len(engine.pending_alerts()) == 0
