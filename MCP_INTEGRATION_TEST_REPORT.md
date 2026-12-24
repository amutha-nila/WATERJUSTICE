# MCP Integration Test Report

## Transport

- MCP SDK installed.
- Actual server: `python -m waterjustice.mcp_server`
- Transport: stdio.
- Real MCP Python client: `mcp.client.stdio.stdio_client` plus `mcp.ClientSession`.
- Client script: `scripts/test_mcp_e2e.py`

## Results

Tool discovery succeeded for:

- `list_documented_communities`
- `get_community_details`
- `estimate_community_requirement`
- `optimise_allocation_scenario`

End-to-end invocation results:

| Tool/input | Result |
|---|---|
| list communities | success |
| known coverage ID | success |
| unknown coverage ID | MCP tool error |
| requirement population=1000, LPCD=55 | success |
| 2-community allocation | success |

The real stdio client returned 5 community records, success for known details,
an MCP error for unknown details, and success for requirement/allocation calls.

The integration is therefore verified for stdio tool discovery and invocation
with the installed SDK. Streamable HTTP/SSE deployment was not started or
verified. MCP authorization and production network exposure are not claimed.
