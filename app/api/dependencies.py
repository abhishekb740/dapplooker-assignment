from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends

from app.clients.ai import AIInsightProvider, get_default_ai_provider
from app.clients.coingecko import CoinGeckoClient
from app.clients.hyperliquid import HyperLiquidClient
from app.services.pnl_service import HyperliquidPnLService
from app.services.token_service import TokenInsightService


async def get_coingecko_client() -> AsyncIterator[CoinGeckoClient]:
    client = CoinGeckoClient()
    try:
        yield client
    finally:
        await client.aclose()


async def get_hyperliquid_client() -> AsyncIterator[HyperLiquidClient]:
    client = HyperLiquidClient()
    try:
        yield client
    finally:
        await client.aclose()


def get_ai_provider() -> AIInsightProvider:
    return get_default_ai_provider()


def get_token_insight_service(
    coingecko: Annotated[CoinGeckoClient, Depends(get_coingecko_client)],
    ai: Annotated[AIInsightProvider, Depends(get_ai_provider)],
) -> TokenInsightService:
    return TokenInsightService(coingecko=coingecko, ai=ai)


def get_hyperliquid_pnl_service(
    hl: Annotated[HyperLiquidClient, Depends(get_hyperliquid_client)],
) -> HyperliquidPnLService:
    return HyperliquidPnLService(hl=hl)

