from pathlib import Path

from ashare_quant.backtest.engine import BacktestConfig, run_backtest
from ashare_quant.data.models import Candle
from ashare_quant.strategies.lingdao_strategy import DragonLeaderStrategy


def _candles(closes, volumes, turnover, code='600000', name='龙头样例'):
    return [
        Candle(date=f'2026-01-{i+1:02d}', code=code, name=name, open=close, high=close*1.03, low=close*0.97, close=close, volume=volumes[i], amount=turnover[i])
        for i, close in enumerate(closes)
    ]


def test_dragon_leader_strategy_emits_watch_buy_on_strong_board_leader_pullback():
    closes = [10 + i*0.05 for i in range(70)] + [13.6, 13.5, 13.45, 13.55, 13.9]
    volumes = [1000.0] * 70 + [900.0, 800.0, 700.0, 950.0, 2200.0]
    turnover = [60000000.0] * len(closes)
    strategy = DragonLeaderStrategy()

    signal = strategy.evaluate(_candles(closes, volumes, turnover))

    assert signal.action == 'watch_buy'
    assert signal.reason in {'leader_pullback_rebound', 'leader_breakout_retest'}
    assert signal.score >= 80
    assert signal.buy_above > 0


def test_dragon_leader_strategy_rejects_low_turnover_or_nonleader():
    closes = [10 + i*0.02 for i in range(80)]
    volumes = [1000.0] * len(closes)
    turnover = [1000000.0] * len(closes)
    strategy = DragonLeaderStrategy(min_turnover=50_000_000)

    signal = strategy.evaluate(_candles(closes, volumes, turnover, code='000001', name='非龙头样例'))

    assert signal.action == 'skip'
    assert signal.reason in {'not_leader_structure', 'turnover_too_low'}


def test_dragon_leader_backtest_can_close_a_trade():
    closes = [10 + i*0.05 for i in range(70)] + [13.6, 13.5, 13.45, 13.55, 13.9, 15.1]
    volumes = [1000.0] * 70 + [900.0, 800.0, 700.0, 950.0, 2200.0, 2400.0]
    turnover = [60000000.0] * len(closes)
    result = run_backtest(_candles(closes, volumes, turnover), DragonLeaderStrategy(), BacktestConfig(initial_cash=100000, position_fraction=0.1))

    assert result.metrics['closed_trades'] >= 1
    assert result.metrics['win_rate'] >= 0.5
