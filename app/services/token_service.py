from __future__ import annotations

from app.clients.ai import AIInsightProvider
from app.clients.coingecko import CoinGeckoClient
from app.core.exceptions import ExternalServiceError
from app.schemas.token import (
    MarketChartSummary,
    MarketDataSchema,
    ModelInfoSchema,
    TokenInsightRequest,
    TokenInsightResponse,
    TokenSchema,
)
from app.utils.logger import get_logger, log_extra
from app.utils.market_math import avg_daily_volume, summarize_prices_series

logger = get_logger(__name__)


class TokenInsightService:
    def __init__(self, *, coingecko: CoinGeckoClient, ai: AIInsightProvider) -> None:
        self._coingecko = coingecko
        self._ai = ai

    async def insight(self, token_id: str, req: TokenInsightRequest) -> TokenInsightResponse:
        coin = await self._coingecko.get_coin(token_id)
        market_data_raw = coin.get("market_data")
        if not isinstance(market_data_raw, dict):
            raise ExternalServiceError("CoinGecko", "missing market_data")

        vs = req.vs_currency.lower()
        md = MarketDataSchema(
            current_price_usd=float(market_data_raw.get("current_price", {}).get(vs) or 0.0),
            market_cap_usd=float(market_data_raw.get("market_cap", {}).get(vs) or 0.0),
            total_volume_usd=float(market_data_raw.get("total_volume", {}).get(vs) or 0.0),
            price_change_percentage_24h=float(
                market_data_raw.get("price_change_percentage_24h_in_currency", {}).get(vs) or 0.0
            ),
        )

        token = TokenSchema(
            id=str(coin.get("id", token_id)),
            symbol=str(coin.get("symbol", "")),
            name=str(coin.get("name", "")),
            market_data=md,
        )

        chart_blob: dict | None = None
        try:
            chart_blob = await self._coingecko.get_market_chart(
                token.id, vs_currency=vs, days=req.history_days
            )
        except Exception as e:  # noqa: BLE001
            logger.warning(
                "market_chart_optional_failed",
                extra=log_extra(token_id=token.id, err=str(e)),
            )

        chart_summary = None
        avg_vol = None
        if isinstance(chart_blob, dict):
            prices = chart_blob.get("prices")
            vols = chart_blob.get("total_volumes")
            if isinstance(prices, list):
                chart_summary = summarize_prices_series(
                    prices,  # type: ignore[arg-type]
                    window_days=req.history_days,
                    vs_currency=vs,
                )
            if isinstance(vols, list):
                avg_vol = avg_daily_volume(vols)  # type: ignore[arg-type]

        user_prompt = self._build_prompt(
            token=token,
            chart_summary=chart_summary,
            avg_daily_volume=avg_vol,
        )

        system = (
            "You are a disciplined crypto markets analyst. "
            "Return STRICT JSON with keys exactly: reasoning, sentiment. "
            "sentiment MUST be one of: Bullish, Bearish, Neutral (title case)."
        )

        insight = await self._ai.generate_insight_json(system=system, user=user_prompt)

        return TokenInsightResponse(
            token=token,
            insight=insight,
            model=ModelInfoSchema(provider=self._ai.provider_name, model=self._ai.model_name),
        )

    def _build_prompt(
        self,
        *,
        token: TokenSchema,
        chart_summary: MarketChartSummary | None,
        avg_daily_volume: float | None,
    ) -> str:
        parts: list[str] = [
            f"Token: {token.name} ({token.symbol.upper()})",
            f"CoinGecko id: {token.id}",
            "",
            "Spot / metadata snapshot (server-normalized to the requested vs currency where applicable):",
            f"- Current price: {token.market_data.current_price_usd}",
            f"- Market cap: {token.market_data.market_cap_usd}",
            f"- 24h volume: {token.market_data.total_volume_usd}",
            f"- 24h price change (%): {token.market_data.price_change_percentage_24h}",
        ]

        if chart_summary is not None:
            parts += [
                "",
                "Optional historical window (CoinGecko market_chart):",
                chart_summary.model_dump_json(),
            ]
        if avg_daily_volume is not None:
            parts += [
                "",
                f"Approx average of CoinGecko `total_volumes` samples in window: {avg_daily_volume}",
            ]

        parts += [
            "",
            "Task: Provide concise reasoning grounded in the numbers above, then classify sentiment.",
        ]
        return "\n".join(parts)
