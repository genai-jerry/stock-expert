"""Centralized configuration sourced from environment variables.

All external integrations (LLM, Tavily, xAI, Zerodha) are gated behind
USE_REAL_* flags so the system runs end-to-end on mocks out of the box.
"""

from __future__ import annotations

from functools import lru_cache
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ---------- LLM ----------
    use_real_llm: bool = False
    llm_provider: str = "openrouter"
    llm_model: str = "anthropic/claude-3.5-sonnet"
    openrouter_api_key: str = ""
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    openrouter_http_referer: str = "http://localhost:5173"
    openrouter_app_title: str = "Stock Research Agent"

    # ---------- Tavily ----------
    use_real_tavily: bool = False
    tavily_api_key: str = ""

    # ---------- xAI ----------
    use_real_xai: bool = False
    xai_api_key: str = ""
    xai_model: str = "grok-2-latest"
    xai_base_url: str = "https://api.x.ai/v1"

    # ---------- Zerodha ----------
    use_real_zerodha: bool = False
    kite_api_key: str = ""
    kite_access_token: str = ""

    # ---------- Server ----------
    host: str = "0.0.0.0"
    port: int = 8000
    cors_origins: str = (
        "http://localhost:5173,http://127.0.0.1:5173,"
        "http://localhost:5174,http://127.0.0.1:5174"
    )

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
