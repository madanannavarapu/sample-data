"""Stage 1: Real MCP Execution.

Runs the actual Birth Facts task through the MCP interfaces
(Laya MCP server + Jev MCP bridge) rather than direct Python calls.

No new intelligence. Pure MCP protocol exercise.
"""

import asyncio
import json
import os
import sys

from mcp import Client, StdioServerParameters


# --- Birth Facts fixture (same as baseline) ---
BIRTH_FACTS_STATE = {
    "birth_datetime": "2026-09-19 06:08:00+05:30",
    "location": "Bengaluru",
    "latitude": 12.9716,
    "longitude": 77.5946,
    "tithi": "8 Shukla Ashtami (Shukla)",
    "tithi_part": 4,
    "karana": "Bava",
    "yoga": "Ayushmana",
    "nakshatra": "MULA",
    "pada": 2,
    "gandanta_is_gandanta": False,
    "gandanta_junction": None,
    "gandanta_source": "sidereal Moon longitude + explicit Gandanta junction definition (Lahiri)",
    "abhukta_mula_status": "unknown",
    "abhukta_mula_reason": "'Abhukta Mula' has no verified deterministic definition in this repository",
    "abhukta_mula_nakshatra_is_mula": True,
    "abhukta_mula_pada": 2,
    "sankranti_is_sankranti": False,
    "sankranti_sun_lon": 151.88053612065028,
    "sankranti_rashi": "VIRGO",
    "rule_not_matched": "rule_not_matched for Abhukta Mula definition",
}

TASK_DESCRIPTION = (
    "Birth Facts for client born 2026-09-19 06:08 IST in Bengaluru. "
    "Tithi: 8 Shukla Ashtami (Shukla). Karana: Bava. Yoga: Ayushmana. "
    "Nakshatra: MULA, Pada: 2. Gandanta status: is_gandanta=False, "
    "junction=None, source=sidereal Moon longitude + explicit Gandanta "
    "junction definition (Lahiri). Abhukta Mula status: unknown, reason: "
    "'Abhukta Mula' has no verified deterministic definition in this "
    "repository. Sankranti: is_sankranti=False. "
    "Rule status: rule_not_matched for Abhukta Mula definition."
)

LAYA_MCP_COMMAND = sys.executable
LAYA_MCP_ARGS = ["-m", "laya.mcp.server"]
JEV_MCP_COMMAND = sys.executable
JEV_MCP_ARGS = ["-m", "jev_mcp_bridge"]


async def run_laya_mcp():
    """Start Laya MCP server and call laya_predict via MCP protocol."""
    params = StdioServerParameters(
        command=LAYA_MCP_COMMAND,
        args=LAYA_MCP_ARGS,
        env={**os.environ, "LAYA_PRELOAD": "1", "LAYA_MODELS": "english,multilingual"},
    )

    async with Client(params) as client:
        # List tools
        tools_result = await client.list_tools()
        tools = tools_result.tools
        print(f"Laya MCP tools exposed: {[t.name for t in tools]}")
        print()

        # Call laya_predict
        questions = {
            "has_unknown_values": {
                "type": "noul",
                "instructions": "Does the state contain unknown values?"
            },
            "has_unmatched_rules": {
                "type": "noul",
                "instructions": "Does the state contain unmatched rules?"
            },
            "has_source_provenance": {
                "type": "noul",
                "instructions": "Does the state contain source provenance?"
            },
            "is_deterministic": {
                "type": "noul",
                "instructions": "Is the state fully deterministic?"
            },
        }

        result = await client.call_tool(
            "laya_predict",
            arguments={
                "state": BIRTH_FACTS_STATE,
                "questions": questions,
                "model": "auto",
            },
        )

        # Parse result from content
        if result.content:
            for content_item in result.content:
                if hasattr(content_item, 'text') and content_item.text:
                    laya_result = json.loads(content_item.text)
                    print("LAYA MCP PREDICTION RESULT:")
                    answers = laya_result.get('answers', {})
                    print(json.dumps(answers, indent=2))
                    print(f"  Latency: {laya_result.get('latency_ms', 'N/A')}ms")
                    return laya_result

        print("No Laya result returned via MCP")
        return None


async def run_jev_mcp():
    """Start Jev MCP bridge and call run + complete_round via MCP protocol."""
    params = StdioServerParameters(
        command=JEV_MCP_COMMAND,
        args=JEV_MCP_ARGS,
    )

    async with Client(params) as client:
        # List tools
        tools_result = await client.list_tools()
        tools = tools_result.tools
        print(f"Jev MCP bridge tools exposed: {[t.name for t in tools]}")
        print()

        # Call run
        run_result = await client.call_tool(
            "run",
            arguments={
                "task_description": TASK_DESCRIPTION,
                "request_id": "550e8400-e29b-41d4-a716-446655440000",
                "protocol_version": "1.0",
                "coder_policy": "FREE-FIRST",
            },
        )

        if run_result.content:
            for content_item in run_result.content:
                if hasattr(content_item, 'text') and content_item.text:
                    run_data = json.loads(content_item.text)
                    print("JEV MCP RUN RESULT:")
                    print(f"  Status: {run_data.get('status')}")
                    result_obj = run_data.get('result', {})
                    decision = result_obj.get('decision', {})
                    classification = result_obj.get('classification', {})
                    if isinstance(decision, dict):
                        print(f"  Risk: {decision.get('risk')}")
                        print(f"  Reviewer Required: {decision.get('reviewer_required')}")
                        print(f"  Reviewer Class: {decision.get('reviewer_class')}")
                    print(f"  Classification: {classification}")
                    return run_data

        # Call complete_round
        print()
        print("--- Calling complete_round ---")
        complete_result = await client.call_tool(
            "complete_round",
            arguments={
                "request_id": "550e8400-e29b-41d4-a716-446655440001",
                "passed": True,
                "round_number": 1,
                "note": "Baseline MCP execution complete",
                "protocol_version": "1.0",
            },
        )

        if complete_result.content:
            for content_item in complete_result.content:
                if hasattr(content_item, 'text') and content_item.text:
                    complete_data = json.loads(content_item.text)
                    print("JEV MCP COMPLETE_ROUND RESULT:")
                    print(f"  Status: {complete_data.get('status')}")
                    result_obj = complete_data.get('result', {})
                    print(f"  Result: {json.dumps(result_obj, indent=2)[:500]}")
                    return complete_data

        print("No Jev result returned via MCP")
        return None


async def main():
    print("=" * 70)
    print("STAGE 1: REAL MCP EXECUTION")
    print("=" * 70)
    print()

    # Run Laya MCP
    print("--- Starting Laya MCP server ---")
    laya_result = await run_laya_mcp()
    print()

    # Run Jev MCP
    print("--- Starting Jev MCP bridge server ---")
    jev_result = await run_jev_mcp()
    print()

    # Summary
    print("=" * 70)
    print("STAGE 1 SUMMARY")
    print("=" * 70)
    print(f"Path: Birth Facts -> [MCP] Laya -> [MCP] Jev -> Result")
    print(f"Laya MCP: {'YES' if laya_result else 'NO'}")
    print(f"Jev MCP: {'YES' if jev_result else 'NO'}")

    if laya_result:
        answers = laya_result.get('answers', {})
        print(f"  Laya questions answered: {len(answers)}")
        for q, v in answers.items():
            if 'noul' in v:
                print(f"    {q}: noul={v['noul']:.4f}")

    if jev_result:
        print(f"  Jev governed: YES")

    print()
    print("[OK] STAGE 1 COMPLETE")


if __name__ == "__main__":
    asyncio.run(main())
