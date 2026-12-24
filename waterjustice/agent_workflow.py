from __future__ import annotations

from typing import TypedDict

from .allocation import max_min_allocation
from .requirements import estimate_domestic_requirement


class AgentState(TypedDict, total=False):
    request_type: str
    population: float
    lpcd: float
    names: list[str]
    requirements: list[float]
    supply_lpd: float
    result: dict
    error: str


def calculate(state: AgentState) -> AgentState:
    try:
        if state.get("request_type") == "requirement":
            result = {
                "estimated_requirement_lpd": estimate_domestic_requirement(state["population"], state["lpcd"]),
                "status": "estimated",
            }
        elif state.get("request_type") == "allocation":
            result = max_min_allocation(state["names"], state["requirements"], state["supply_lpd"])
        else:
            raise ValueError("Unsupported request_type.")
        return {**state, "result": result}
    except Exception as exc:
        return {**state, "error": str(exc)}


def build_workflow():
    try:
        from langgraph.graph import END, START, StateGraph
    except ImportError as exc:
        raise RuntimeError("Install requirements-agents.txt to use LangGraph.") from exc
    graph = StateGraph(AgentState)
    graph.add_node("calculate", calculate)
    graph.add_edge(START, "calculate")
    graph.add_edge("calculate", END)
    return graph.compile()


def run_workflow(state: AgentState) -> AgentState:
    """Execute the compiled LangGraph workflow; raises if optional SDK is unavailable."""
    return build_workflow().invoke(state)
