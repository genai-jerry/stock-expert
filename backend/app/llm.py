"""LLM factory + a deterministic mock LLM that mimics structured-output calls.

The real LLM uses LangChain's ChatOpenAI pointed at OpenRouter (OpenAI-compatible
API). The mock LLM returns hand-crafted responses for each graph node so the
whole agent flow can run without any API keys — useful for demos and tests.
"""

from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.runnables import Runnable
from pydantic import BaseModel

from .config import get_settings


# ---------------------------------------------------------------------------
# Mock LLM
# ---------------------------------------------------------------------------


class MockChatModel(BaseChatModel):
    """A deterministic chat model that inspects the latest human message and
    returns a plausible response. Used when ``USE_REAL_LLM=false``.

    The mock recognises a small set of "intents" we embed in the prompts the
    graph nodes send (e.g. ``[intent=clarify]``). This keeps the mock simple
    while still exercising the full graph wiring.
    """

    @property
    def _llm_type(self) -> str:
        return "mock-chat"

    def _generate(
        self,
        messages: List[BaseMessage],
        stop: Optional[List[str]] = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> ChatResult:
        last_human = next(
            (m for m in reversed(messages) if isinstance(m, HumanMessage)), None
        )
        text = last_human.content if last_human else ""
        response = self._respond(text)
        return ChatResult(
            generations=[ChatGeneration(message=AIMessage(content=response))]
        )

    async def _agenerate(
        self,
        messages: List[BaseMessage],
        stop: Optional[List[str]] = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> ChatResult:
        return self._generate(messages, stop=stop, run_manager=run_manager, **kwargs)

    # ----- structured-output shim -----
    def with_structured_output(
        self,
        schema: Any,
        *,
        method: str = "json_mode",
        include_raw: bool = False,
        **_: Any,
    ) -> Runnable:
        """Return a runnable that parses the mock's JSON response into ``schema``."""
        model = self

        class _StructuredRunnable(Runnable):
            def invoke(self, input: Any, config: Any = None, **__: Any) -> Any:
                result = model.invoke(input, config=config)
                content = result.content if isinstance(result, AIMessage) else str(result)
                payload = _extract_json(content)
                if isinstance(schema, type) and issubclass(schema, BaseModel):
                    return schema.model_validate(payload)
                return payload

            async def ainvoke(
                self, input: Any, config: Any = None, **__: Any
            ) -> Any:
                return self.invoke(input, config=config)

        return _StructuredRunnable()

    # ----- intent router -----
    @staticmethod
    def _respond(prompt: str) -> str:
        p = prompt.lower()

        if "[intent=plan]" in p:
            # Stock Expert decides what to do next.
            need_clarify = "horizon=unknown" in p or "risk=unknown" in p
            if need_clarify:
                return json.dumps(
                    {
                        "action": "clarify",
                        "question": (
                            "To tailor the research, what's your investment "
                            "horizon (e.g. 3 months, 1 year, 5 years) and your "
                            "risk appetite (conservative, moderate, aggressive)?"
                        ),
                    }
                )
            if "companies=[]" in p or "no companies" in p:
                return json.dumps({"action": "research"})
            if "stock_data={}" in p or "no stock data" in p:
                return json.dumps({"action": "stock_research"})
            return json.dumps({"action": "recommend"})

        if "[intent=research]" in p:
            # Synthesise industry news into a company list.
            industry = _extract_value(prompt, "industry")
            return json.dumps(
                {
                    "companies": _mock_companies_for(industry),
                    "industry_summary": (
                        f"The {industry} sector is seeing strong tailwinds from "
                        "AI adoption, supply-chain normalisation, and shifting "
                        "consumer demand. Mid-cap leaders are outperforming."
                    ),
                }
            )

        if "[intent=recommend]" in p:
            horizon = _extract_value(prompt, "horizon") or "1 year"
            risk = _extract_value(prompt, "risk") or "moderate"
            tickers = re.findall(r"ticker=([A-Z\.\-]+)", prompt)
            if not tickers:
                tickers = ["AAPL", "MSFT", "NVDA"]
            picks = [
                {
                    "ticker": tickers[0],
                    "stance": "BUY",
                    "conviction": "high",
                    "rationale": (
                        f"Strongest momentum and earnings revisions in the cohort; "
                        f"fits a {risk} {horizon} thesis on durable demand."
                    ),
                },
                {
                    "ticker": tickers[1] if len(tickers) > 1 else tickers[0],
                    "stance": "BUY",
                    "conviction": "medium",
                    "rationale": (
                        "Solid free-cash-flow growth and resilient margins; "
                        "a balanced second position alongside the top pick."
                    ),
                },
                {
                    "ticker": tickers[-1],
                    "stance": "HOLD",
                    "conviction": "medium",
                    "rationale": (
                        "Valuation already prices in much of the upside; wait "
                        "for a pullback before adding."
                    ),
                },
            ]
            return json.dumps(
                {
                    "summary": (
                        f"For a {risk} investor with a {horizon} horizon, the "
                        "research favours quality compounders with positive "
                        "earnings revisions over speculative names."
                    ),
                    "picks": picks,
                }
            )

        # Fallback — echo so we never crash.
        return json.dumps({"note": "mock-llm-fallback", "echo": prompt[:200]})


def _extract_json(text: str) -> Dict[str, Any]:
    """Best-effort JSON extraction from a model response."""
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.MULTILINE)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(0))
            except json.JSONDecodeError:
                pass
    return {"raw": text}


