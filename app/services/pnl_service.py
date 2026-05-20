from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from typing import Any

from app.clients.hyperliquid import HyperLiquidClient
from app.core.config import settings
from app.core.exceptions import ValidationDomainError
from app.schemas.hyperliquid import DailyPnL, Diagnostics, HyperliquidPnLResponse, PnLSummary
from app.utils.wallet import assert_valid_evm_address


def _to_float(value: object) -> float:
    if value is None:
        return 0.0
    if isinstance(value, bool):
        return float(value)
    if isinstance(value, (int, float)):
        return float(value)
    try:
        return float(str(value))
    except ValueError:
        return 0.0


def _utc_day_start_ms(d: date) -> int:
    dt = datetime(d.year, d.month, d.day, tzinfo=UTC)
    return int(dt.timestamp() * 1000)


def _utc_day_end_ms(d: date) -> int:
    dt = datetime(d.year, d.month, d.day, tzinfo=UTC) + timedelta(days=1) - timedelta(milliseconds=1)
    return int(dt.timestamp() * 1000)


def _ms_to_utc_date(ts_ms: int) -> date:
    return datetime.fromtimestamp(ts_ms / 1000.0, tz=UTC).date()


@dataclass(frozen=True)
class _Agg:
    realized: float = 0.0
    fees: float = 0.0
    funding: float = 0.0


class HyperliquidPnLService:
    def __init__(self, *, hl: HyperLiquidClient) -> None:
        self._hl = hl

    async def daily_pnl(self, wallet: str, start: date, end: date) -> HyperliquidPnLResponse:
        try:
            w = assert_valid_evm_address(wallet)
        except ValueError as e:
            raise ValidationDomainError("wallet must be a 0x-prefixed 40-hex EVM address") from e

        if start > end:
            raise ValidationDomainError("start must be on or before end")

        start_ms = _utc_day_start_ms(start)
        end_ms = _utc_day_end_ms(end)

        last_api_call = datetime.now(tz=UTC).isoformat().replace("+00:00", "Z")

        fills = await self._hl.user_fills(w)
        funding = await self._hl.user_funding(w)
        clearing = await self._hl.clearinghouse_state(w)

        agg_by_day: dict[date, _Agg] = defaultdict(_Agg)

        for fill in fills:
            ts = int(fill.get("time", 0) or 0)
            if ts < start_ms or ts > end_ms:
                continue
            d = _ms_to_utc_date(ts)
            a = agg_by_day[d]
            agg_by_day[d] = _Agg(
                realized=a.realized + _to_float(fill.get("closedPnl")),
                fees=a.fees + _to_float(fill.get("fee")),
                funding=a.funding,
            )

        for fund in funding:
            ts = int(fund.get("time", 0) or 0)
            if ts < start_ms or ts > end_ms:
                continue
            d = _ms_to_utc_date(ts)
            a = agg_by_day[d]
            agg_by_day[d] = _Agg(
                realized=a.realized,
                fees=a.fees,
                funding=a.funding + _to_float(fund.get("usdc")),
            )

        unrealized_snapshot_total = _extract_total_unrealized(clearing)

        daily: list[DailyPnL] = []
        equity = float(settings.EQUITY_START_USD)

        cur = start
        while cur <= end:
            a = agg_by_day.get(cur, _Agg())
            unrealized = 0.0
            if cur == end:
                unrealized = unrealized_snapshot_total

            net = a.realized + unrealized - a.fees + a.funding
            equity += net

            daily.append(
                DailyPnL(
                    date=cur.isoformat(),
                    realized_pnl_usd=round(a.realized, 6),
                    unrealized_pnl_usd=round(unrealized, 6),
                    fees_usd=round(a.fees, 6),
                    funding_usd=round(a.funding, 6),
                    net_pnl_usd=round(net, 6),
                    equity_usd=round(equity, 6),
                )
            )
            cur = cur + timedelta(days=1)

        summary = PnLSummary(
            total_realized_usd=round(sum(d.realized_pnl_usd for d in daily), 6),
            total_unrealized_usd=round(sum(d.unrealized_pnl_usd for d in daily), 6),
            total_fees_usd=round(sum(d.fees_usd for d in daily), 6),
            total_funding_usd=round(sum(d.funding_usd for d in daily), 6),
            net_pnl_usd=round(sum(d.net_pnl_usd for d in daily), 6),
        )

        return HyperliquidPnLResponse(
            wallet=w,
            start=start,
            end=end,
            daily=daily,
            summary=summary,
            diagnostics=Diagnostics(last_api_call=last_api_call),
        )


def _extract_total_unrealized(clearing: dict[str, Any]) -> float:
    total = 0.0
    positions = clearing.get("assetPositions")
    if not isinstance(positions, list):
        return total
    for ap in positions:
        if not isinstance(ap, dict):
            continue
        pos = ap.get("position")
        if not isinstance(pos, dict):
            continue
        total += _to_float(pos.get("unrealizedPnl"))
    return total
