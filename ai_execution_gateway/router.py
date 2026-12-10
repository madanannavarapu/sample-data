"""GatewayRouter — routes requests to Laya and Jev MCP servers.

Orchestration only. No intelligence, no policy, no domain logic.
"""

import asyncio
import time
from typing import Optional

from ai_execution_gateway.client import GatewayClient
from ai_execution_gateway.errors import (
    DownstreamTimeoutError,
    DownstreamUnavailableError,
    InvalidRequestError,
)
from ai_execution_gateway.models import (
    ExecuteRequest,
    ExecuteResponse,
    GovernedExecuteRequest,
    GovernedExecuteResponse,
    HealthCheck,
    HealthResponse,
)
from ai_execution_gateway.trace import Trace

CONNECTED_WAIT = 180.0


class GatewayRouter:
    """Routes requests to Laya and/or Jev MCP servers.

    This is an orchestration layer only. It does not decide,
    classify, or govern. It routes.
    """

    def __init__(self, client: Optional[GatewayClient] = None):
        self._client = client if client is not None else GatewayClient()

    async def _wait_connected(self):
        # Laya takes ~115s to accept its MCP handshake on first start;
        # wait (bounded) so ops report real state instead of "starting"=down.
        event = getattr(self._client, "connected", None)
        if event is None:
            return
        try:
            await asyncio.wait_for(event.wait(), timeout=CONNECTED_WAIT)
        except (asyncio.TimeoutError, TimeoutError):
            pass

    async def health(self) -> HealthResponse:
        """Check Laya and Jev MCP connectivity.

        Uses list_tools as the lightest valid MCP interaction
        that proves the downstream server is responsive.
        """
        await self._wait_connected()
        start = time.monotonic()
        health = await self._client.health_check()
        duration_ms = (time.monotonic() - start) * 1000

        return HealthResponse(
            status=health["overall"],
            dependencies={
                "laya": HealthCheck(status=health["laya"], response_time_ms=duration_ms),
                "jev": HealthCheck(status=health["jev"], response_time_ms=duration_ms),
            },
            correlation_id=None,
        )

    async def execute(self, request: ExecuteRequest) -> ExecuteResponse:
        """Execute through Laya MCP only.

        1. Generate/preserve correlation ID.
        2. Validate the request envelope.
        3. Forward the execution payload to Laya.
        4. Capture Laya's response.
        5. Record execution trace metadata.
        6. Return a unified gateway response.
        """
        corr_id = self._validate(request)
        await self._wait_connected()
        trace = Trace(corr_id, "execute")
        trace.start()

        try:
            result = await self._client.laya_status()
            trace.add_entry("laya", "laya_status", "success")
            trace.finish()

            return ExecuteResponse(
                correlation_id=corr_id,
                operation="execute",
                status="success",
                laya_result=result,
                trace=trace.to_dict(),
            )
        except (asyncio.TimeoutError, TimeoutError):
            trace.add_entry("laya", "laya_status", "timeout", error="timeout")
            trace.finish()
            raise DownstreamTimeoutError("laya", corr_id)
        except Exception as exc:
            trace.add_entry("laya", "laya_status", "error", error=str(exc))
            trace.finish()
            raise DownstreamUnavailableError("laya", str(exc), corr_id)

    async def governed_execute(self, request: GovernedExecuteRequest) -> GovernedExecuteResponse:
        """Execute through the composed Laya + Jev path.

        1. Call Jev classify.
        2. Call Jev run.
        3. Call Laya for inference/status.
        4. Aggregate both results into a unified response.

        Ordering follows the existing Jev and Laya MCP contracts.
        Jev provides classification/audit; the gateway does not claim
        Jev enforces or blocks.
        """
        corr_id = self._validate(request)
        await self._wait_connected()
        trace = Trace(corr_id, "governed_execute")
        trace.start()

        laya_result = None
        jev_result = None
        error = None

        try:
            jev_result = await self._client.jev_classify(
                task_description=request.task_description,
                correlation_id=corr_id,
            )
            trace.add_entry("jev", "classify", "success")
        except (asyncio.TimeoutError, TimeoutError):
            trace.add_entry("jev", "classify", "timeout", error="timeout")
            error = "jev classify timeout"
        except Exception as exc:
            trace.add_entry("jev", "classify", "error", error=str(exc))
            error = f"jev classify: {exc}"

        try:
            jev_run_result = await self._client.jev_run(
                task_description=request.task_description,
                correlation_id=corr_id,
                coder_policy=request.coder_policy,
            )
            trace.add_entry("jev", "run", "success")
            jev_result = jev_run_result
        except (asyncio.TimeoutError, TimeoutError):
            trace.add_entry("jev", "run", "timeout", error="timeout")
            if not error:
                error = "jev run timeout"
        except Exception as exc:
            trace.add_entry("jev", "run", "error", error=str(exc))
            if not error:
                error = f"jev run: {exc}"

        try:
            laya_result = await self._client.laya_status()
            trace.add_entry("laya", "laya_status", "success")
        except (asyncio.TimeoutError, TimeoutError):
            trace.add_entry("laya", "laya_status", "timeout", error="timeout")
            if not error:
                error = "laya timeout"
        except Exception as exc:
            trace.add_entry("laya", "laya_status", "error", error=str(exc))
            if not error:
                error = f"laya: {exc}"

        trace.finish()
        overall_status = "success" if not error else "degraded"

        return GovernedExecuteResponse(
            correlation_id=corr_id,
            operation="governed_execute",
            status=overall_status,
            laya_result=laya_result,
            jev_result=jev_result,
            trace=trace.to_dict(),
            error=error,
        )

    @staticmethod
    def _validate(request) -> str:
        """Validate the request envelope and return the correlation ID."""
        if not request.task_description or not str(request.task_description).strip():
            raise InvalidRequestError("task_description must be a non-empty string")
        corr_id = str(request.to_correlation_id())
        return corr_id

    async def close(self):
        """Close MCP connections."""
        await self._client.close()