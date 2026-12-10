"""Tests for finance_mcp backtest harness — M9.

Covers: replaying historical signals, hit-rate, Brier,
per-factor ablation, and per-instrument breakdown.
"""

from __future__ import annotations

import pytest

from finance_mcp.backtest import BacktestEngine, BacktestSignal


# Sample signals for testing
def _make_signals(n: int = 10) -> list[BacktestSignal]:
    """Create n signals: alternating hit/miss with varying factor snapshots."""
    signals = []
    for i in range(n):
        hit = i % 2 == 0  # alternating
        signals.append(BacktestSignal(
            timestamp=f"2025-01-{i+1:02d}",
            instrument=f"INST{i}",
            factor_snapshot={
                "returns_3m": 5.0 if hit else -5.0,
                "above_200dma": True,
                "regime": "bull" if hit else "bear",
                "days_to_catalyst": 15,
                "pe": 25.0,
                "roe": 18.0,
                "sector_rs": 0.8,
                "volume_z": 1.5,
                "news_tone": 0.4,
                "analyst_revisions": 3,
                "fiis": 2000,
                "volatility": 18.0,
                "insider_buying": True,
                "delivery_pct": 58.0,
                "mf_consistency": 0.7,
                "event_risk_pass": True,
                "_n": 1,
            },
            actual_hit=hit,
            magnitude_error=2.0,
        ))
    return signals


class TestBacktestEngine:
    def test_run_empty(self):
        engine = BacktestEngine()
        result = engine.run()
        assert result.total == 0
        assert result.hit_rate == 0.0

    def test_run_basic(self):
        engine = BacktestEngine()
        engine.load(_make_signals(4))
        result = engine.run()
        assert result.total == 4
        assert 0.0 <= result.hit_rate <= 100.0
        assert result.brier_score >= 0.0

    def test_perfect_hit_rate(self):
        """All signals hit → 100% hit rate."""
        engine = BacktestEngine()
        signals = [BacktestSignal(
            timestamp="2025-01-01", instrument="X",
            factor_snapshot={"returns_3m": 5.0, "above_200dma": True,
                             "regime": "bull", "days_to_catalyst": 15,
                             "pe": 25.0, "roe": 18.0, "sector_rs": 0.8,
                             "volume_z": 1.5, "news_tone": 0.4,
                             "analyst_revisions": 3, "fiis": 2000,
                             "volatility": 18.0, "insider_buying": True,
                             "delivery_pct": 58.0, "mf_consistency": 0.7,
                             "event_risk_pass": True, "_n": 1},
            actual_hit=True, magnitude_error=1.0)]
        engine.load(signals)
        result = engine.run()
        assert result.hit_rate == 100.0

    def test_zero_hit_rate(self):
        """No signals hit → 0% hit rate."""
        engine = BacktestEngine()
        signals = [BacktestSignal(
            timestamp="2025-01-01", instrument="X",
            factor_snapshot={"returns_3m": -5.0, "above_200dma": False,
                             "regime": "bear", "days_to_catalyst": 999,
                             "pe": 40.0, "roe": 5.0, "sector_rs": -0.5,
                             "volume_z": -1.5, "news_tone": -0.5,
                             "analyst_revisions": -3, "fiis": -2000,
                             "volatility": 35.0, "insider_buying": False,
                             "delivery_pct": 30.0, "mf_consistency": 0.2,
                             "event_risk_pass": False, "_n": 1},
            actual_hit=False, magnitude_error=1.0)]
        engine.load(signals)
        result = engine.run()
        assert result.hit_rate == 0.0

    def test_magnitude_rmse(self):
        engine = BacktestEngine()
        signals = [BacktestSignal(
            timestamp="2025-01-01", instrument="X",
            factor_snapshot={"returns_3m": 5.0, "above_200dma": True,
                             "regime": "bull", "days_to_catalyst": 15,
                             "pe": 25.0, "roe": 18.0, "sector_rs": 0.8,
                             "volume_z": 1.5, "news_tone": 0.4,
                             "analyst_revisions": 3, "fiis": 2000,
                             "volatility": 18.0, "insider_buying": True,
                             "delivery_pct": 58.0, "mf_consistency": 0.7,
                             "event_risk_pass": True, "_n": 1},
            actual_hit=True, magnitude_error=3.0)]
        engine.load(signals)
        result = engine.run()
        assert result.magnitude_rmse == 3.0

    def test_by_instrument(self):
        engine = BacktestEngine()
        signals = [BacktestSignal(
            timestamp="2025-01-01", instrument="HDFCBANK",
            factor_snapshot={"returns_3m": 5.0, "above_200dma": True,
                             "regime": "bull", "days_to_catalyst": 15,
                             "pe": 25.0, "roe": 18.0, "sector_rs": 0.8,
                             "volume_z": 1.5, "news_tone": 0.4,
                             "analyst_revisions": 3, "fiis": 2000,
                             "volatility": 18.0, "insider_buying": True,
                             "delivery_pct": 58.0, "mf_consistency": 0.7,
                             "event_risk_pass": True, "_n": 1},
            actual_hit=True, magnitude_error=1.0),
            BacktestSignal(
            timestamp="2025-01-02", instrument="RELIANCE",
            factor_snapshot={"returns_3m": -5.0, "above_200dma": False,
                             "regime": "bear", "days_to_catalyst": 999,
                             "pe": 40.0, "roe": 5.0, "sector_rs": -0.5,
                             "volume_z": -1.5, "news_tone": -0.5,
                             "analyst_revisions": -3, "fiis": -2000,
                             "volatility": 35.0, "insider_buying": False,
                             "delivery_pct": 30.0, "mf_consistency": 0.2,
                             "event_risk_pass": False, "_n": 1},
            actual_hit=False, magnitude_error=2.0)]
        engine.load(signals)
        result = engine.run()
        assert "HDFCBANK" in result.by_instrument
        assert "RELIANCE" in result.by_instrument
        assert result.by_instrument["HDFCBANK"]["hits"] == 1
        assert result.by_instrument["RELIANCE"]["hits"] == 0

    def test_ablation_present(self):
        """Ablation results should contain all factor names."""
        engine = BacktestEngine()
        signals = [BacktestSignal(
            timestamp="2025-01-01", instrument="X",
            factor_snapshot={"returns_3m": 5.0, "above_200dma": True,
                             "regime": "bull", "days_to_catalyst": 15,
                             "pe": 25.0, "roe": 18.0, "sector_rs": 0.8,
                             "volume_z": 1.5, "news_tone": 0.4,
                             "analyst_revisions": 3, "fiis": 2000,
                             "volatility": 18.0, "insider_buying": True,
                             "delivery_pct": 58.0, "mf_consistency": 0.7,
                             "event_risk_pass": True, "_n": 1},
            actual_hit=True, magnitude_error=1.0)]
        engine.load(signals)
        result = engine.run()
        assert "momentum" in result.per_factor_ablation
        assert "trend" in result.per_factor_ablation
        assert "regime" in result.per_factor_ablation

    def test_load_and_run(self):
        engine = BacktestEngine()
        signals = _make_signals(6)
        engine.load(signals)
        result = engine.run()
        assert result.total == 6
        assert result.hit_rate == 50.0  # alternating hit/miss

    def test_result_types(self):
        engine = BacktestEngine()
        signals = _make_signals(2)
        engine.load(signals)
        result = engine.run()
        assert isinstance(result.hit_rate, float)
        assert isinstance(result.brier_score, float)
        assert isinstance(result.per_factor_ablation, dict)
        assert isinstance(result.by_instrument, dict)
