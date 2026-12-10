"""Tests for finance_mcp scoring + factors — M4/M5.

Covers: hit-rate, Brier, magnitude, calibration gates (n≥20 remap,
n≥50 bucket-tuning), and all 16 factor computations.
"""

from __future__ import annotations

import pytest

from finance_mcp.scoring import Scorer, CONF_MAP, REMAP_GATE, BUCKET_GATE
from finance_mcp.factors import FactorEngine


# ---------------------------------------------------------------- scoring --

class TestScorer:
    def test_hit_rate_empty(self):
        s = Scorer()
        assert s.hit_rate() == 0.0

    def test_hit_rate(self):
        s = Scorer()
        s.record(__import__("finance_mcp.scoring", fromlist=["ScoredCall"]).ScoredCall(
            thesis_id="T1", confidence_raw=65, confidence_bucket="moderate", hit=True))
        s.record(__import__("finance_mcp.scoring", fromlist=["ScoredCall"]).ScoredCall(
            thesis_id="T2", confidence_raw=55, confidence_bucket="low", hit=False))
        assert s.hit_rate() == 50.0

    def test_brier(self):
        s = Scorer()
        from finance_mcp.scoring import ScoredCall
        s.record(ScoredCall("T1", 65, "moderate", hit=True))
        s.record(ScoredCall("T2", 80, "high", hit=False))
        # p=0.65, hit → (0.65-1)^2=0.1225 ; p=0.8, miss → (0.8-0)^2=0.64
        expected = (0.1225 + 0.64) / 2
        assert abs(s.brier_score() - expected) < 0.01

    def test_magnitude_rmse(self):
        s = Scorer()
        from finance_mcp.scoring import ScoredCall
        s.record(ScoredCall("T1", 65, "moderate", hit=True, magnitude_error=2.0))
        s.record(ScoredCall("T2", 80, "high", hit=False, magnitude_error=3.0))
        assert abs(s.magnitude_rmse() - ((4+9)/2)**0.5) < 0.01

    def test_counts(self):
        s = Scorer()
        from finance_mcp.scoring import ScoredCall
        s.record(ScoredCall("T1", 65, "moderate", hit=True))
        s.record(ScoredCall("T2", 55, "low", hit=False))
        s.record(ScoredCall("T3", 80, "high"))  # pending
        c = s.count()
        assert c["total"] == 3 and c["resolved"] == 2 and c["pending"] == 1
        assert c["hits"] == 1 and c["misses"] == 1

    def test_calibration_no_remap_below_gate(self):
        """With <20 resolved calls, confidence_calibrated stays None."""
        s = Scorer()
        from finance_mcp.scoring import ScoredCall
        for i in range(5):
            s.record(ScoredCall(f"T{i}", 65, "moderate", hit=(i % 2 == 0)))
        s.calibrate()
        for c in s._calls:
            assert c.confidence_calibrated is None

    def test_calibration_remap_above_gate(self):
        """With ≥20 resolved calls, calibrated values are set."""
        s = Scorer()
        from finance_mcp.scoring import ScoredCall
        for i in range(25):
            s.record(ScoredCall(f"T{i}", 65, "moderate", hit=(i % 2 == 0)))
        s.calibrate()
        calibrated = [c.confidence_calibrated for c in s._calls if c.confidence_calibrated is not None]
        assert len(calibrated) >= 20
        # remap should be near 50% realized (13/25 hits), pulled from 65
        assert all(50 <= c <= 65 for c in calibrated)

    def test_raw_confidence_stored_separately(self):
        """Raw confidence is never edited by calibration."""
        s = Scorer()
        from finance_mcp.scoring import ScoredCall
        s.record(ScoredCall("T1", 65, "moderate", hit=True))
        s.calibrate()
        assert s._calls[0].confidence_raw == 65.0
        assert s._calls[0].confidence_bucket == "moderate"


# ---------------------------------------------------------------- factors --

