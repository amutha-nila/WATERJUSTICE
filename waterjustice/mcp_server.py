from __future__ import annotations

import math
from typing import Any

try:
    from mcp.server.fastmcp import FastMCP
except ImportError:  # Core application remains usable without optional SDK dependencies.
    FastMCP = None

from .allocation import max_min_allocation
from .data import load_community_registry
from .requirements import estimate_domestic_requirement
from pathlib import Path
from .rag import llm_grounded_answer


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
        population = arguments.get("population")
        lpcd = arguments.get("lpcd")
        if (not isinstance(population, (int, float)) or not isinstance(lpcd, (int, float))
                or not math.isfinite(population) or not math.isfinite(lpcd)
                or population <= 0 or lpcd <= 0):
            raise ValueError("Population and LPCD must be finite positive numbers.")
        return {
            "estimated_requirement_lpd": estimate_domestic_requirement(population, lpcd),
            "status": "estimated",
        }
    if name == "optimise_allocation_scenario":
        names = arguments.get("names")
        requirements = arguments.get("requirements")
        supply = arguments.get("supply_lpd")
        if not isinstance(names, list) or not names:
            raise ValueError("At least one community is required.")
        if any(not isinstance(name, str) or not name.strip() for name in names):
            raise ValueError("Community names must be non-empty strings.")
        if not isinstance(requirements, list) or len(names) != len(requirements):
            raise ValueError("Names and requirements must have equal length.")
        if any(not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0
               for value in requirements):
            raise ValueError("Requirements must be finite and non-negative.")
        if (not isinstance(supply, (int, float)) or not math.isfinite(supply) or supply < 0):
            raise ValueError("Supply must be finite and non-negative.")
        return max_min_allocation(names, requirements, supply)
    if name == "retrieve_official_evidence":
        folder = Path(__file__).resolve().parents[1] / "data" / "documents"
        query = arguments.get("query")
        top_k = arguments.get("top_k", 5)
        if not isinstance(query, str) or not query.strip():
            raise ValueError("Query is required.")
        if not isinstance(top_k, int) or isinstance(top_k, bool) or not 1 <= top_k <= 20:
            raise ValueError("top_k must be an integer from 1 to 20.")
        return llm_grounded_answer(folder, query, top_k)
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
