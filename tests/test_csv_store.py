from pathlib import Path

from ashare_quant.data.csv_store import load_candles_csv, save_candles_csv
from ashare_quant.data.models import Candle


def test_save_and_load_candles_csv_roundtrip(tmp_path: Path):
    path = tmp_path / "600000.csv"
    candles = [
        Candle("2026-01-01", "600000", "浦发银行", 10, 10.5, 9.8, 10.2, 1000, amount=10200),
        Candle("2026-01-02", "600000", "浦发银行", 10.2, 10.8, 10.1, 10.7, 1200, amount=12840),
    ]

    save_candles_csv(path, candles)
    loaded = load_candles_csv(path)

    assert loaded == candles