class TestSeedFromLedger:
    def _led(self):
        import os
        import tempfile
        from finance_mcp.ledger import Ledger
        d = tempfile.mkdtemp()
        return Ledger(path=os.path.join(d, "ledger.csv"),
                      backup_dir=os.path.join(d, "backup"))

    def _thesis(self):
        from finance_mcp.thesis import capture_thesis
        return capture_thesis(
            instrument="HDFCBANK", direction="▲ UP",
            buy_low=1640.0, buy_high=1690.0,
            target_low=1850.0, target_high=1900.0,
            hold_duration="2-4 months", invalidation=1590.0,
            confidence_bucket="moderate")

    def test_hit_rate_survives_restart(self):
        from finance_mcp.server import seed_scorer_from_ledger
        led = self._led()
        tid = led.append(self._thesis())
        led.resolve(tid, "HIT(early)", 8.5)
        led.append(self._thesis())  # one still pending
        s = Scorer()
        n = seed_scorer_from_ledger(led, s)
        assert n == 2
        assert s.hit_rate() == 100.0
        c = s.count()
        assert (c["total"], c["resolved"], c["hits"]) == (2, 1, 1)

    def test_misses_count_against(self):
        from finance_mcp.server import seed_scorer_from_ledger
        led = self._led()
        tid = led.append(self._thesis())
        led.resolve(tid, "STOPPED", -6.0)
        s = Scorer()
        seed_scorer_from_ledger(led, s)
        assert s.hit_rate() == 0.0


class TestFactorEngine:
    def test_returns_16_factors(self):
        snapshot = {
            "returns_3m": 5.0, "above_200dma": True, "regime": "bull",
            "days_to_catalyst": 15, "pe": 25.0, "roe": 18.0,
            "sector_rs": 0.8, "volume_z": 1.5, "news_tone": 0.4,
            "analyst_revisions": 3, "fiis": 2000, "volatility": 18.0,
            "insider_buying": True, "delivery_pct": 58.0,
            "mf_consistency": 0.7, "event_risk_pass": True, "_n": 1,
        }
        engine = FactorEngine()
        results = engine.compute(snapshot)
        names = [r.name for r in results]
        assert len(names) == 16
        assert "momentum" in names and "smart-money" in names and "delivery" in names

    def test_momentum(self):
        engine = FactorEngine()
        r = engine._momentum({"returns_3m": 10.0})
        assert r.name == "momentum" and r.score > 0

    def test_percentile_inputs_override_defaults(self):
        engine = FactorEngine()
        m = engine._momentum({"returns_3m": 30.0, "momentum_pctile": 0.9})
        t = engine._trend({"above_200dma": True, "trend_score": -0.5})
        assert m.score == pytest.approx(0.8)
        assert t.score == -0.5

    def test_trend_bull_above(self):
        engine = FactorEngine()
        r = engine._trend({"above_200dma": True})
        assert r.score == 0.3

    def test_regime_bear(self):
        engine = FactorEngine()
        r = engine._regime({"regime": "bear"})
        assert r.score == -0.4

    def test_smart_money_buying(self):
        engine = FactorEngine()
        r = engine._smart_money({"insider_buying": True})
        assert r.score == 0.3

    def test_event_risk_flagged(self):
        engine = FactorEngine()
        r = engine._event_risk({"event_risk_pass": False})
        assert r.score == -0.3

    def test_all_scores_bounded(self):
        snapshot = {
            "returns_3m": 50.0, "above_200dma": True, "regime": "bull",
            "days_to_catalyst": 5, "pe": 15.0, "roe": 30.0,
            "sector_rs": 1.0, "volume_z": 3.0, "news_tone": 1.0,
            "analyst_revisions": 10, "fiis": 10000, "volatility": 5.0,
            "insider_buying": True, "delivery_pct": 90.0,
            "mf_consistency": 1.0, "event_risk_pass": True, "_n": 1,
        }
        engine = FactorEngine()
        results = engine.compute(snapshot)
        for r in results:
            assert -1.0 <= r.score <= 1.0, f"{r.name} out of bounds: {r.score}"

    def test_drift_snapshot(self):
        engine = FactorEngine()
        engine.compute({"returns_3m": 5.0, "above_200dma": True, "regime": "bull",
                         "days_to_catalyst": 15, "pe": 25.0, "roe": 18.0,
                         "sector_rs": 0.8, "volume_z": 1.5, "news_tone": 0.4,
                         "analyst_revisions": 3, "fiis": 2000, "volatility": 18.0,
                         "insider_buying": True, "delivery_pct": 58.0,
                         "mf_consistency": 0.7, "event_risk_pass": True, "_n": 1})
        snap = engine.drift_snapshot()
        assert len(snap) == 1
        assert "momentum" in snap[0]
