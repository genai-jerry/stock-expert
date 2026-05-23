"""Wires the LangGraph: Expert → (clarify | research | stock_research | recommend)."""

from __future__ import annotations

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from .nodes.clarify import clarify_node
from .nodes.expert import expert_node
from .nodes.recommend import recommend_node
from .nodes.research import research_node
from .nodes.stock_research import stock_research_node
from .state import StockResearchState


def _route_from_expert(state: StockResearchState) -> str:
    return state.get("next_action") or "recommend"


def build_graph():
    g = StateGraph(StockResearchState)

    g.add_node("expert", expert_node)
    g.add_node("clarify", clarify_node)
    g.add_node("research", research_node)
    g.add_node("stock_research", stock_research_node)
    g.add_node("recommend", recommend_node)

    g.add_edge(START, "expert")
    g.add_conditional_edges(
        "expert",
        _route_from_expert,
        {
            "clarify": "clarify",
            "research": "research",
            "stock_research": "stock_research",
            "recommend": "recommend",
        },
    )
    # Worker nodes return to the orchestrator so it can pick the next step.
    g.add_edge("clarify", "expert")
    g.add_edge("research", "expert")
    g.add_edge("stock_research", "expert")
    g.add_edge("recommend", END)

    return g.compile(checkpointer=MemorySaver())