def _extract_value(prompt: str, key: str) -> str:
    m = re.search(rf"{key}=([^\n,\]]+)", prompt, flags=re.IGNORECASE)
    return m.group(1).strip() if m else ""


def _mock_companies_for(industry: str) -> List[Dict[str, str]]:
    industry_l = (industry or "").lower()
    catalog: Dict[str, List[Dict[str, str]]] = {
        "ai": [
            {"name": "NVIDIA Corp", "ticker": "NVDA"},
            {"name": "Microsoft", "ticker": "MSFT"},
            {"name": "Alphabet", "ticker": "GOOGL"},
            {"name": "Palantir Technologies", "ticker": "PLTR"},
        ],
        "semiconductor": [
            {"name": "NVIDIA Corp", "ticker": "NVDA"},
            {"name": "Taiwan Semiconductor", "ticker": "TSM"},
            {"name": "Advanced Micro Devices", "ticker": "AMD"},
            {"name": "ASML Holding", "ticker": "ASML"},
        ],
        "ev": [
            {"name": "Tesla", "ticker": "TSLA"},
            {"name": "BYD Company", "ticker": "BYDDY"},
            {"name": "Rivian Automotive", "ticker": "RIVN"},
            {"name": "Li Auto", "ticker": "LI"},
        ],
        "bank": [
            {"name": "JPMorgan Chase", "ticker": "JPM"},
            {"name": "Bank of America", "ticker": "BAC"},
            {"name": "HDFC Bank", "ticker": "HDB"},
            {"name": "Wells Fargo", "ticker": "WFC"},
        ],
        "pharma": [
            {"name": "Eli Lilly", "ticker": "LLY"},
            {"name": "Novo Nordisk", "ticker": "NVO"},
            {"name": "Pfizer", "ticker": "PFE"},
            {"name": "Merck", "ticker": "MRK"},
        ],
        "energy": [
            {"name": "ExxonMobil", "ticker": "XOM"},
            {"name": "Chevron", "ticker": "CVX"},
            {"name": "NextEra Energy", "ticker": "NEE"},
            {"name": "Shell", "ticker": "SHEL"},
        ],
    }
    for key, items in catalog.items():
        if key in industry_l:
            return items
    # Generic default.
    return [
        {"name": "Apple Inc", "ticker": "AAPL"},
        {"name": "Microsoft", "ticker": "MSFT"},
        {"name": "NVIDIA Corp", "ticker": "NVDA"},
        {"name": "Alphabet", "ticker": "GOOGL"},
    ]


# ---------------------------------------------------------------------------
# Factory
# ---------------------------------------------------------------------------


def get_llm() -> BaseChatModel:
    """Return a chat model — real OpenRouter-backed model or the mock."""
    settings = get_settings()
    if not settings.use_real_llm:
        return MockChatModel()

    # OpenRouter exposes an OpenAI-compatible API.
    if settings.llm_provider == "openrouter":
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(
            model=settings.llm_model,
            api_key=settings.openrouter_api_key,
            base_url=settings.openrouter_base_url,
            default_headers={
                "HTTP-Referer": settings.openrouter_http_referer,
                "X-Title": settings.openrouter_app_title,
            },
            temperature=0.2,
        )

    if settings.llm_provider == "openai":
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(model=settings.llm_model, temperature=0.2)

    raise ValueError(f"Unsupported LLM_PROVIDER: {settings.llm_provider}")
