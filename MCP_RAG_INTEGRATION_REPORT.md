# MCP RAG Integration Report

The FastMCP stdio server registers 5 tools:

- `list_documented_communities`
- `get_community_details`
- `estimate_community_requirement`
- `optimise_allocation_scenario`
- `retrieve_official_evidence`

The real stdio client script includes evidence retrieval invocation. HTTP/SSE
MCP transport was not started or verified.

## Actual stdio run

A real stdio client run discovered 5 tools and invoked all tools including
`retrieve_official_evidence`; evidence retrieval reported `isError=False`.
