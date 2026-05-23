"""Clarification node — uses LangGraph ``interrupt`` to ask the user a question
and resume once the answer arrives.
"""

from __future__ import annotations

import re
from typing import Any, Dict

from langgraph.types import interrupt

from ..state import StockResearchState


def clarify_node(state: StockResearchState) -> Dict[str, Any]:
    """Pause the graph and wait for a human answer.

    The runtime resumes this node with the user's reply (a string) once
    ``Command(resume=...)`` is sent. We then parse out horizon + risk
    heuristics from the reply and update state.
    """
    question = state.get("pending_question") or (
        "Could you share your investment horizon and risk appetite?"
    )

    answer: str = interrupt({"question": question})  # ← pauses here

    horizon = _extract_horizon(answer) or state.get("horizon") or ""
    risk = _extract_risk(answer) or state.get("risk") or ""

    return {
        "user_answer": answer,
        "horizon": horizon,
        "risk": risk,
        "pending_question": None,
        "step_log": (state.get("step_log") or [])
        + [f"user answered: horizon={horizon!r}, risk={risk!r}"],
    }


def _plural(unit: str):
    def _fmt(m):
        n = int(m.group(1))
        return f"{n} {unit}" if n == 1 else f"{n} {unit}s"

    return _fmt


_HORIZON_PATTERNS = [
    (re.compile(r"\b(\d+)\s*(?:yrs?|years?)\b", re.I), _plural("year")),
    (re.compile(r"\b(\d+)\s*(?:mos?|months?)\b", re.I), _plural("month")),
    (re.compile(r"\b(\d+)\s*(?:wks?|weeks?)\b", re.I), _plural("week")),
    (re.compile(r"\blong[- ]term\b", re.I), lambda m: "5 years"),
    (re.compile(r"\bshort[- ]term\b", re.I), lambda m: "3 months"),
]

_RISK_KEYWORDS = {
    "conservative": ["conservative", "low risk", "safe"],
    "moderate": ["moderate", "medium", "balanced"],
    "aggressive": ["aggressive", "high risk", "risky", "growth"],
}


def _extract_horizon(text: str) -> str:
    text = text or ""
    for pat, fmt in _HORIZON_PATTERNS:
        m = pat.search(text)
        if m:
            return fmt(m)
    return ""


def _extract_risk(text: str) -> str:
    text = (text or "").lower()
    for label, words in _RISK_KEYWORDS.items():
        if any(w in text for w in words):
            return label
    return ""
