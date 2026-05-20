from __future__ import annotations

from typing import Any

import httpx

from app.clients.base import BaseHttpClient
from app.core.config import settings
from app.core.exceptions import ExternalServiceError


class HyperLiquidClient(BaseHttpClient):
    """Hyperliquid public `info` API (POST /info)."""

    def __init__(self) -> None:
        super().__init__(base_url=str(settings.HYPERLIQUID_BASE_URL))

    async def post_info(self, payload: dict[str, Any]) -> Any:
        try:
            resp = await self._request("POST", "/info", json_body=payload, service_name="hyperliquid")
        except httpx.HTTPStatusError as e:
            raise ExternalServiceError("Hyperliquid", f"HTTP {e.response.status_code}") from e
        return resp.json()

    async def user_fills(self, wallet: str) -> list[dict[str, Any]]:
        data = await self.post_info({"type": "userFills", "user": wallet})
        if data is None:
            return []
        if not isinstance(data, list):
            raise ExternalServiceError("Hyperliquid", "userFills: expected list")
        return [x for x in data if isinstance(x, dict)]

    async def user_funding(self, wallet: str) -> list[dict[str, Any]]:
        data = await self.post_info({"type": "userFunding", "user": wallet})
        if data is None:
            return []
        if not isinstance(data, list):
            # Some deployments may return objects; normalize to empty to avoid crashing.
            return []
        return [x for x in data if isinstance(x, dict)]

    async def clearinghouse_state(self, wallet: str) -> dict[str, Any]:
        data = await self.post_info({"type": "clearinghouseState", "user": wallet})
        if not isinstance(data, dict):
            raise ExternalServiceError("Hyperliquid", "clearinghouseState: expected object")
        return data
