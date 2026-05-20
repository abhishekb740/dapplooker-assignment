from __future__ import annotations

from datetime import date
from typing import List

from pydantic import BaseModel, Field


class DailyPnL(BaseModel):
    date: str
    realized_pnl_usd: float = 0.0
    unrealized_pnl_usd: float = 0.0
    fees_usd: float = 0.0
    funding_usd: float = 0.0
    net_pnl_usd: float = 0.0
    equity_usd: float = 0.0


class PnLSummary(BaseModel):
    total_realized_usd: float = 0.0
    total_unrealized_usd: float = 0.0
    total_fees_usd: float = 0.0
    total_funding_usd: float = 0.0
    net_pnl_usd: float = 0.0


class Diagnostics(BaseModel):
    data_source: str = "hyperliquid_api"
    last_api_call: str
    notes: str = Field(
        default=(
            "Daily realized PnL, fees, and funding are aggregated by UTC calendar day from "
            "Hyperliquid ledger events. Unrealized PnL is a same-request snapshot total applied "
            "to the end date only; historical day-by-day MTM is not available from the public "
            "`info` API without reconstructing positions from full fill history."
        )
    )


class HyperliquidPnLResponse(BaseModel):
    wallet: str
    start: date
    end: date
    daily: List[DailyPnL]
    summary: PnLSummary
    diagnostics: Diagnostics
