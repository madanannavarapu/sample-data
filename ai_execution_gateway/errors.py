"""Error boundary for the unified AI execution gateway.

Preserves the distinction between gateway validation failures,
downstream Laya failures, downstream Jev failures, timeouts,
and protocol incompatibilities.
"""


class GatewayError(Exception):
    """Base gateway error."""
    def __init__(self, code: str, message: str, correlation_id: str = None):
        self.code = code
        self.message = message
        self.correlation_id = correlation_id
        super().__init__(message)


class InvalidRequestError(GatewayError):
    """Gateway validation failure."""
    def __init__(self, message: str, correlation_id: str = None):
        super().__init__("INVALID_REQUEST", message, correlation_id)


class DownstreamUnavailableError(GatewayError):
    """Laya or Jev server is unreachable."""
    def __init__(self, service: str, message: str, correlation_id: str = None):
        self.service = service
        super().__init__("DOWNSTREAM_UNAVAILABLE", f"{service}: {message}", correlation_id)


class DownstreamTimeoutError(GatewayError):
    """Laya or Jev server timed out."""
    def __init__(self, service: str, correlation_id: str = None):
        self.service = service
        super().__init__("DOWNSTREAM_TIMEOUT", f"{service} timed out", correlation_id)


class UnknownOperationError(GatewayError):
    """Unknown operation requested."""
    def __init__(self, operation: str, correlation_id: str = None):
        super().__init__("UNKNOWN_OPERATION", f"Unknown operation: {operation}", correlation_id)


class ProtocolMismatchError(GatewayError):
    """Protocol version mismatch."""
    def __init__(self, message: str, correlation_id: str = None):
        super().__init__("PROTOCOL_MISMATCH", message, correlation_id)
