from __future__ import annotations

from ashare_quant.data.models import Candle, Signal
from ashare_quant.strategies.trend_pullback import TrendPullbackStrategy


def sample_universe() -> dict[str, list[Candle]]:
    return {
        "600000": _make_stock("600000", "浦发样例", [10 + i * 0.03 for i in range(60)] + [11.70, 11.68, 11.66, 11.72, 11.85], [1000.0] * 60 + [700.0, 650.0, 600.0, 850.0, 1800.0]),
        "000001": _make_stock("000001", "平安样例", [20 - i * 0.05 for i in range(65)], [1000.0] * 65),
    }


def _make_stock(code: str, name: str, closes: list[float], volumes: list[float]) -> list[Candle]:
    return [
        Candle(date=f"2026-01-{i + 1:02d}", code=code, name=name, open=close, high=close * 1.02, low=close * 0.98, close=close, volume=volumes[i])
        for i, close in enumerate(closes)
    ]


def screen(
    universe: dict[str, list[Candle]],
    strategy: TrendPullbackStrategy,
    min_amount: float = 0.0,
    min_bars: int = 61,
) -> list[tuple[str, Signal]]:
    results: list[tuple[str, Signal]] = []
    for code, candles in universe.items():
        if len(candles) < min_bars:
            continue
        latest = candles[-1]
        if _is_blocked_stock(latest.name):
            continue
        if latest.amount and latest.amount < min_amount:
            continue
        signal = strategy.evaluate(candles)
        if signal.action == "watch_buy":
            results.append((code, signal))
    return results


def _is_blocked_stock(name: str) -> bool:
    upper = name.upper()
    return "ST" in upper or "退" in name
