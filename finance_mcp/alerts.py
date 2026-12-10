"""Alert engine — threshold-based notifications with cooldown.

Alerts fire when a thesis composite score crosses a threshold.
Each alert has a cooldown to avoid spamming the user. Delivered
as structured dicts the MCP server can return to the client.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any
from enum import Enum


class AlertSeverity(str, Enum):
    WATCH = "watch"
    ALERT = "alert"
    URGENT = "urgent"


@dataclass
class Alert:
    thesis_id: str
    instrument: str
    severity: AlertSeverity
    score: float
    message: str
    fired_at: str = ""
    delivered: bool = False


class AlertEngine:
    """Fire and track alerts with cooldown to avoid spam."""

    def __init__(self, cooldown_minutes: int = 60) -> None:
        self.cooldown_minutes = cooldown_minutes
        self._alerts: list[Alert] = []
        self._last_fired: dict[str, float] = {}  # thesis_id -> timestamp

    def check(self, call: Any) -> list[Alert]:
        """Check if a ranked call should fire an alert. Returns new alerts."""
        new_alerts: list[Alert] = []
        severity = self._severity(call.alert_level)
        if severity is None:
            return new_alerts
        now = self._timestamp()
        last = self._last_fired.get(call.thesis_id, 0)
        if now - last < self.cooldown_minutes:
            return new_alerts  # still in cooldown
        alert = Alert(
            thesis_id=call.thesis_id,
            instrument=call.instrument,
            severity=severity,
            score=call.composite_score,
            message=f"{call.instrument} score {call.composite_score:+.2f} → {call.alert_level}",
            fired_at=now,
        )
        self._alerts.append(alert)
        self._last_fired[call.thesis_id] = now
        new_alerts.append(alert)
        return new_alerts

    def pending_alerts(self) -> list[Alert]:
        """Return undelivered alerts."""
        return [a for a in self._alerts if not a.delivered]

    def mark_delivered(self, thesis_id: str) -> int:
        """Mark all alerts for a thesis as delivered. Returns count."""
        count = sum(1 for a in self._alerts if a.thesis_id == thesis_id and not a.delivered)
        for a in self._alerts:
            if a.thesis_id == thesis_id:
                a.delivered = True
        return count

    def alert_summary(self) -> dict[str, Any]:
        """Summary of alert counts by severity."""
        pending = self.pending_alerts()
        return {
            "total": len(self._alerts),
            "pending": len(pending),
            "by_severity": {
                "watch": sum(1 for a in pending if a.severity == AlertSeverity.WATCH),
                "alert": sum(1 for a in pending if a.severity == AlertSeverity.ALERT),
                "urgent": sum(1 for a in pending if a.severity == AlertSeverity.URGENT),
            },
        }

    # -- internals ---------------------------------------------------------

    def _severity(self, level: str) -> AlertSeverity | None:
        mapping = {"watch": AlertSeverity.WATCH, "alert": AlertSeverity.ALERT, "urgent": AlertSeverity.URGENT}
        return mapping.get(level)

    def _timestamp(self) -> float:
        import time
        return time.time()
