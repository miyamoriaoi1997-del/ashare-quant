from __future__ import annotations

from collections import Counter
from dataclasses import replace

from ashare_quant.data.models import Candle


def enrich_dragon_leader_context(universe: dict[str, list[Candle]], limit_up_pct: float = 0.095) -> dict[str, list[Candle]]:
    enriched: dict[str, list[Candle]] = {}
    latest_by_code: dict[str, Candle] = {}
    for code, candles in universe.items():
        enriched_candles: list[Candle] = []
        streak = 0
        for index, candle in enumerate(candles):
            prev_close = candles[index - 1].close if index else candle.open
            is_limit_up = prev_close > 0 and candle.close / prev_close - 1 >= limit_up_pct
            streak = streak + 1 if is_limit_up else 0
            enriched_candle = replace(candle, limit_up=is_limit_up, limit_up_streak=streak)
            enriched_candles.append(enriched_candle)
        if enriched_candles:
            latest_by_code[code] = enriched_candles[-1]
        enriched[code] = enriched_candles

    sector_counts = Counter(
        candle.sector or "未分类"
        for candle in latest_by_code.values()
        if candle.limit_up
    )
    sector_order = sorted(
        {candle.sector or "未分类" for candle in latest_by_code.values()},
        key=lambda sector: (-sector_counts.get(sector, 0), sector),
    )
    sector_rank = {sector: rank for rank, sector in enumerate(sector_order, start=1)}

    final: dict[str, list[Candle]] = {}
    for code, candles in enriched.items():
        if not candles:
            final[code] = candles
            continue
        sector = candles[-1].sector or "未分类"
        final[code] = [
            replace(
                candle,
                sector_limit_up_count=sector_counts.get(candle.sector or "未分类", 0) if index == len(candles) - 1 else candle.sector_limit_up_count,
                sector_heat_rank=sector_rank.get(sector, 0) if index == len(candles) - 1 else candle.sector_heat_rank,
            )
            for index, candle in enumerate(candles)
        ]
    return final
