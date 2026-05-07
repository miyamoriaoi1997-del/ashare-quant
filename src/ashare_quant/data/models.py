from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Candle:
    date: str
    code: str
    name: str
    open: float
    high: float
    low: float
    close: float
    volume: float
    amount: float = 0.0
    sector: str = ""
    limit_up: bool = False
    limit_up_streak: int = 0
    sector_limit_up_count: int = 0
    sector_heat_rank: int = 0
    risk_level: str = "normal"


@dataclass(frozen=True)
class Signal:
    action: str
    reason: str
    buy_above: float = 0.0
    stop_loss: float = 0.0
    target_1: float = 0.0
    target_2: float = 0.0
    position_fraction: float = 0.0
    score: float = 0.0
    sector: str = ""
    limit_up_streak: int = 0
    sector_limit_up_count: int = 0
    sector_heat_rank: int = 0
    risk_level: str = "normal"
