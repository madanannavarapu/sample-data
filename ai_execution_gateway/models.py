"""Models for the unified AI execution gateway.

All models are domain-neutral. No astrology, GRC, or domain-specific fields.
"""

import uuid
from dataclasses import dataclass, field
from typing import Any, Optional


class CorrelationID(str):
    """A correlation ID for tracking requests across downstream services."""

    @staticmethod
    def generate() -> "CorrelationID":
        return CorrelationID(uuid.uuid4().hex)

    @staticmethod
    def from_string(value: str) -> "CorrelationID":
        return CorrelationID(value)


@dataclass
class ExecuteRequest:
    """Request for Laya-only execution."""
    task_description: str
    correlation_id: Optional[str] = None

    def to_correlation_id(self) -> CorrelationID:
        if self.correlation_id:
            return CorrelationID.from_string(self.correlation_id)
        return CorrelationID.generate()


@dataclass
class ExecuteResponse:
    """Response from Laya-only execution."""
    correlation_id: str
    operation: str
    status: str
    laya_result: Optional[dict] = None
    trace: dict = field(default_factory=dict)
    error: Optional[str] = None


@dataclass
class GovernedExecuteRequest:
    """Request for Laya + Jev governed execution."""
    task_description: str
    correlation_id: Optional[str] = None
    coder_policy: str = "FREE-FIRST"

    def to_correlation_id(self) -> CorrelationID:
        if self.correlation_id:
            return CorrelationID.from_string(self.correlation_id)
        return CorrelationID.generate()


@dataclass
class GovernedExecuteResponse:
    """Response from governed execution (Laya + Jev)."""
    correlation_id: str
    operation: str
    status: str
    laya_result: Optional[dict] = None
    jev_result: Optional[dict] = None
    trace: dict = field(default_factory=dict)
    error: Optional[str] = None


@dataclass
class HealthCheck:
    """Health check result for a single dependency."""
    status: str  # healthy | unhealthy
    response_time_ms: Optional[float] = None


@dataclass
class HealthResponse:
    """Overall gateway health response."""
    status: str  # healthy | degraded | unhealthy
    dependencies: dict  # laya: HealthCheck, jev: HealthCheck
    correlation_id: Optional[str] = None


@dataclass
class UnifiedResponse:
    """Generic unified gateway response envelope."""
    correlation_id: str
    operation: str
    overall_status: str
    laya_result: Optional[dict] = None
    jev_result: Optional[dict] = None
    trace: dict = field(default_factory=dict)
    error: Optional[str] = None


@dataclass
class TraceEntry:
    """Single entry in the execution trace."""
    service: str
    operation: str
    status: str
    duration_ms: Optional[float] = None
    timestamp: Optional[str] = None
    error: Optional[str] = None


@dataclass
class ExecutionTrace:
    """Lightweight in-memory execution trace."""
    correlation_id: str
    operation: str
    entries: list = field(default_factory=list)
    start_time: Optional[float] = None
    end_time: Optional[float] = None

    def add_entry(self, service: str, operation: str, status: str, duration_ms: Optional[float] = None, error: Optional[str] = None):
        self.entries.append(TraceEntry(
            service=service,
            operation=operation,
            status=status,
            duration_ms=duration_ms,
            error=error,
        ))

    def to_dict(self) -> dict:
        return {
            "correlation_id": self.correlation_id,
            "operation": self.operation,
            "entries": [e.__dict__ for e in self.entries],
        }
