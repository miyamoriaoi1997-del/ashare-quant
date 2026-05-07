from ashare_quant.backtest.engine import BacktestConfig, run_backtest
from ashare_quant.data.models import Candle
from ashare_quant.strategies.trend_pullback import TrendPullbackStrategy


def test_backtest_closes_position_on_take_profit_and_reports_metrics():
    candles = []
    closes = [10 + i * 0.03 for i in range(60)] + [11.70, 11.68, 11.66, 11.72, 11.85, 12.60, 12.70]
    volumes = [1000.0] * 60 + [700.0, 650.0, 600.0, 850.0, 1800.0, 1900.0, 1900.0]
    for i, close in enumerate(closes):
        candles.append(Candle(date=f"2026-01-{i + 1:02d}", code="600000", name="样例", open=close, high=close * 1.02, low=close * 0.99, close=close, volume=volumes[i]))

    result = run_backtest(candles, TrendPullbackStrategy(), BacktestConfig(initial_cash=10000, position_fraction=0.2))

    assert result.trades
    assert result.metrics["closed_trades"] >= 1
    assert result.metrics["win_rate"] == 1.0
    assert result.metrics["total_return"] > 0


def test_backtest_uses_t_plus_one_before_exit():
    candles = []
    closes = [10 + i * 0.03 for i in range(60)] + [11.70, 11.68, 11.66, 11.72, 11.85, 11.00, 10.90]
    volumes = [1000.0] * 60 + [700.0, 650.0, 600.0, 850.0, 1800.0, 1900.0, 1900.0]
    for i, close in enumerate(closes):
        candles.append(Candle(date=f"2026-01-{i + 1:02d}", code="600000", name="样例", open=close, high=close * 1.01, low=close * 0.98, close=close, volume=volumes[i]))

    result = run_backtest(candles, TrendPullbackStrategy(), BacktestConfig(initial_cash=10000, position_fraction=0.2))

    assert result.metrics["closed_trades"] == 1
    assert result.trades[0].sell_date != result.trades[0].buy_date
