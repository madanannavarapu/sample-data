"""Phase 1 gateway integration smoke run.

Connects to the ai_execution_gateway MCP server as an MCP client and
exercises all three operations (health, execute, governed_execute)
against the real Laya and Jev MCP servers.

Run: py -m ai_execution_gateway.smoke
"""

import asyncio
import json
import sys

from mcp import Client, StdioServerParameters


async def main():
    params = StdioServerParameters(command=sys.executable, args=["-m", "ai_execution_gateway.server"])
    async with Client(params) as client:
        # 1. List tools
        tools = await client.list_tools()
        names = [t.name for t in tools.tools]
        print("gateway tools:", names)
        assert names == ["health", "execute", "governed_execute"], f"unexpected tools: {names}"

        # 2. health
        res = await client.call_tool("health", arguments={})
        health = json.loads(res.content[0].text)
        print("health:", json.dumps(health, indent=2))
        assert health["status"] == "healthy", f"expected healthy, got {health['status']}"
        assert health["dependencies"]["laya"]["status"] == "healthy"
        assert health["dependencies"]["jev"]["status"] == "healthy"

        # 3. execute (Laya only)
        res = await client.call_tool("execute", arguments={"task_description": "sample task"})
        exec_resp = json.loads(res.content[0].text)
        print("execute status:", exec_resp["status"], "| laya_result keys:", list((exec_resp.get("laya_result") or {}).keys()))
        assert exec_resp["status"] == "success"
        assert exec_resp["laya_result"] is not None
        assert len(exec_resp["correlation_id"]) == 32

        # 4. governed_execute (Laya + Jev)
        res = await client.call_tool(
            "governed_execute",
            arguments={"task_description": "sample task", "correlation_id": "smoke-123"},
        )
        gov = json.loads(res.content[0].text)
        print("governed status:", gov["status"], "| jev_result status:", (gov.get("jev_result") or {}).get("status"))
        assert gov["correlation_id"] == "smoke-123"
        assert gov["status"] == "success", f"expected success, got {gov['status']}: {gov.get('error')}"
        assert gov["laya_result"] is not None
        assert gov["jev_result"] is not None
        # trace recorded
        assert len(gov["trace"]["entries"]) >= 3

        print("\nSMOKE PASS: health / execute / governed_execute all green over real MCP transport.")


if __name__ == "__main__":
    asyncio.run(main())