from __future__ import annotations

from typing import Any

import httpx

from app.clients.base import BaseHttpClient
from app.core.config import settings
from app.core.exceptions import ExternalServiceError, ResourceNotFoundError


class CoinGeckoClient(BaseHttpClient):
    def __init__(self) -> None:
        super().__init__(base_url=str(settings.COINGECKO_BASE_URL))

    async def get_coin(self, coin_id: str) -> dict[str, Any]:
        url = f"/coins/{coin_id}"
        params = {
            "localization": "false",
            "tickers": "false",
            "market_data": "true",
            "community_data": "false",
            "developer_data": "false",
            "sparkline": "false",
        }
        try:
            resp = await self._request("GET", url, params=params, json_body=None, service_name="coingecko")
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                raise ResourceNotFoundError(f"CoinGecko token '{coin_id}'") from e
            raise ExternalServiceError("CoinGecko", f"HTTP {e.response.status_code}") from e
        data = resp.json()
        if not isinstance(data, dict):
            raise ExternalServiceError("CoinGecko", "unexpected JSON shape")
        return data

    async def get_market_chart(self, coin_id: str, *, vs_currency: str, days: int) -> dict[str, Any]:
        url = f"/coins/{coin_id}/market_chart"
        params = {"vs_currency": vs_currency, "days": str(days)}
        try:
            resp = await self._request("GET", url, params=params, json_body=None, service_name="coingecko")
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                raise ResourceNotFoundError(f"CoinGecko token '{coin_id}'") from e
            raise ExternalServiceError("CoinGecko", f"HTTP {e.response.status_code}") from e
        data = resp.json()
        if not isinstance(data, dict):
            raise ExternalServiceError("CoinGecko", "unexpected JSON shape")
        return data
