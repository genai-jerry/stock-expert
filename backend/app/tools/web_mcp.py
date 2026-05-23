"""Web MCP — wraps Tavily search for industry/company news.

Toggle via ``USE_REAL_TAVILY``. Mock returns deterministic articles so the
graph runs out of the box.
"""

from __future__ import annotations

from typing import Dict, List

from ..config import get_settings


def search_industry_news(industry: str, max_results: int = 5) -> List[Dict[str, str]]:
    """Return a list of {title, url, snippet} dicts about the industry."""
    settings = get_settings()
    if settings.use_real_tavily and settings.tavily_api_key:
        try:
            from tavily import TavilyClient

            client = TavilyClient(api_key=settings.tavily_api_key)
            resp = client.search(
                query=(
                    f"top publicly traded companies in the {industry} industry "
                    "with recent news, earnings, and catalysts"
                ),
                max_results=max_results,
                search_depth="advanced",
                include_answer=False,
            )
            return [
                {
                    "title": r.get("title", ""),
                    "url": r.get("url", ""),
                    "snippet": r.get("content", "")[:600],
                }
                for r in resp.get("results", [])
            ]
        except Exception as e:  # fall back to mock on any error
            return _mock_news(industry, error=str(e))

    return _mock_news(industry)


def search_company_news(
    company: str, ticker: str, max_results: int = 3
) -> List[Dict[str, str]]:
    settings = get_settings()
    if settings.use_real_tavily and settings.tavily_api_key:
        try:
            from tavily import TavilyClient

            client = TavilyClient(api_key=settings.tavily_api_key)
            resp = client.search(
                query=(
                    f"{company} ({ticker}) latest earnings, analyst price "
                    "targets, and material news"
                ),
                max_results=max_results,
                search_depth="basic",
                include_answer=False,
            )
            return [
                {
                    "title": r.get("title", ""),
                    "url": r.get("url", ""),
                    "snippet": r.get("content", "")[:400],
                }
                for r in resp.get("results", [])
            ]
        except Exception as e:
            return _mock_company_news(company, ticker, error=str(e))
    return _mock_company_news(company, ticker)


# ---------- mocks ----------


def _mock_news(industry: str, error: str | None = None) -> List[Dict[str, str]]:
    base = [
        {
            "title": f"{industry.title()} sector rallies on strong quarterly prints",
            "url": "https://example.com/news/1",
            "snippet": (
                f"Several large-cap {industry} names beat consensus estimates "
                "this quarter, with management citing AI-driven productivity "
                "and improved supply chains."
            ),
        },
        {
            "title": f"Analysts upgrade three {industry} leaders citing margin expansion",
            "url": "https://example.com/news/2",
            "snippet": (
                f"Wall Street raised price targets across the {industry} "
                "sector after a string of earnings beats and improved guidance."
            ),
        },
        {
            "title": f"Regulatory clarity boosts outlook for {industry} stocks",
            "url": "https://example.com/news/3",
            "snippet": (
                f"Recent policy guidance is seen as a tailwind for the "
                f"{industry} industry over the next 12-24 months."
            ),
        },
    ]
    if error:
        base.insert(0, {"title": "(mock fallback)", "url": "", "snippet": error})
    return base


def _mock_company_news(
    company: str, ticker: str, error: str | None = None
) -> List[Dict[str, str]]:
    base = [
        {
            "title": f"{company} ({ticker}) tops Q earnings on strong demand",
            "url": f"https://example.com/{ticker.lower()}/earnings",
            "snippet": (
                f"{company} reported revenue and EPS ahead of consensus and "
                "raised full-year guidance."
            ),
        },
        {
            "title": f"Analyst initiates {ticker} with Buy rating",
            "url": f"https://example.com/{ticker.lower()}/rating",
            "snippet": (
                f"A major investment bank started coverage of {company} with "
                "an above-consensus price target."
            ),
        },
    ]
    if error:
        base.insert(0, {"title": "(mock fallback)", "url": "", "snippet": error})
    return base
