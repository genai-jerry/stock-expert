"""Shared state passed between LangGraph nodes."""

from __future__ import annotations

from typing import Any, Dict, List, Optional, TypedDict


class Company(TypedDict, total=False):
    name: str
    ticker: str
    news_summary: str
    news_articles: List[Dict[str, str]]
    social_buzz: Dict[str, str]


class Pick(TypedDict, total=False):
    ticker: str
    stance: str  # BUY / HOLD / SELL
    conviction: str  # high / medium / low
    rationale: str


class StockResearchState(TypedDict, total=False):
    # User inputs
    industry: str
    horizon: str  # "3 months", "1 year", "5 years"
    risk: str  # "conservative", "moderate", "aggressive"

    # Conversation / clarification
    pending_question: Optional[str]
    user_answer: Optional[str]

    # Research output
    industry_summary: str
    companies: List[Company]

    # Stock-data output
    stock_data: Dict[str, Dict[str, Any]]  # ticker -> snapshot

    # Final
    summary: str
    picks: List[Pick]

    # Orchestration
    next_action: str  # clarify | research | stock_research | recommend | done
    step_log: List[str]
