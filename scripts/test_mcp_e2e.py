from __future__ import annotations

import asyncio
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


ROOT = Path(__file__).resolve().parents[1]


async def main():
    server = StdioServerParameters(
        command=sys.executable,
        args=["-m", "waterjustice.mcp_server"],
        cwd=str(ROOT),
    )
    async with stdio_client(server) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            tools = await session.list_tools()
            print("TOOLS", [t.name for t in tools.tools])
            for tool in tools.tools:
                print("SCHEMA", tool.name, tool.inputSchema)

            communities = await session.call_tool("list_documented_communities", {})
            print("COMMUNITIES", communities.isError, len(communities.content))

            details = await session.call_tool("get_community_details", {"coverage_id": "ERODE-CWSS-ARA-121"})
            print("DETAILS", details.isError)

            unknown = await session.call_tool("get_community_details", {"coverage_id": "UNKNOWN"})
            print("UNKNOWN", unknown.isError)

            requirement = await session.call_tool("estimate_community_requirement", {"population": 1000, "lpcd": 55})
            print("REQUIREMENT", requirement.isError)

            allocation = await session.call_tool("optimise_allocation_scenario", {
                "names": ["A", "B"],
                "requirements": [100, 100],
                "supply_lpd": 100,
            })
            print("ALLOCATION", allocation.isError)
            evidence = await session.call_tool("retrieve_official_evidence", {
                "query": "46 Pudur Parisalthurai 1.76 MLD",
                "top_k": 3,
            })
            print("EVIDENCE", evidence.isError)


if __name__ == "__main__":
    asyncio.run(main())
