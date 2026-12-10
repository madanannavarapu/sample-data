"""ai_execution_gateway — Domain-agnostic orchestration layer.

Connects Laya MCP and Jev MCP through a single entry point.
Orchestration only. No intelligence, no policy, no domain logic.
"""

from ai_execution_gateway.client import GatewayClient
from ai_execution_gateway.models import (
    CorrelationID,
    ExecuteRequest,
    ExecuteResponse,
    GovernedExecuteRequest,
    GovernedExecuteResponse,
    HealthCheck,
    HealthResponse,
    UnifiedResponse,
)
from ai_execution_gateway.router import GatewayRouter
from ai_execution_gateway.trace import Trace
from ai_execution_gateway.errors import (
    GatewayError,
    DownstreamUnavailableError,
    DownstreamTimeoutError,
    InvalidRequestError,
    UnknownOperationError,
    ProtocolMismatchError,
)

__version__ = "1.0.0"
__phase__ = "1"
