"""Research Agent — searches web (Tavily) and X buzz (xAI) for the industry.

Produces an ``industry_summary`` and a list of ``companies`` enriched with
news snippets and social-buzz dicts.
"""

from __future__ import annotations

import json
from typing import Any, Dict, List

from langchain_core.messages import HumanMessage, SystemMessage

from ...llm import get_llm
from ...tools.web_mcp import search_company_news, search_industry_news
from ...tools.xai_mcp import get_company_buzz
from ..state import StockResearchState

_SYSTEM = (
    "You are a Research Agent. Given news snippets about an industry, extract "
    "the most relevant publicly-traded companies. Return JSON only of the form "
    '{"industry_summary": "...", "companies": [{"name": "...", "ticker": "..."}]}'
)


def research_node(state: StockResearchState) -> Dict[str, Any]:
    industry = state.get("industry", "")

    # 1) Pull industry-level news from the web MCP.
    industry_articles = search_industry_news(industry, max_results=5)
    snippets = "\n\n".join(
        f"- {a['title']}\n  {a['snippet']}" for a in industry_articles
    )

    # 2) Ask the LLM to distil into a structured list of companies.
    llm = get_llm()
    prompt = (
        f"[intent=research]\nindustry={industry}\n"
        f"news_snippets:\n{snippets}\n\n"
        "Return JSON only."
    )
    raw = llm.invoke(
        [SystemMessage(content=_SYSTEM), HumanMessage(content=prompt)]
    ).content
    parsed = _safe_json(raw)

    industry_summary: str = parsed.get("industry_summary") or (
        f"Recent coverage of the {industry} industry highlights resilient "
        "demand and improving margins among the largest names."
    )
    companies_raw: List[Dict[str, str]] = parsed.get("companies") or []

    # 3) Enrich each company with per-company news + xAI buzz.
    companies: List[Dict[str, Any]] = []
    for c in companies_raw[:5]:  # cap to keep latency reasonable
        name = c.get("name", "").strip()
        ticker = c.get("ticker", "").strip().upper()
        if not name or not ticker:
            continue
        articles = search_company_news(name, ticker, max_results=3)
        buzz = get_company_buzz(name, ticker)
        news_summary = " ".join(a["snippet"] for a in articles)[:600]
        companies.append(
            {
                "name": name,
                "ticker": ticker,
                "news_articles": articles,
                "news_summary": news_summary,
                "social_buzz": buzz,
            }
        )

    return {
        "industry_summary": industry_summary,
        "companies": companies,
        "step_log": (state.get("step_log") or [])
        + [f"research: found {len(companies)} companies in {industry}"],
    }


def _safe_json(text: Any) -> Dict[str, Any]:
    if isinstance(text, dict):
        return text
    try:
        return json.loads(text)
    except Exception:
        return {}
