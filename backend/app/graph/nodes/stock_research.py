"""Stock Research Agent — fetches stock snapshots from Zerodha (or mock)."""

from __future__ import annotations

from typing import Any, Dict

from ...tools.zerodha_mcp import get_stock_snapshot
from ..state import StockResearchState


def stock_research_node(state: StockResearchState) -> Dict[str, Any]:
    companies = state.get("companies") or []
    existing = dict(state.get("stock_data") or {})

    new_keys = []
    for c in companies:
        ticker = c.get("ticker")
        if not ticker or ticker in existing:
            continue
        existing[ticker] = get_stock_snapshot(ticker)
        new_keys.append(ticker)

    return {
        "stock_data": existing,
        "step_log": (state.get("step_log") or [])
        + [f"stock_research: fetched snapshots for {new_keys}"],
    }
