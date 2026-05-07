from ashare_quant.data.models import Candle
from ashare_quant.strategies.trend_pullback import TrendPullbackStrategy


def _candles(closes, volumes=None):
    volumes = volumes or [1000.0] * len(closes)
    return [
        Candle(date=f"2026-01-{i + 1:02d}", code="600000", name="样例", open=close, high=close * 1.01, low=close * 0.99, close=close, volume=volumes[i])
        for i, close in enumerate(closes)
    ]


def test_trend_pullback_emits_watch_when_price_above_ma20_and_ma20_above_ma60():
    closes = [10 + i * 0.03 for i in range(60)] + [11.70, 11.68, 11.66, 11.72, 11.85]
    volumes = [1000.0] * 60 + [700.0, 650.0, 600.0, 850.0, 1800.0]
    strategy = TrendPullbackStrategy()

    signal = strategy.evaluate(_candles(closes, volumes))

    assert signal.action == "watch_buy"
    assert signal.reason == "trend_pullback_rebound"
    assert signal.buy_above > 0
    assert signal.stop_loss > 0
    assert signal.target_1 > signal.buy_above


def test_trend_pullback_rejects_downtrend():
    closes = [20 - i * 0.05 for i in range(65)]
    strategy = TrendPullbackStrategy()

    signal = strategy.evaluate(_candles(closes))

    assert signal.action == "skip"
    assert signal.reason == "not_uptrend"


def test_trend_pullback_rejects_low_volume_rebound():
    closes = [10 + i * 0.03 for i in range(60)] + [11.70, 11.68, 11.66, 11.72, 11.85]
    volumes = [1000.0] * 60 + [700.0, 650.0, 600.0, 850.0, 900.0]
    strategy = TrendPullbackStrategy(volume_ratio_min=1.2)

    signal = strategy.evaluate(_candles(closes, volumes))

    assert signal.action == "skip"
    assert signal.reason == "volume_not_confirmed"
