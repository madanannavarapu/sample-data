"""Entry point for the Jev-Lite MCP bridge.

Uses the official Python MCP SDK (mcp>=2,<3) with stdio transport.
Run with: python -m jev_mcp_bridge
Or with uvx: uvx --python 3.12 --from /path/to/jev_mcp_bridge jev_mcp_bridge
"""

import sys
from jev_mcp_bridge.server import (
    classify_tool,
    run_tool,
    complete_round_tool,
    PROTOCOL_VERSION,
)


def main() -> None:
    """Start the MCP bridge server on stdio transport."""
    try:
        from mcp.server import MCPServer
        from mcp.types import Tool
    except ImportError:
        print(
            "Error: the 'mcp' package is required. Install with: "
            "pip install 'mcp>=2,<3'",
            file=sys.stderr,
        )
        sys.exit(1)

    # Create the MCP server instance
    mcp = MCPServer("jev-lite-bridge")

    @mcp.tool()
    def classify(
        task_description: str,
        request_id: str,
        protocol_version: str = PROTOCOL_VERSION,
    ) -> dict:
        """Classify a task's governance risk."""
        return classify_tool({
            "operation": "classify",
            "task_description": task_description,
            "request_id": request_id,
            "protocol_version": protocol_version,
        })

    @mcp.tool()
    def run(
        task_description: str,
        request_id: str,
        coder_policy: str = "FREE-FIRST",
        protocol_version: str = PROTOCOL_VERSION,
    ) -> dict:
        """Run the full Jev-Lite governance pipeline."""
        return run_tool({
            "operation": "run",
            "task_description": task_description,
            "request_id": request_id,
            "coder_policy": coder_policy,
            "protocol_version": protocol_version,
        })

    @mcp.tool()
    def complete_round(
        request_id: str,
        passed: bool,
        round_number: int,
        note: str = "",
        protocol_version: str = PROTOCOL_VERSION,
    ) -> dict:
        """Complete a fix/review round and check for escalation."""
        return complete_round_tool({
            "operation": "complete_round",
            "request_id": request_id,
            "passed": passed,
            "round_number": round_number,
            "note": note,
            "protocol_version": protocol_version,
        })

    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()