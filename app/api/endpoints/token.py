from __future__ import annotations

from fastapi import APIRouter, Body, Depends

from app.api.dependencies import get_token_insight_service
from app.schemas.token import TokenInsightRequest, TokenInsightResponse
from app.services.token_service import TokenInsightService

router = APIRouter()


@router.post("/{token_id}/insight", response_model=TokenInsightResponse)
async def token_insight(
    token_id: str,
    payload: TokenInsightRequest = Body(default_factory=TokenInsightRequest),
    service: TokenInsightService = Depends(get_token_insight_service),
) -> TokenInsightResponse:
    """
    Task 1: CoinGecko snapshot (+ optional market chart) + strict JSON AI insight.
    """
    return await service.insight(token_id=token_id, req=payload)
