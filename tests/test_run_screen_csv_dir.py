from pathlib import Path

from ashare_quant.cli.run_screen import main
from ashare_quant.data.csv_store import save_candles_csv
from ashare_quant.data.models import Candle


def _candles(code: str, name: str, closes: list[float], volumes: list[float], amount: float = 1_000_000):
    return [
        Candle(date=f"2026-01-{i + 1:02d}", code=code, name=name, open=close, high=close * 1.02, low=close * 0.98, close=close, volume=volumes[i], amount=amount)
        for i, close in enumerate(closes)
    ]


def test_run_screen_reads_local_csv_directory(tmp_path: Path):
    data_dir = tmp_path / "daily"
    data_dir.mkdir()
    closes = [10 + i * 0.03 for i in range(60)] + [11.70, 11.68, 11.66, 11.72, 11.85]
    volumes = [1000.0] * 60 + [700.0, 650.0, 600.0, 850.0, 1800.0]
    save_candles_csv(data_dir / "600000.csv", _candles("600000", "浦发银行", closes, volumes, amount=20_000_000))
    save_candles_csv(data_dir / "000001.csv", _candles("000001", "ST样例", closes, volumes, amount=20_000_000))
    output = tmp_path / "watchlist.md"

    code = main(["--data-dir", str(data_dir), "--output", str(output), "--min-amount", "1000000"])

    assert code == 0
    text = output.read_text(encoding="utf-8")
    assert "600000" in text
    assert "000001" not in text


def test_run_screen_filters_low_amount_stocks(tmp_path: Path):
    data_dir = tmp_path / "daily"
    data_dir.mkdir()
    closes = [10 + i * 0.03 for i in range(60)] + [11.70, 11.68, 11.66, 11.72, 11.85]
    volumes = [1000.0] * 65
    save_candles_csv(data_dir / "600000.csv", _candles("600000", "浦发银行", closes, volumes, amount=1000))
    output = tmp_path / "watchlist.md"

    code = main(["--data-dir", str(data_dir), "--output", str(output), "--min-amount", "1000000"])

    assert code == 0
    assert "今日无符合条件" in output.read_text(encoding="utf-8")
