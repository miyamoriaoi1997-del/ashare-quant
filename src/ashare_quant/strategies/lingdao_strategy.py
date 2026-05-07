from __future__ import annotations

from dataclasses import dataclass

from ashare_quant.data.models import Candle, Signal


def _sma(values: list[float], window: int) -> float | None:
    if len(values) < window:
        return None
    return sum(values[-window:]) / window


@dataclass(frozen=True)
class DragonLeaderStrategy:
    ma_short: int = 5
    ma_mid: int = 20
    ma_long: int = 60
    volume_window: int = 20
    turnover_window: int = 20
    min_turnover: float = 50_000_000.0
    volume_ratio_min: float = 1.4
    breakout_lookback: int = 20
    pullback_tolerance: float = 0.03
    chase_limit_pct: float = 0.03
    stop_loss_pct: float = 0.04
    target_1_pct: float = 0.08
    target_2_pct: float = 0.15
    require_limit_up: bool = False
    min_limit_up_streak: int = 1
    min_sector_limit_ups: int = 0
    hot_sector_rank_max: int = 5

    def evaluate(self, candles: list[Candle]) -> Signal:
        required = max(self.ma_long, self.volume_window, self.turnover_window, self.breakout_lookback) + 1
        if len(candles) < required:
            return Signal('skip', 'not_enough_data')
        last = candles[-1]
        closes = [c.close for c in candles]
        volumes = [c.volume for c in candles]
        turnovers = [c.amount for c in candles]
        ma5 = _sma(closes, self.ma_short)
        ma20 = _sma(closes, self.ma_mid)
        ma60 = _sma(closes, self.ma_long)
        if ma5 is None or ma20 is None or ma60 is None:
            return Signal('skip', 'not_enough_data')
        if self.require_limit_up and last.limit_up_streak < self.min_limit_up_streak:
            return Signal('skip', 'no_limit_up_leader_evidence')
        if self.min_sector_limit_ups and last.sector_limit_up_count < self.min_sector_limit_ups:
            return Signal('skip', 'sector_not_hot')
        if not (last.close > ma20 > ma60):
            return Signal('skip', 'not_leader_structure')
        recent_high = max(c.high for c in candles[-self.breakout_lookback:])
        has_breakout_context = last.close >= recent_high * 0.98
        pulled_back = min(c.close for c in candles[-6:-1]) <= ma20 * (1 + self.pullback_tolerance)
        rebound = last.close > ma5 and last.close > candles[-2].close
        if not (has_breakout_context or pulled_back and rebound):
            return Signal('skip', 'pullback_not_confirmed')
        turnover_baseline = sum(turnovers[-self.turnover_window-1:-1]) / self.turnover_window
        if turnover_baseline <= 0 or last.amount < self.min_turnover:
            return Signal('skip', 'turnover_too_low')
        vol_baseline = sum(volumes[-self.volume_window-1:-1]) / self.volume_window
        if vol_baseline <= 0 or last.volume / vol_baseline < self.volume_ratio_min:
            return Signal('skip', 'volume_not_confirmed')
        if last.limit_up_streak >= self.min_limit_up_streak:
            reason = 'leader_limit_up_streak'
        elif last.close > candles[-2].close and last.close >= recent_high * (1 - self.pullback_tolerance):
            reason = 'leader_breakout_retest'
        else:
            reason = 'leader_pullback_rebound'
        buy_above = round(max(last.close, ma5) * 1.002, 3)
        stop_loss = round(min(ma20, buy_above * (1 - self.stop_loss_pct)), 3)
        score = self._score(last, ma5, ma20, ma60, last.amount, turnover_baseline, last.volume, vol_baseline)
        score += min(last.limit_up_streak * 8.0, 20.0)
        score += min(last.sector_limit_up_count * 4.0, 16.0)
        risk_level = self._risk_level(last)
        position_fraction = self._position_fraction(risk_level)
        return Signal('watch_buy', reason, buy_above=buy_above, stop_loss=stop_loss, target_1=round(buy_above * (1 + self.target_1_pct), 3), target_2=round(buy_above * (1 + self.target_2_pct), 3), position_fraction=position_fraction, score=min(score, 100.0), sector=last.sector, limit_up_streak=last.limit_up_streak, sector_limit_up_count=last.sector_limit_up_count, sector_heat_rank=last.sector_heat_rank, risk_level=risk_level)

    def _score(self, last: Candle, ma5: float, ma20: float, ma60: float, turnover: float, turnover_baseline: float, volume: float, volume_baseline: float) -> float:
        score = 0.0
        score += 20.0 if last.close > ma5 else 0.0
        score += 20.0 if last.close > ma20 else 0.0
        score += 15.0 if ma20 > ma60 else 0.0
        score += 15.0 if turnover_baseline > 0 and turnover / turnover_baseline >= self.volume_ratio_min else 0.0
        score += 15.0 if volume_baseline > 0 and volume / volume_baseline >= self.volume_ratio_min else 0.0
        score += 15.0 if last.amount >= self.min_turnover else 0.0
        return min(score, 100.0)

    def _risk_level(self, last: Candle) -> str:
        if last.limit_up_streak >= 3:
            return 'very_high'
        if last.limit_up_streak >= 2 or last.sector_limit_up_count >= 3:
            return 'high'
        return 'normal'

    def _position_fraction(self, risk_level: str) -> float:
        if risk_level == 'very_high':
            return 0.05
        if risk_level == 'high':
            return 0.08
        return 0.1
