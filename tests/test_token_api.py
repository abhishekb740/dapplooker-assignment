from __future__ import annotations

import httpx
import pytest
import respx

from app.api.dependencies import get_ai_provider
from app.clients.ai import AIInsightProvider
from app.core.config import settings
from app.main import app
from app.schemas.token import InsightSchema


class _FakeAI(AIInsightProvider):
    @property
    def provider_name(self) -> str:
        return "fake"

    @property
    def model_name(self) -> str:
        return "fake-model"

    async def generate_insight_json(self, *, system: str, user: str) -> InsightSchema:
        return InsightSchema(reasoning="Test reasoning.", sentiment="Neutral")


@respx.mock
@pytest.mark.asyncio
async def test_token_insight_happy_path(http_client: httpx.AsyncClient) -> None:
    app.dependency_overrides[get_ai_provider] = lambda: _FakeAI()

    base = str(settings.COINGECKO_BASE_URL).rstrip("/")
    coin_json = {
        "id": "chainlink",
        "symbol": "link",
        "name": "Chainlink",
        "market_data": {
            "current_price": {"usd": 7.23},
            "market_cap": {"usd": 3500000000},
            "total_volume": {"usd": 120000000},
            "price_change_percentage_24h_in_currency": {"usd": -1.2},
        },
    }
    chart_json = {
        "prices": [[0, 6.0], [1, 7.23]],
        "total_volumes": [[0, 1000000], [1, 120000000]],
    }

    respx.get(f"{base}/coins/chainlink").mock(return_value=httpx.Response(200, json=coin_json))
    respx.get(f"{base}/coins/chainlink/market_chart").mock(return_value=httpx.Response(200, json=chart_json))

    resp = await http_client.post(
        "/api/token/chainlink/insight",
        json={"vs_currency": "usd", "history_days": 30},
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["token"]["id"] == "chainlink"
    assert data["insight"]["sentiment"] == "Neutral"
    assert data["model"]["provider"] == "fake"
    assert data["model"]["model"] == "fake-model"


@respx.mock
@pytest.mark.asyncio
async def test_token_insight_coingecko_404(http_client: httpx.AsyncClient) -> None:
    app.dependency_overrides[get_ai_provider] = lambda: _FakeAI()
    base = str(settings.COINGECKO_BASE_URL).rstrip("/")
    respx.get(f"{base}/coins/not-real").mock(return_value=httpx.Response(404, json={}))

    resp = await http_client.post("/api/token/not-real/insight", json={})
    assert resp.status_code == 404
