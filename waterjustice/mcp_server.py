from __future__ import annotations

from typing import Any

try:
    from mcp.server.fastmcp import FastMCP
except ImportError:  # Core application remains usable without optional SDK dependencies.
    FastMCP = None

from .allocation import max_min_allocation
from .data import load_community_registry
from .requirements import estimate_domestic_requirement
from pathlib import Path
from .rag import grounded_retrieval_answer


def dispatch(name: str, arguments: dict[str, Any]):
    if name == "list_documented_communities":
        return load_community_registry().to_dict(orient="records")
    if name == "get_community_details":
        coverage_id = arguments.get("coverage_id")
        matches = load_community_registry()
        matches = matches[matches["coverage_id"] == coverage_id]
        if matches.empty:
            raise ValueError("Unknown coverage_id.")
        return matches.iloc[0].to_dict()
    if name == "estimate_community_requirement":
        return {
            "estimated_requirement_lpd": estimate_domestic_requirement(arguments["population"], arguments["lpcd"]),
            "status": "estimated",
        }
    if name == "optimise_allocation_scenario":
        return max_min_allocation(arguments["names"], arguments["requirements"], arguments["supply_lpd"])
    if name == "retrieve_official_evidence":
        folder = Path(__file__).resolve().parents[1] / "data" / "documents"
        return grounded_retrieval_answer(folder, arguments["query"], arguments.get("top_k", 5))
    raise ValueError("Unknown tool.")


if FastMCP is not None:
    mcp = FastMCP("WATERJUSTICE")

    @mcp.tool()
    def list_documented_communities() -> list[dict]:
        """List government-documented aggregate scheme coverage records."""
        return dispatch("list_documented_communities", {})

    @mcp.tool()
    def get_community_details(coverage_id: str) -> dict:
        """Get one scheme coverage record by exact coverage ID."""
        return dispatch("get_community_details", {"coverage_id": coverage_id})

    @mcp.tool()
    def estimate_community_requirement(population: float, lpcd: float) -> dict:
        """Estimate requirement from user-provided or externally sourced population and LPCD."""
        return dispatch("estimate_community_requirement", {"population": population, "lpcd": lpcd})

    @mcp.tool()
    def optimise_allocation_scenario(names: list[str], requirements: list[float], supply_lpd: float) -> dict:
        """Run a clearly labelled hypothetical allocation scenario."""
        return dispatch("optimise_allocation_scenario", {
            "names": names,
            "requirements": requirements,
            "supply_lpd": supply_lpd,
        })
    
    @mcp.tool()
    def retrieve_official_evidence(query: str, top_k: int = 5) -> dict:
        """Retrieve passages and citations from the official evidence folder."""
        return dispatch("retrieve_official_evidence", {"query": query, "top_k": top_k})
else:
    mcp = None


def main():
    if mcp is None:
        raise RuntimeError("Install requirements-agents.txt to run the MCP SDK server.")
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
