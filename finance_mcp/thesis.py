"""Thesis capture with the full trade-plan fields.

Every thesis carries: direction + horizon + current price + entry zone +
target range + hold duration + invalidation (SELL rule) + expected
down% + risk:reward + position size + confidence + drivers + evidence
+ event note. Fields marked computed are derived automatically; the
rest are user calls.
"""

from __future__ import annotations

from dataclasses import dataclass, asdict, field

from finance_mcp.ledger import Thesis


def capture_thesis(
    instrument: str,
    direction: str,
    buy_low: float,
    buy_high: float,
    target_low: float,
    target_high: float,
    hold_duration: str,
    invalidation: float,
    confidence_bucket: str,
    drivers: str = "",
    evidence: str = "",
    event_note: str = "",
    current_price: float | None = None,
    confidence_raw: float | None = None,
    source: str = "session",
) -> Thesis:
    """Build a Thesis from the capture form.

    Computed fields:
      - expected_down_pct = (entry_mid → invalidation)
      - risk_reward = target_mid gain vs invalidation loss
      - position_size = risk 1.5% of capital (stored as a policy value)
      - confidence_raw = closed-vocab numeric (low→55, moderate→65, high→80)
    """
    if confidence_bucket not in ("low", "moderate", "high"):
        raise ValueError(f"confidence '{confidence_bucket}' — use low|moderate|high")
    if direction not in ("▲ UP", "▼ DOWN"):
        raise ValueError("direction must be ▲ UP or ▼ DOWN")
    if invalidation >= buy_low:
        raise ValueError("invalidation must be below the buy zone")

    raw_map = {"low": 55.0, "moderate": 65.0, "high": 80.0}
    confidence_raw = confidence_raw or raw_map[confidence_bucket]
    entry_mid = (buy_low + buy_high) / 2
    target_mid = (target_low + target_high) / 2

    expected_down_pct = round((invalidation - entry_mid) / entry_mid * 100, 2)
    target_gain_pct = round((target_mid - entry_mid) / entry_mid * 100, 2)
    risk_reward = round(abs(target_gain_pct / expected_down_pct), 2) if expected_down_pct else 0.0
    position_size = 1.5  # policy: risk capped at 1.5% of capital

    current_price = current_price or entry_mid

    return Thesis(
        instrument=instrument,
        direction=direction,
        horizon=hold_duration,
        current_price=round(current_price, 2),
        buy_low=round(buy_low, 2),
        buy_high=round(buy_high, 2),
        target_low=round(target_low, 2),
        target_high=round(target_high, 2),
        hold_duration=hold_duration,
        invalidation=round(invalidation, 2),
        expected_down_pct=expected_down_pct,
        risk_reward=risk_reward,
        position_size=position_size,
        confidence_raw=confidence_raw,
        confidence_bucket=confidence_bucket,
        drivers=drivers,
        evidence=evidence,
        event_note=event_note,
        source=source,
    )
