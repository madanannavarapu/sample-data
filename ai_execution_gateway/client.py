"""GatewayClient — wraps MCP connections to Laya and Jev servers.

Uses the mcp SDK Client with StdioServerParameters to connect
to existing Laya MCP and Jev MCP servers as subprocesses.
"""

import asyncio
import json
import sys
from typing import Optional

from mcp import Client, StdioServerParameters

LAYA_COMMAND = sys.executable
LAYA_ARGS = ["-m", "laya.mcp.server"]
JEV_COMMAND = sys.executable
JEV_ARGS = ["-m", "jev_mcp_bridge"]

LAYA_TIMEOUT = 60.0
# Laya's initialize handshake takes ~115s cold (HF revision check); the
# Client-level read timeout must cover it or __aenter__ dies at 60s.
LAYA_HANDSHAKE_TIMEOUT = 180.0
JEV_TIMEOUT = 30.0


class GatewayClient:
    """Client that connects to both Laya MCP and Jev MCP servers.

    Each server is started as a subprocess via StdioServerParameters.
    The Client handles the MCP protocol over stdio transport.
    """

    def __init__(self):
        self.laya_params = StdioServerParameters(command=LAYA_COMMAND, args=LAYA_ARGS)
        self.jev_params = StdioServerParameters(command=JEV_COMMAND, args=JEV_ARGS)
        self._laya_client: Optional[Client] = None
        self._jev_client: Optional[Client] = None
        self.connected = asyncio.Event()

    def _laya(self) -> Client:
        """Return the connected Laya client. Never enters from a request scope.

        Entering/exiting mcp Clients must happen in exactly one task (the
        server-lifespan owner task); doing it here would entangle anyio
        cancel scopes. Raise until connect() has finished.
        """
        if self._laya_client is None:
            raise ConnectionError("laya MCP not connected yet")
        return self._laya_client

    def _jev(self) -> Client:
        """Return the connected Jev client. Never enters from a request scope."""
        if self._jev_client is None:
            raise ConnectionError("jev MCP not connected yet")
        return self._jev_client

    async def connect(self):
        """Establish both downstream connections (owner task only).

        Sequential plain awaits — no gather/wait_for — so every __aenter__
        runs in this same task that will later run the __aexit__ in close().
        Jev first (connects in ~3s) so it is usable while Laya starts (~115s).
        Failures leave that side unavailable (health reports it); logged to
        stderr so opencode's MCP log can show why, not just a silent None.
        """
        try:
            client = Client(self.jev_params, read_timeout_seconds=JEV_TIMEOUT)
            await client.__aenter__()
            self._jev_client = client
        except Exception as e:
            print("gateway: jev connect failed: %r" % (e,), file=sys.stderr, flush=True)
        try:
            client = Client(self.laya_params, read_timeout_seconds=LAYA_HANDSHAKE_TIMEOUT)
            await client.__aenter__()
            self._laya_client = client
        except Exception as e:
            print("gateway: laya connect failed: %r" % (e,), file=sys.stderr, flush=True)
        self.connected.set()

    async def laya_status(self) -> dict:
        """Call laya_status on the Laya MCP server (lightest valid Laya call)."""
        result = await self._laya().call_tool(
            "laya_status",
            arguments={},
            read_timeout_seconds=LAYA_TIMEOUT,
        )
        return self._parse_mcp_result(result)

    async def jev_classify(self, task_description: str, correlation_id: str) -> dict:
        """Call classify on the Jev MCP server."""
        result = await self._jev().call_tool(
            "classify",
            arguments={
                "task_description": task_description,
                "request_id": correlation_id,
                "protocol_version": "1.0",
            },
            read_timeout_seconds=JEV_TIMEOUT,
        )
        return self._parse_mcp_result(result)

    async def jev_run(self, task_description: str, correlation_id: str, coder_policy: str = "FREE-FIRST") -> dict:
        """Call run on the Jev MCP server."""
        result = await self._jev().call_tool(
            "run",
            arguments={
                "task_description": task_description,
                "request_id": correlation_id,
                "coder_policy": coder_policy,
                "protocol_version": "1.0",
            },
            read_timeout_seconds=JEV_TIMEOUT,
        )
        return self._parse_mcp_result(result)

    async def laya_healthy(self) -> bool:
        """Check Laya MCP responsiveness via list_tools (lightest valid interaction)."""
        try:
            await self._laya().list_tools()
            return True
        except Exception:
            return False

    async def jev_healthy(self) -> bool:
        """Check Jev MCP responsiveness via list_tools (lightest valid interaction)."""
        try:
            await self._jev().list_tools()
            return True
        except Exception:
            return False

    async def health_check(self) -> dict:
        """Check if both Laya and Jev MCP servers are responsive.

        Uses list_tools as the lightest valid MCP interaction
        that proves the downstream server is responsive.
        """
        laya_ok = await self.laya_healthy()
        jev_ok = await self.jev_healthy()

        overall = "healthy"
        if not laya_ok and not jev_ok:
            overall = "unhealthy"
        elif not laya_ok or not jev_ok:
            overall = "degraded"

        return {
            "laya": "healthy" if laya_ok else "unavailable",
            "jev": "healthy" if jev_ok else "unavailable",
            "overall": overall,
        }

    async def close(self):
        """Close both MCP client connections."""
        if self._laya_client is not None:
            await self._laya_client.__aexit__(None, None, None)
            self._laya_client = None
        if self._jev_client is not None:
            await self._jev_client.__aexit__(None, None, None)
            self._jev_client = None

    @staticmethod
    def _parse_mcp_result(result) -> dict:
        """Parse MCP result content into a dict."""
        for content_item in getattr(result, "content", []) or []:
            text = getattr(content_item, "text", None)
            if text:
                try:
                    return json.loads(text)
                except json.JSONDecodeError:
                    return {"text": text}
        return {}

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        await self.close()