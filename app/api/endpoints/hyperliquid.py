from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, Query

from app.api.dependencies import get_hyperliquid_pnl_service
from app.schemas.hyperliquid import HyperliquidPnLResponse
from app.services.pnl_service import HyperliquidPnLService

router = APIRouter()


@router.get("/{wallet}/pnl", response_model=HyperliquidPnLResponse)
async def wallet_daily_pnl(
    wallet: str,
    start: date = Query(..., description="Inclusive UTC start date (YYYY-MM-DD)."),
    end: date = Query(..., description="Inclusive UTC end date (YYYY-MM-DD)."),
    service: HyperliquidPnLService = Depends(get_hyperliquid_pnl_service),
) -> HyperliquidPnLResponse:
    """
    Task 2: Hyperliquid wallet activity aggregated into daily PnL rows.
    """
    return await service.daily_pnl(wallet=wallet, start=start, end=end)
