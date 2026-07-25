"""
Application configuration using pydantic-settings.

WHY THIS FILE EXISTS:
    Centralizes all configuration in one strongly-typed class. Values come from
    environment variables (loaded from .env in development). Every other module
    imports `get_settings()` instead of reading os.environ directly.

RESPONSIBILITIES:
    - Parse and validate environment variables at startup
    - Provide typed access to all configuration values
    - Fail fast with clear error messages if required config is missing

DESIGN DECISIONS:
    - pydantic-settings validates types at import time (not at first use)
    - @lru_cache ensures we parse .env only once
    - Nested model for LLM config keeps related settings grouped
"""

from __future__ import annotations

import json
from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application-wide settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ---------- Application ----------
    app_name: str = "multi-agent-ai"
    app_env: Literal["development", "staging", "production"] = "development"
    app_debug: bool = True
    log_level: str = "INFO"

    # ---------- FastAPI ----------
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_cors_origins: list[str] = Field(
        default=["http://localhost:3000", "http://localhost:5173"]
    )

    @field_validator("api_cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, v: str | list[str]) -> list[str]:
        """Accept both JSON string and list for CORS origins."""
        if isinstance(v, str):
            return json.loads(v)
        return v

    # ---------- PostgreSQL ----------
    postgres_user: str = "agent_user"
    postgres_password: str = "agent_password_change_me"
    postgres_db: str = "agent_db"
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    database_url: str = ""

    @property
    def effective_database_url(self) -> str:
        """Build database URL from components if not explicitly set."""
        if self.database_url:
            return self.database_url
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    # ---------- Redis ----------
    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_url: str = ""

    @property
    def effective_redis_url(self) -> str:
        """Build Redis URL from components if not explicitly set."""
        if self.redis_url:
            return self.redis_url
        return f"redis://{self.redis_host}:{self.redis_port}/0"

    # ---------- Celery ----------
    celery_broker_url: str = ""
    celery_result_backend: str = ""

    @property
    def effective_celery_broker_url(self) -> str:
        if self.celery_broker_url:
            return self.celery_broker_url
        return f"redis://{self.redis_host}:{self.redis_port}/1"

    @property
    def effective_celery_result_backend(self) -> str:
        if self.celery_result_backend:
            return self.celery_result_backend
        return f"redis://{self.redis_host}:{self.redis_port}/2"

    # ---------- LLM ----------
    llm_provider: Literal["openai", "groq"] = "groq"
    openai_api_key: str = ""
    groq_api_key: str = ""
    llm_model: str = "llama-3.3-70b-versatile"
    llm_temperature: float = 0.7
    llm_max_tokens: int = 4096

    # ---------- Tools ----------
    weather_api_base_url: str = "https://api.open-meteo.com/v1"
    search_max_results: int = 5


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """
    Cached settings singleton.

    Returns the same Settings instance on every call to avoid
    re-parsing environment variables.
    """
    return Settings()
