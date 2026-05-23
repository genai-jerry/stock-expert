"""xAI (Grok) MCP — surfaces the "social buzz" around a company from X.

When enabled, this calls the xAI Chat Completions API (OpenAI-compatible) with
Grok-2, which has access to recent X/Twitter context. When disabled, a
deterministic mock returns a sentiment summary so the graph still flows.
"""

from __future__ import annotations

from typing import Dict

import httpx

from ..config import get_settings


def get_company_buzz(company: str, ticker: str) -> Dict[str, str]:
    """Return ``{sentiment, summary, highlights}`` describing X chatter."""
    settings = get_settings()
    if settings.use_real_xai and settings.xai_api_key:
        try:
            return _real_buzz(company, ticker, settings)
        except Exception as e:  # fall back to mock on any error
            return _mock_buzz(company, ticker, error=str(e))
    return _mock_buzz(company, ticker)


def _real_buzz(company: str, ticker: str, settings) -> Dict[str, str]:
    url = f"{settings.xai_base_url}/chat/completions"
    prompt = (
        f"Summarise the most-discussed recent posts on X about {company} "
        f"(${ticker}). Reply with three lines:\n"
        "SENTIMENT: <bullish|neutral|bearish>\n"
        "SUMMARY: <one paragraph>\n"
        "HIGHLIGHTS: <semicolon-separated bullet points>"
    )
    payload = {
        "model": settings.xai_model,
        "messages": [
            {"role": "system", "content": "You are a financial X/Twitter analyst."},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.3,
    }
    headers = {
        "Authorization": f"Bearer {settings.xai_api_key}",
        "Content-Type": "application/json",
    }
    with httpx.Client(timeout=30) as client:
        resp = client.post(url, json=payload, headers=headers)
        resp.raise_for_status()
        data = resp.json()
    content = data["choices"][0]["message"]["content"]
    return _parse_buzz_response(content, ticker)


def _parse_buzz_response(content: str, ticker: str) -> Dict[str, str]:
    out = {"sentiment": "neutral", "summary": content.strip(), "highlights": ""}
    for line in content.splitlines():
        if ":" not in line:
            continue
        key, _, val = line.partition(":")
        key = key.strip().lower()
        val = val.strip()
        if key in out:
            out[key] = val
    return out


# ---------- mock ----------


def _mock_buzz(
    company: str, ticker: str, error: str | None = None
) -> Dict[str, str]:
    # Light deterministic variation by ticker so the UI shows different cards.
    score = sum(ord(c) for c in ticker) % 3
    sentiment = ["bullish", "neutral", "bearish"][score]
    summary = (
        f"X chatter about {company} (${ticker}) is broadly {sentiment}. "
        "Retail traders are discussing recent product launches and earnings "
        "commentary; institutional accounts are debating valuation."
    )
    highlights = (
        f"Retail sentiment leans {sentiment}; "
        "Several finance influencers cited the latest earnings call; "
        "Options flow indicates elevated near-term volatility expectations"
    )
    out = {"sentiment": sentiment, "summary": summary, "highlights": highlights}
    if error:
        out["error"] = error
    return out
