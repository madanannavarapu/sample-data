"""Execution trace for the gateway.

Lightweight, in-memory, request-scoped tracing.
Observational only. No decision engine.
"""

import time
from typing import Optional

from ai_execution_gateway.models import ExecutionTrace as TraceModel


class Trace:
    """Lightweight execution trace."""

    def __init__(self, correlation_id: str, operation: str):
        self._trace = TraceModel(
            correlation_id=correlation_id,
            operation=operation,
        )
        self._start_time: Optional[float] = None

    def start(self):
        """Record the start time."""
        self._start_time = time.monotonic()
        self._trace.start_time = self._start_time

    def add_entry(self, service: str, operation: str, status: str, duration_ms: Optional[float] = None, error: Optional[str] = None):
        """Add a trace entry."""
        if duration_ms is None and self._start_time:
            duration_ms = (time.monotonic() - self._start_time) * 1000
        self._trace.add_entry(service, operation, status, duration_ms, error)

    def finish(self):
        """Record the end time."""
        self._trace.end_time = time.monotonic()

    def to_dict(self) -> dict:
        """Return the trace as a dict."""
        return self._trace.to_dict()

    @property
    def correlation_id(self) -> str:
        return self._trace.correlation_id

    @property
    def operation(self) -> str:
        return self._trace.operation

    @property
    def entries(self) -> list:
        return self._trace.entries
