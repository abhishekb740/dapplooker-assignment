from __future__ import annotations

from pydantic import Field, HttpUrl
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    APP_NAME: str = "Token & PnL Analytics API"
    ENVIRONMENT: str = "development"
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"

    HTTP_TIMEOUT_SECONDS: float = 20.0
    HTTP_MAX_RETRIES: int = 4

    COINGECKO_BASE_URL: HttpUrl = Field(default="https://api.coingecko.com/api/v3")
    HYPERLIQUID_BASE_URL: HttpUrl = Field(default="https://api.hyperliquid.xyz")

    AI_PROVIDER: str = "openai"
    AI_MODEL: str = "gpt-4o-mini"
    AI_API_KEY: str = Field(default="", description="OpenAI-compatible API key")
    AI_BASE_URL: str | None = None
    AI_MAX_RETRIES: int = 0

    EQUITY_START_USD: float = 10_000.0


settings = Settings()
