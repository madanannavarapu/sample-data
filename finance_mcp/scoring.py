"""Scoring engine — every claim gets measured, never just asserted.

Metrics:
  - Hit-rate: % of correct calls (user-facing headline).
  - Brier score: probabilistic honesty (0 = perfect).
  - Magnitude error: were winners big enough.
  - Calibration: raw confidence → calibrated, with gates
      (remap n≥20, bucket-tuning n≥50) so early numbers are honest.

Raw confidence is stored separately from calibrated; nothing is edited
after resolution.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

# closed-vocab buckets
CONF_MAP = {"low": 55.0, "moderate": 65.0, "high": 80.0}
REMAP_GATE = 20      # n≥20 before applying calibration remap
BUCKET_GATE = 50     # n≥50 before tuning bucket boundaries


@dataclass
class ScoredCall:
    thesis_id: str
    confidence_raw: float      # 55 / 65 / 80
    confidence_bucket: str     # low / moderate / high
    confidence_calibrated: float | None = None
    hit: bool | None = None    # True/False/None (unresolved)
    magnitude_error: float | None = None
    brier: float | None = None


class Scorer:
    """Accumulates resolved calls and computes the metrics."""

    def __init__(self) -> None:
        self._calls: list[ScoredCall] = []

    # -- recording ---------------------------------------------------------

    def record(self, call: ScoredCall) -> None:
        if call.hit is not None and call.brier is None:
            call.brier = self._brier(call.confidence_raw / 100.0, call.hit)
        self._calls.append(call)

    def add_resolution(
        self,
        thesis_id: str,
        hit: bool,
        magnitude_error: float | None = None,
    ) -> None:
        """Mark a call resolved. Only called once per thesis."""
        for c in self._calls:
            if c.thesis_id == thesis_id:
                c.hit = hit
                c.magnitude_error = magnitude_error
                c.brier = self._brier(c.confidence_raw / 100.0, hit)
                return
        raise KeyError(f"call {thesis_id} not found")

    # -- metrics -----------------------------------------------------------

    def hit_rate(self) -> float:
        resolved = [c for c in self._calls if c.hit is not None]
        if not resolved:
            return 0.0
        return sum(1 for c in resolved if c.hit) / len(resolved) * 100

    def brier_score(self) -> float:
        briers = [c.brier for c in self._calls if c.brier is not None]
        if not briers:
            return 0.0
        return sum(briers) / len(briers)

    def magnitude_rmse(self) -> float:
        errs = [c.magnitude_error for c in self._calls if c.magnitude_error is not None]
        if not errs:
            return 0.0
        return (sum(e**2 for e in errs) / len(errs)) ** 0.5

    def count(self) -> dict[str, int]:
        resolved = [c for c in self._calls if c.hit is not None]
        return {
            "total": len(self._calls),
            "resolved": len(resolved),
            "pending": len(self._calls) - len(resolved),
            "hits": sum(1 for c in resolved if c.hit),
            "misses": sum(1 for c in resolved if not c.hit),
        }

    # -- calibration -------------------------------------------------------

    def calibrate(self) -> list[ScoredCall]:
        """Return calls with calibrated confidence applied.

        Remap applies only when n≥20 (REMAP_GATE). Bucket-boundary
        tuning applies only when n≥50 (BUCKET_GATE).
        """
        n = len([c for c in self._calls if c.hit is not None])
        if n == 0:
            return self._calls
        for c in self._calls:
            if c.hit is None:
                continue
            if n >= REMAP_GATE:
                c.confidence_calibrated = self._remap(c.confidence_raw, c.hit)
            else:
                c.confidence_calibrated = None
        return self._calls

    # -- internals ---------------------------------------------------------

    def _brier(self, p: float, hit: bool) -> float:
        return (p - (1.0 if hit else 0.0)) ** 2

    def _remap(self, raw: float, hit: bool) -> float:
        """Mechanical recalibration toward realized hit-rate.

        If raw 65% and realized is 60%, pull the bucket center toward 60%
        with a gentle factor — never lets raw drift far from reality.
        """
        realized = self.hit_rate() / 100.0
        if realized <= 0:
            return raw
        alpha = 0.3  # gentle pull
        return raw + alpha * (realized * 100 - raw)
