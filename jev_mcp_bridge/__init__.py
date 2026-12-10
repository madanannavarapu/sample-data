"""jev_mcp_bridge — Jev-Lite MCP Bridge.

Transport: MCP (stdio)
Protocol:  minimal protocol + jev_lite_version
SDK:       mcp>=2,<3

This bridge is an adapter/transport boundary only.
All governance authority remains with Jev-Lite core.
"""

from jev_mcp_bridge.__main__ import main

__all__ = ["main"]