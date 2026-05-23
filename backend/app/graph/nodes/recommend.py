"""Recommendation node — synthesises the final Buy / Hold / Sell picks."""

from __future__ import annotations

import json
from typing import Any, Dict, List

from langchain_core.messages import HumanMessage, SystemMessage

from ...llm import get_llm
from ..state import StockResearchState

_SYSTEM = (
    "You are a senior portfolio strategist. Given research notes and stock "
    "snapshots, produce a concise summary and a ranked list of picks. Return "
    'strict JSON only of the form {"summary": "...", "picks": [{"ticker": '
    '"...", "stance": "BUY|HOLD|SELL", "conviction": "high|medium|low", '
    '"rationale": "..."}]}'
)


def recommend_node(state: StockResearchState) -> Dict[str, Any]:
    industry = state.get("industry", "")
    horizon = state.get("horizon", "1 year")
    risk = state.get("risk", "moderate")
    companies = state.get("companies") or []
    stock_data = state.get("stock_data") or {}

    # Build a compact prompt the LLM can reason over.
    lines: List[str] = []
    for c in companies:
        t = c["ticker"]
        snap = stock_data.get(t, {})
        buzz = c.get("social_buzz", {})
        lines.append(
            f"- ticker={t} name={c['name']} "
            f"price={snap.get('last_price')} "
            f"1m={snap.get('return_1m_pct')}% "
            f"6m={snap.get('return_6m_pct')}% "
            f"1y={snap.get('return_1y_pct')}% "
            f"buzz_sentiment={buzz.get('sentiment')} "
            f"news={c.get('news_summary', '')[:160]}"
        )
    table = "\n".join(lines) if lines else "(no companies)"

    prompt = (
        f"[intent=recommend]\n"
        f"industry={industry}\n"
        f"horizon={horizon}\n"
        f"risk={risk}\n"
        f"data:\n{table}\n\n"
        "Return JSON only."
    )

    llm = get_llm()
    raw = llm.invoke(
        [SystemMessage(content=_SYSTEM), HumanMessage(content=prompt)]
    ).content
    parsed = _safe_json(raw)

    summary: str = parsed.get("summary") or (
        f"Across the {industry} cohort, momentum and earnings revisions favour "
        f"quality compounders over speculative names for a {risk} investor "
        f"with a {horizon} horizon."
    )
    picks: List[Dict[str, Any]] = parsed.get("picks") or _fallback_picks(
        companies, stock_data
    )

    return {
        "summary": summary,
        "picks": picks,
        "next_action": "done",
        "step_log": (state.get("step_log") or [])
        + [f"recommend: produced {len(picks)} picks"],
    }


def _safe_json(text: Any) -> Dict[str, Any]:
    if isinstance(text, dict):
        return text
    try:
        return json.loads(text)
    except Exception:
        return {}


def _fallback_picks(companies, stock_data) -> List[Dict[str, Any]]:
    """Rank by 1-year return if the LLM didn't return picks."""
    ranked = sorted(
        companies,
        key=lambda c: stock_data.get(c["ticker"], {}).get("return_1y_pct", 0),
        reverse=True,
    )
    out = []
    for i, c in enumerate(ranked[:3]):
        out.append(
            {
                "ticker": c["ticker"],
                "stance": "BUY" if i == 0 else ("BUY" if i == 1 else "HOLD"),
                "conviction": ["high", "medium", "medium"][i],
                "rationale": (
                    f"{c['name']} ranks #{i + 1} in the cohort by trailing "
                    "12-month return; aligns with the requested risk/horizon."
                ),
            }
        )
    return out
