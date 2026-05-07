from ashare_quant.data.models import Candle
from ashare_quant.strategies.dragon_leader_context import enrich_dragon_leader_context
from ashare_quant.strategies.lingdao_strategy import DragonLeaderStrategy


def _make(code: str, name: str, closes: list[float], *, sector: str, amounts: list[float] | None = None) -> list[Candle]:
    amounts = amounts or [60_000_000.0] * len(closes)
    return [
        Candle(
            date=f"2026-02-{index + 1:02d}",
            code=code,
            name=name,
            open=closes[index - 1] if index else closes[index] * 0.99,
            high=close * 1.01,
            low=close * 0.97,
            close=close,
            volume=1_000.0 + index * 20,
            amount=amounts[index],
            sector=sector,
        )
        for index, close in enumerate(closes)
    ]


def test_enrich_dragon_leader_context_counts_limit_up_streak_and_sector_heat():
    universe = {
        "600001": _make("600001", "算力龙头", [10.0, 11.0, 12.1, 13.31], sector="算力"),
        "600002": _make("600002", "算力跟风", [8.0, 8.8, 8.5, 9.35], sector="算力"),
        "000001": _make("000001", "银行样例", [10.0, 10.2, 10.25, 10.3], sector="银行"),
    }

    enriched = enrich_dragon_leader_context(universe)

    leader = enriched["600001"][-1]
    follower = enriched["600002"][-1]
    bank = enriched["000001"][-1]
    assert leader.limit_up is True
    assert leader.limit_up_streak == 3
    assert leader.sector_limit_up_count == 2
    assert leader.sector_heat_rank == 1
    assert follower.sector_limit_up_count == 2
    assert bank.sector_limit_up_count == 0
    assert bank.sector_heat_rank == 2


def test_dragon_leader_strategy_prefers_real_limit_up_leader_over_plain_trend():
    candles = _make("600001", "算力龙头", [10 + i * 0.05 for i in range(68)] + [14.74, 16.21, 17.83], sector="算力")
    enriched = enrich_dragon_leader_context({"600001": candles})["600001"]
    strategy = DragonLeaderStrategy(require_limit_up=True, min_sector_limit_ups=1, volume_ratio_min=1.0)

    signal = strategy.evaluate(enriched)

    assert signal.action == "watch_buy"
    assert signal.reason == "leader_limit_up_streak"
    assert signal.limit_up_streak == 3
    assert signal.sector == "算力"
    assert signal.sector_limit_up_count == 1
    assert signal.risk_level in {"high", "very_high"}
    assert signal.position_fraction <= 0.08


def test_dragon_leader_strategy_rejects_weak_sector_when_required():
    candles = _make("000001", "银行样例", [10 + i * 0.03 for i in range(68)] + [12.2, 12.3, 12.4], sector="银行")
    enriched = enrich_dragon_leader_context({"000001": candles})["000001"]
    strategy = DragonLeaderStrategy(require_limit_up=True, min_sector_limit_ups=1, volume_ratio_min=1.0)

    signal = strategy.evaluate(enriched)

    assert signal.action == "skip"
    assert signal.reason == "no_limit_up_leader_evidence"
