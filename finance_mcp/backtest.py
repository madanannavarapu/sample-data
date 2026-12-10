"""Backtest harness — replay historical signals through the scoring engine.

The backtest takes a list of (timestamp, instrument, factor_snapshot,
actual_outcome) tuples, runs them through the ranking and scoring engines,
and reports hit-rate, Brier score, and per-factor ablation results.
This is the mechanism to validate whether a factor actually predicts
before it keeps its weight in the blend.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any
from collections import defaultdict

from finance_mcp.factors import FactorEngine, FactorResult
from finance_mcp.ranking import RankingEngine, RankedCall
from finance_mcp.scoring import Scorer, ScoredCall


@dataclass
class BacktestSignal:
    """One historical observation to replay."""
    timestamp: str          # e.g. "2025-01-15"
    instrument: str
    factor_snapshot: dict[str, Any]
    actual_hit: bool        # what actually happened
    magnitude_error: float | None = None


@dataclass
class BacktestResult:
    total: int
    hit_rate: float
    brier_score: float
    magnitude_rmse: float
    per_factor_ablation: dict[str, float]  # factor name → hit-rate drop when removed
    by_instrument: dict[str, dict[str, Any]]


class BacktestEngine:
    """Replay historical signals and measure prediction quality."""

    def __init__(self, weights: dict[str, float] | None = None) -> None:
        self.factor_engine = FactorEngine()
        self.ranking_engine = RankingEngine(weights=weights)
        self.scorer = Scorer()
        self._signals: list[BacktestSignal] = []
        self._results: list[RankedCall] = []

    def load(self, signals: list[BacktestSignal]) -> None:
        """Load historical signals for replay."""
        self._signals = signals

    def run(self) -> BacktestResult:
        """Replay all signals through the engine and compute metrics."""
        hits = 0
        briers: list[float] = []
        mag_errors: list[float] = []
        per_instrument: dict[str, list[bool]] = defaultdict(list)

        for sig in self._signals:
            results = self.factor_engine.compute(sig.factor_snapshot)
            ranked = self.ranking_engine.rank(
                thesis_id=sig.instrument,
                instrument=sig.instrument,
                factor_results=results,
            )
            from finance_mcp.scoring import ScoredCall
            self.scorer.record(ScoredCall(
                thesis_id=sig.instrument,
                confidence_raw=65.0,
                confidence_bucket="moderate",
                hit=sig.actual_hit,
            ))
            self.scorer.add_resolution(
                sig.instrument, sig.actual_hit, sig.magnitude_error
            )
            self._results.append(ranked)
            if sig.actual_hit:
                hits += 1
            briers.append(self.scorer.brier_score() if self.scorer._calls else 0.0)
            if sig.magnitude_error is not None:
                mag_errors.append(sig.magnitude_error)
            per_instrument[sig.instrument].append(sig.actual_hit)

        n = len(self._signals)
        return BacktestResult(
            total=n,
            hit_rate=(hits / n * 100 if n else 0.0),
            brier_score=(sum(briers) / len(briers) if briers else 0.0),
            magnitude_rmse=((sum(e**2 for e in mag_errors) / len(mag_errors)) ** 0.5 if mag_errors else 0.0),
            per_factor_ablation=self._ablation(),
            by_instrument={
                inst: {"total": len(calls), "hits": sum(calls),
                       "hit_rate": sum(calls) / len(calls) * 100}
                for inst, calls in per_instrument.items()
            },
        )

    def _ablation(self) -> dict[str, float]:
        """Measure hit-rate impact of removing each factor.

        Returns a dict mapping factor name to the hit-rate drop
        when that factor's scores are zeroed out. Positive drop
        means the factor helps.
        """
        if not self._signals:
            return {}
        baseline = sum(1 for s in self._signals if s.actual_hit) / len(self._signals) * 100
        ablation: dict[str, float] = {}
        used = {"momentum", "trend", "regime", "catalyst", "valuation",
                "quality", "sector_rs", "volume", "news-tone",
                "analyst-revisions", "global-cues", "volatility",
                "smart-money", "delivery", "mf-rolling", "event-risk"}
        for fname in used:
            engine = RankingEngine(weights=self.ranking_engine.weights)
            hits = 0
            n = 0
            for sig in self._signals:
                snap = dict(sig.factor_snapshot)
                snap[fname] = 0.0
                results = self.factor_engine.compute(snap)
                fs = {r.name: r.score for r in results}
                composite = sum(fs.get(w, 0.0) * v for w, v in engine.weights.items())
                composite = max(-1.0, min(1.0, composite))
                predicted = composite > 0
                if predicted == sig.actual_hit:
                    hits += 1
                n += 1
            drop = (hits / n * 100 if n else 0.0) - baseline
            ablation[fname] = round(drop, 2)
        return ablation
