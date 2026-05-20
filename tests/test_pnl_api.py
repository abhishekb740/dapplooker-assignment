from __future__ import annotations

import json
from datetime import UTC, datetime

import httpx
import pytest
import respx

from app.core.config import settings


def _hl_info_handler(request: httpx.Request) -> httpx.Response:
    body = json.loads(request.content.decode("utf-8"))
    t = body.get("type")
    ts_ms = int(datetime(2025, 9, 3, 12, 0, tzinfo=UTC).timestamp() * 1000)
    if t == "userFills":
        return httpx.Response(
            200,
            json=[
                {
                    "time": ts_ms,
                    "closedPnl": "120.5",
                    "fee": "2.1",
                }
            ],
        )
    if t == "userFunding":
        return httpx.Response(200, json=[{"time": ts_ms, "usdc": "-0.5"}])
    if t == "clearinghouseState":
        return httpx.Response(
            200,
            json={"assetPositions": [{"position": {"unrealizedPnl": "-15.3"}}]},
        )
    return httpx.Response(400, json={"error": f"unexpected type {t}"})


@respx.mock
@pytest.mark.asyncio
async def test_hyperliquid_pnl_happy_path(http_client: httpx.AsyncClient) -> None:
    base = str(settings.HYPERLIQUID_BASE_URL).rstrip("/")
    respx.post(f"{base}/info").mock(side_effect=_hl_info_handler)

    wallet = "0x" + "a" * 40
    resp = await http_client.get(
        f"/api/hyperliquid/{wallet}/pnl",
        params={"start": "2025-09-01", "end": "2025-09-03"},
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["wallet"] == wallet
    assert data["diagnostics"]["data_source"] == "hyperliquid_api"

    days = {row["date"]: row for row in data["daily"]}
    assert "2025-09-01" in days
    assert "2025-09-03" in days

    end = days["2025-09-03"]
    assert end["realized_pnl_usd"] == 120.5
    assert end["fees_usd"] == 2.1
    assert end["funding_usd"] == -0.5
    assert end["unrealized_pnl_usd"] == -15.3
    expected_net = 120.5 + (-15.3) - 2.1 + (-0.5)
    assert end["net_pnl_usd"] == pytest.approx(expected_net)


@pytest.mark.asyncio
async def test_hyperliquid_invalid_wallet(http_client: httpx.AsyncClient) -> None:
    resp = await http_client.get(
        "/api/hyperliquid/not-a-wallet/pnl",
        params={"start": "2025-09-01", "end": "2025-09-03"},
    )
    assert resp.status_code == 422
