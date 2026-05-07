from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Quote:
    code: str
    name: str
    price: float
    timestamp: str = ""
    pct_chg: float = 0.0
    amount: float = 0.0
    turnover_rate: float = 0.0
    market_cap: float = 0.0
    main_force_score: float = 0.0
    main_force_tag: str = "unknown"
    risk_tag: str = "unverified"
    sector: str = ""
    limit_up: bool = False
    limit_up_streak: int = 0
    sector_limit_up_count: int = 0
    sector_heat_rank: int = 0
    risk_level: str = "normal"
    news_hotspots: tuple[str, ...] = ()
    news_hotspot_score: float = 0.0
    news_summary: str = ""


@dataclass(frozen=True)
class WatchItem:
    code: str
    buy_above: float
    stop_loss: float = 0.0
    target_1: float = 0.0
    target_2: float = 0.0
    position_fraction: float = 0.0
    holding: bool = False
    score: float = 0.0
    sector: str = ""
    limit_up_streak: int = 0
    sector_limit_up_count: int = 0
    sector_heat_rank: int = 0
    risk_level: str = "normal"


@dataclass(frozen=True)
class Alert:
    kind: str
    code: str
    price: float
    message: str
