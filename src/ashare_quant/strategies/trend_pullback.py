from __future__ import annotations

from dataclasses import dataclass

from ashare_quant.data.models import Candle, Signal


def sma(values: list[float], window: int) -> float | None:
    if len(values) < window:
        return None
    return sum(values[-window:]) / window


@dataclass(frozen=True)
class TrendPullbackStrategy:
    ma_short: int = 5
    ma_mid: int = 20
    ma_long: int = 60
    volume_window: int = 20
    volume_ratio_min: float = 1.2
    max_chase_pct: float = 0.03
    stop_loss_pct: float = 0.05
    target_1_pct: float = 0.08
    target_2_pct: float = 0.15
    position_fraction: float = 0.1

    def evaluate(self, candles: list[Candle]) -> Signal:
        required = max(self.ma_long, self.volume_window) + 1
        if len(candles) < required:
            return Signal("skip", "not_enough_data")
        closes = [c.close for c in candles]
        volumes = [c.volume for c in candles]
        last = candles[-1]
        ma5 = sma(closes, self.ma_short)
        ma20 = sma(closes, self.ma_mid)
        ma60 = sma(closes, self.ma_long)
        if ma5 is None or ma20 is None or ma60 is None:
            return Signal("skip", "not_enough_data")
        if not (last.close > ma20 > ma60):
            return Signal("skip", "not_uptrend")
        recent = closes[-6:-1]
        touched_mid = min(recent) <= ma20 * 1.03
        rebound = last.close > ma5
        if not (touched_mid and rebound):
            return Signal("skip", "pullback_not_rebounded")
        baseline = sum(volumes[-self.volume_window - 1 : -1]) / self.volume_window
        ratio = last.volume / baseline if baseline else 0.0
        if ratio < self.volume_ratio_min:
            return Signal("skip", "volume_not_confirmed")
        buy_above = round(max(last.close, ma5) * 1.002, 3)
        stop_loss = round(min(ma20, buy_above * (1 - self.stop_loss_pct)), 3)
        return Signal(
            "watch_buy",
            "trend_pullback_rebound",
            buy_above=buy_above,
            stop_loss=stop_loss,
            target_1=round(buy_above * (1 + self.target_1_pct), 3),
            target_2=round(buy_above * (1 + self.target_2_pct), 3),
            position_fraction=self.position_fraction,
        )
