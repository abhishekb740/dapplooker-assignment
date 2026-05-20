from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class TokenInsightRequest(BaseModel):
    vs_currency: str = Field(default="usd", min_length=1, max_length=16)
    history_days: int = Field(default=30, ge=1, le=365)


class MarketDataSchema(BaseModel):
    current_price_usd: float
    market_cap_usd: float
    total_volume_usd: float
    price_change_percentage_24h: float


class TokenSchema(BaseModel):
    id: str
    symbol: str
    name: str
    market_data: MarketDataSchema


Sentiment = Literal["Bullish", "Bearish", "Neutral"]


class InsightSchema(BaseModel):
    reasoning: str = Field(min_length=1)
    sentiment: Sentiment


class ModelInfoSchema(BaseModel):
    provider: str
    model: str


class TokenInsightResponse(BaseModel):
    source: Literal["coingecko"] = "coingecko"
    token: TokenSchema
    insight: InsightSchema
    model: ModelInfoSchema


class MarketChartSummary(BaseModel):
    """Compact derived stats from CoinGecko market_chart (optional enrichment)."""

    window_days: int
    vs_currency: str
    first_price: float | None = None
    last_price: float | None = None
    window_return_pct: float | None = None
    max_drawdown_pct: float | None = None
