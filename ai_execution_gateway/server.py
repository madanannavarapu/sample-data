"""ai_execution_gateway MCP server entry point.

Uses the official Python MCP SDK (mcp>=2,<3) with stdio transport.
Exposes three operations: health, execute, governed_execute.

Downstream connections (Laya and Jev MCP) are established once by a
background owner task spawned in the server lifespan, so the gateway
answers MCP initialize immediately regardless of how slow Laya starts.
Tool calls then reuse those connections.
"""

import asyncio
from contextlib import asynccontextmanager
from dataclasses import asdict

from mcp.server import MCPServer
from mcp.server.mcpserver.context import Context

from ai_execution_gateway.client import GatewayClient
from ai_execution_gateway.models import ExecuteRequest, GovernedExecuteRequest
from ai_execution_gateway.router import GatewayRouter


@asynccontextmanager
async def gateway_lifespan(server: MCPServer):
    # Downstream connect runs in a background owner task so this lifespan
    # returns instantly: Laya's MCP initialize takes ~115s (HF check +
    # model setup), which would otherwise stall our own initialize and
    # make opencode drop the server. Enter+exit both stay in the owner task
    # (anyio cancel-scope pairing).
    client = GatewayClient()
    stop = asyncio.Event()

    async def owner():
        await client.connect()
        await stop.wait()
        await client.close()

    task = asyncio.create_task(owner())
    router = GatewayRouter(client=client)
    try:
        yield router
    finally:
        stop.set()
        # asyncio.wait returns on timeout even if the task ignores cancel,
        # so a slow/hung Laya connect can never wedge gateway shutdown.
        _, pending = await asyncio.wait({task}, timeout=10)
        if pending:
            task.cancel()
            await asyncio.wait({task}, timeout=3)


mcp = MCPServer("ai-execution-gateway", lifespan=gateway_lifespan)


def _router(ctx: Context) -> GatewayRouter:
    return ctx.request_context.lifespan_context


@mcp.tool()
async def health(ctx: Context) -> dict:
    """Check Laya and Jev MCP connectivity. Returns independent dependency status."""
    return asdict(await _router(ctx).health())


@mcp.tool()
async def execute(ctx: Context, task_description: str, correlation_id: str = None) -> dict:
    """Route an execution request to Laya MCP only."""
    request = ExecuteRequest(task_description=task_description, correlation_id=correlation_id)
    return asdict(await _router(ctx).execute(request))


@mcp.tool()
async def governed_execute(ctx: Context, task_description: str, correlation_id: str = None, coder_policy: str = "FREE-FIRST") -> dict:
    """Execute through the composed Laya + Jev MCP path."""
    request = GovernedExecuteRequest(
        task_description=task_description,
        correlation_id=correlation_id,
        coder_policy=coder_policy,
    )
    return asdict(await _router(ctx).governed_execute(request))


def main():
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()