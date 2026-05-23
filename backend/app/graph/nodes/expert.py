"""Stock Expert Agent — orchestrator.

Reads current state, decides the next action: clarify with the user, dispatch
research, dispatch stock research, or finalise the recommendation.
"""

from __future__ import annotations

import json
from typing import Any, Dict

from langchain_core.messages import HumanMessage, SystemMessage

from ...llm import get_llm
from ..state import StockResearchState

_SYSTEM = (
    "You are the Stock Expert Agent, the orchestrator of a stock-research "
    "workflow. Inspect the current state and decide the single next action. "
    "Respond with strict JSON only: "
    '{"action": "clarify|research|stock_research|recommend", '
    '"question": "..."}. Include "question" only when action is "clarify".'
)


def expert_node(state: StockResearchState) -> Dict[str, Any]:
    """LLM-driven orchestration: pick the next step."""
    llm = get_llm()

    horizon = state.get("horizon") or ""
    risk = state.get("risk") or ""
    industry = state.get("industry") or ""
    companies = state.get("companies") or []
    stock_data = state.get("stock_data") or {}

    missing_stock = [c["ticker"] for c in companies if c["ticker"] not in stock_data]
    companies_repr = (
        "[]"
        if not companies
        else ", ".join(f"{c['name']}({c['ticker']})" for c in companies)
    )

    prompt = (
        "[intent=plan]\n"
        f"industry={industry}\n"
        f"horizon={horizon or 'UNKNOWN'}\n"
        f"risk={risk or 'UNKNOWN'}\n"
        f"companies={companies_repr or '[]'}\n"
        f"stock_data={'{}' if not stock_data else 'present for ' + ','.join(stock_data.keys())}\n"
        f"missing_stock_data_for={missing_stock}\n"
        "Decide the next action and return JSON only."
    )

    raw = llm.invoke(
        [SystemMessage(content=_SYSTEM), HumanMessage(content=prompt)]
    ).content
    plan = _safe_json(raw)

    action = plan.get("action") or _deterministic_fallback(state)
    update: Dict[str, Any] = {
        "next_action": action,
        "step_log": (state.get("step_log") or [])
        + [f"expert decided: {action}"],
    }

    if action == "clarify":
        question = plan.get("question") or (
            "What investment horizon (e.g. 3 months, 1 year, 5 years) and "
            "risk appetite (conservative, moderate, aggressive) should I use?"
        )
        update["pending_question"] = question

    return update


def _safe_json(text: Any) -> Dict[str, Any]:
    if isinstance(text, dict):
        return text
    try:
        return json.loads(text)
    except Exception:
        return {}


def _deterministic_fallback(state: StockResearchState) -> str:
    if not state.get("horizon") or not state.get("risk"):
        return "clarify"
    if not state.get("companies"):
        return "research"
    missing = [
        c["ticker"]
        for c in state.get("companies", [])
        if c["ticker"] not in (state.get("stock_data") or {})
    ]
    if missing:
        return "stock_research"
    return "recommend"
