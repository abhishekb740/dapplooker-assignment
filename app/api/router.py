from __future__ import annotations

from fastapi import APIRouter

from app.api.endpoints import hyperliquid, token

api_router = APIRouter()
api_router.include_router(token.router, prefix="/token", tags=["token"])
api_router.include_router(hyperliquid.router, prefix="/hyperliquid", tags=["hyperliquid"])
