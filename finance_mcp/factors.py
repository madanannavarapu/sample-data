"""Core factor computations for Indian equity + MF predictions.

Factors are candidates — each must pass ablation (remove it, check if
hit-rate drops) before it keeps weight. Drift detection downweights
factors that stop working.

v1 active factors (16): momentum, trend, regime, catalyst, valuation,
quality, sector-rs, volume, news-tone, analyst-revisions, global-cues,
volatility, smart-money, delivery%, mf-rolling, event-risk.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class FactorResult:
    name: str
    score: float  # -1..+1 (bearish..bullish)
    source: str = "computed"
    n: int = 0      # how many predictions this factor touched
    hit_rate: float | None = None  # set after ablation


class FactorEngine:
    """Computes factor scores for a given instrument snapshot."""

    def __init__(self) -> None:
        self.results: list[FactorResult] = []
        self._history: list[dict[str, Any]] = []  # for drift tracking

    def compute(self, snapshot: dict[str, Any]) -> list[FactorResult]:
        """Return all active factor results for *snapshot*."""
        self.results = [
            self._momentum(snapshot),
            self._trend(snapshot),
            self._regime(snapshot),
            self._catalyst(snapshot),
            self._valuation(snapshot),
            self._quality(snapshot),
            self._sector_rs(snapshot),
            self._volume(snapshot),
            self._news_tone(snapshot),
            self._analyst_revisions(snapshot),
            self._global_cues(snapshot),
            self._volatility(snapshot),
            self._smart_money(snapshot),
            self._delivery(snapshot),
            self._mf_rolling(snapshot),
            self._event_risk(snapshot),
        ]
        self._history.append({r.name: r.score for r in self.results})
        return self.results

    # -- factor definitions ------------------------------------------------

    def _sign(self, val: float) -> float:
        if val > 0: return 1.0
        if val < 0: return -1.0
        return 0.0

    def _momentum(self, s: dict) -> FactorResult:
        # Cross-sectional percentile keeps momentum from saturating when
        # every candidate comes off the same momentum-ranked sweep.
        if "momentum_pctile" in s:
            p = max(0.0, min(1.0, float(s["momentum_pctile"])))
            return FactorResult("momentum", round(2 * p - 1, 3),
                                n=s.get("_n", 0))
        ret = s.get("returns_3m", 0.0)
        return FactorResult("momentum", self._sign(ret) * min(abs(ret) / 20, 1.0),
                            n=s.get("_n", 0))

    def _trend(self, s: dict) -> FactorResult:
        if "trend_score" in s:
            v = float(s["trend_score"])
            return FactorResult("trend", max(-1.0, min(1.0, v)),
                                n=s.get("_n", 0))
        above = s.get("above_200dma", True)
        return FactorResult("trend", 0.3 if above else -0.3, n=s.get("_n", 0))

    def _regime(self, s: dict) -> FactorResult:
        regime = s.get("regime", "bull")
        return FactorResult("regime", {"bull": 0.4, "neutral": 0.0, "bear": -0.4}.get(regime, 0.0), n=s.get("_n", 0))

    def _catalyst(self, s: dict) -> FactorResult:
        days = s.get("days_to_catalyst", 999)
        if days == 999:
            return FactorResult("catalyst", 0.0, n=s.get("_n", 0))
        return FactorResult("catalyst", 0.5 if days <= 30 else 0.2, n=s.get("_n", 0))

    def _valuation(self, s: dict) -> FactorResult:
        pe = s.get("pe", 0.0)
        pe_score = -0.3 if pe > 30 else (0.2 if pe < 20 else 0.0)
        return FactorResult("valuation", pe_score, n=s.get("_n", 0))

    def _quality(self, s: dict) -> FactorResult:
        roe = s.get("roe", 0.0)
        return FactorResult("quality", min(roe / 25, 1.0) * 0.3, n=s.get("_n", 0))

    def _sector_rs(self, s: dict) -> FactorResult:
        rs = s.get("sector_rs", 0.0)
        return FactorResult("sector_rs", max(-1, min(1, rs)) * 0.3, n=s.get("_n", 0))

    def _volume(self, s: dict) -> FactorResult:
        z = s.get("volume_z", 0.0)
        return FactorResult("volume", max(-1, min(1, z)) * 0.3, n=s.get("_n", 0))

    def _news_tone(self, s: dict) -> FactorResult:
        tone = s.get("news_tone", 0.0)  # -1..+1
        return FactorResult("news-tone", tone * 0.3, n=s.get("_n", 0))

    def _analyst_revisions(self, s: dict) -> FactorResult:
        rev = s.get("analyst_revisions", 0)
        return FactorResult("analyst-revisions", max(-1, min(1, rev / 5)) * 0.3, n=s.get("_n", 0))

    def _global_cues(self, s: dict) -> FactorResult:
        fiis = s.get("fiis", 0)
        return FactorResult("global-cues", max(-1, min(1, fiis / 5000)) * 0.2, n=s.get("_n", 0))

    def _volatility(self, s: dict) -> FactorResult:
        vol = s.get("volatility", 0.0)
        return FactorResult("volatility", -min(vol / 30, 1.0) * 0.2, n=s.get("_n", 0))

    def _smart_money(self, s: dict) -> FactorResult:
        buying = s.get("insider_buying", False)
        return FactorResult("smart-money", 0.3 if buying else 0.0, n=s.get("_n", 0))

    def _delivery(self, s: dict) -> FactorResult:
        dl = s.get("delivery_pct", 0.0)
        return FactorResult("delivery", max(-1, min(1, (dl - 50) / 25)) * 0.3, n=s.get("_n", 0))

    def _mf_rolling(self, s: dict) -> FactorResult:
        consistency = s.get("mf_consistency", 0.5)
        return FactorResult("mf-rolling", (consistency - 0.5) * 0.6, n=s.get("_n", 0))

    def _event_risk(self, s: dict) -> FactorResult:
        gate = not s.get("event_risk_pass", True)
        return FactorResult("event-risk", -0.3 if gate else 0.0, n=s.get("_n", 0))

    # -- drift -------------------------------------------------------------

    def drift_snapshot(self) -> list[dict[str, Any]]:
        return list(self._history)
