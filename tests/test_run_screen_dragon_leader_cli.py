from pathlib import Path

from ashare_quant.cli.run_screen import main
from ashare_quant.data.csv_store import save_candles_csv
from ashare_quant.data.models import Candle


def _leader_candles() -> list[Candle]:
    closes = [10 + i * 0.05 for i in range(68)] + [14.74, 16.21, 17.83]
    return [
        Candle(
            date=f"2026-03-{index + 1:02d}",
            code="600001",
            name="算力龙头",
            open=closes[index - 1] if index else closes[index] * 0.99,
            high=close * 1.01,
            low=close * 0.97,
            close=close,
            volume=1_000.0 + index * 20,
            amount=80_000_000.0,
            sector="算力",
        )
        for index, close in enumerate(closes)
    ]


def test_run_screen_dragon_leader_writes_sector_and_risk_fields(tmp_path: Path):
    data_dir = tmp_path / "daily"
    save_candles_csv(data_dir / "600001.csv", _leader_candles())
    output = tmp_path / "dragon.md"
    json_output = tmp_path / "dragon.json"

    code = main([
        "--data-dir", str(data_dir),
        "--strategy", "dragon-leader",
        "--dragon-require-limit-up",
        "--dragon-min-sector-limit-ups", "1",
        "--min-amount", "50000000",
        "--output", str(output),
        "--json-output", str(json_output),
    ])

    assert code == 0
    text = output.read_text(encoding="utf-8")
    payload = json_output.read_text(encoding="utf-8")
    assert "龙头战法" in text
    assert "板块：`算力`" in text
    assert "连板高度：`3`" in text
    assert "风险等级：`very_high`" in text
    assert '"sector": "算力"' in payload
    assert '"limit_up_streak": 3' in payload
