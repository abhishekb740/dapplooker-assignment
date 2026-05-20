from __future__ import annotations

from statistics import mean

from app.schemas.token import MarketChartSummary


def summarize_prices_series(prices: list[list[float | int]], *, window_days: int, vs_currency: str) -> MarketChartSummary:
    """Derive simple window stats from CoinGecko `market_chart.prices` (ms, price)."""
    if not prices:
        return MarketChartSummary(window_days=window_days, vs_currency=vs_currency)

    ys = [float(p[1]) for p in prices if len(p) >= 2]
    if not ys:
        return MarketChartSummary(window_days=window_days, vs_currency=vs_currency)

    first = ys[0]
    last = ys[-1]
    window_return = ((last - first) / first * 100.0) if first else None

    peak = ys[0]
    max_dd = 0.0
    for y in ys:
        peak = max(peak, y)
        dd = (y - peak) / peak * 100.0 if peak else 0.0
        max_dd = min(max_dd, dd)

    return MarketChartSummary(
        window_days=window_days,
        vs_currency=vs_currency,
        first_price=first,
        last_price=last,
        window_return_pct=window_return,
        max_drawdown_pct=max_dd,
    )


def avg_daily_volume(volumes: list[list[float | int]]) -> float | None:
    if not volumes:
        return None
    vs = [float(v[1]) for v in volumes if len(v) >= 2]
    if not vs:
        return None
    return float(mean(vs))
