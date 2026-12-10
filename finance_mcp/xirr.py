"""XIRR — annualized return for irregular cashflows (bisection, stdlib).

Flows: list of (date_iso, amount). Invested amounts negative, redemptions
positive. Raises ValueError when no sign change exists (no solution).
"""

from __future__ import annotations

import datetime as _dt


def _npv(flows: list[tuple[str, float]], rate: float) -> float:
    d0 = _dt.date.fromisoformat(flows[0][0])
    total = 0.0
    for day, amt in flows:
        yrs = (_dt.date.fromisoformat(day) - d0).days / 365.0
        total += amt / ((1.0 + rate) ** yrs)
    return total


def xirr(flows: list[tuple[str, float]]) -> float:
    """Annualized rate as a decimal (0.12 = 12%). Bisection, 100 iters."""
    if len(flows) < 2:
        raise ValueError("need at least two flows")
    amts = [a for _, a in flows]
    if not (any(a < 0 for a in amts) and any(a > 0 for a in amts)):
        raise ValueError("need both outflow and inflow")
    flows = sorted(flows, key=lambda f: f[0])
    lo, hi = -0.9999, 10.0
    flo, fhi = _npv(flows, lo), _npv(flows, hi)
    if flo * fhi > 0:
        raise ValueError("no solution in range")
    for _ in range(100):
        mid = (lo + hi) / 2
        if _npv(flows, mid) * flo <= 0:
            hi = mid
        else:
            lo, flo = mid, _npv(flows, mid)
    return round((lo + hi) / 2, 4)
