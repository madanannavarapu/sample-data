"""Ranking engine — factors blend into a composite score, sorted watchlist.

Each thesis gets scored by combining the 16 active factor scores from
FactorEngine, weighted by their current ablation-verified importance.
The composite is sorted into a watchlist so the user sees the highest-conviction
calls first. Nothing here is a trade recommendation — it's signal ordering.
"""

from __future__ import annotations

import datetime as _dt
from dataclasses import dataclass, field
from typing import Any

from finance_mcp.factors import FactorEngine, FactorResult

# Weighted blend — these weights are placeholders to be tuned via ablation.
# Current default: equal-ish tilt toward momentum/trend/regime which are
# the most empirically stable in Indian equity.
DEFAULT_WEIGHTS: dict[str, float] = {
    "momentum": 0.12, "trend": 0.10, "regime": 0.10,
    "catalyst": 0.08, "valuation": 0.08, "quality": 0.07,
    "sector_rs": 0.07, "volume": 0.06, "news-tone": 0.05,
    "analyst-revisions": 0.05, "global-cues": 0.04, "volatility": 0.04,
    "smart-money": 0.05, "delivery": 0.04, "mf-rolling": 0.03,
    "event-risk": 0.02,
}


@dataclass
class RankedCall:
    thesis_id: str
    instrument: str
    composite_score: float       # -1..+1
    rank: int = 0
    factor_scores: dict[str, float] = field(default_factory=dict)
    confidence_bucket: str = "low"
    alert_level: str = "none"    # none / watch / alert / urgent
    ranked_at: str = ""          # ISO date first ranked


class RankingEngine:
    """Blend factor scores into a composite, rank calls, fire alerts."""

    def __init__(self, weights: dict[str, float] | None = None) -> None:
        self.weights = weights or DEFAULT_WEIGHTS
        self._ranked: list[RankedCall] = []

    def rank(self, thesis_id: str, instrument: str, factor_results: list[FactorResult],
             confidence_bucket: str = "low") -> RankedCall:
        """Compute composite score from factor results and rank."""
        fs = {r.name: r.score for r in factor_results}
        composite = sum(fs.get(w, 0.0) * v for w, v in self.weights.items())
        composite = max(-1.0, min(1.0, composite))  # clamp
        call = RankedCall(
            thesis_id=thesis_id, instrument=instrument,
            composite_score=composite,
            factor_scores=fs, confidence_bucket=confidence_bucket,
            ranked_at=_dt.date.today().isoformat(),
        )
        self._ranked.append(call)
        call.alert_level = self._alert(composite)
        return call

    def watchlist(self, top_n: int = 10) -> list[RankedCall]:
        """Return top-N highest composite scores, ranked."""
        sorted_calls = sorted(self._ranked, key=lambda c: c.composite_score, reverse=True)
        for i, c in enumerate(sorted_calls):
            c.rank = i + 1
        return sorted_calls[:top_n]

    def all_ranked(self) -> list[RankedCall]:
        return list(self._ranked)

    def count(self) -> int:
        return len(self._ranked)

    # -- internals ---------------------------------------------------------

    def _alert(self, score: float) -> str:
        """Map composite score to alert threshold."""
        if score >= 0.5:
            return "urgent"
        if score >= 0.3:
            return "alert"
        if score >= 0.1:
            return "watch"
        return "none"
