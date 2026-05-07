from __future__ import annotations

import csv
from pathlib import Path

from ashare_quant.data.models import Candle

_FIELDS = ["date", "code", "name", "open", "high", "low", "close", "volume", "amount", "sector"]


def save_candles_csv(path: str | Path, candles: list[Candle]) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=_FIELDS)
        writer.writeheader()
        for candle in candles:
            writer.writerow({field: getattr(candle, field) for field in _FIELDS})


def load_candles_csv(path: str | Path) -> list[Candle]:
    with Path(path).open("r", encoding="utf-8", newline="") as handle:
        rows = csv.DictReader(handle)
        return [
            Candle(
                date=row["date"],
                code=row["code"],
                name=row["name"],
                open=float(row["open"]),
                high=float(row["high"]),
                low=float(row["low"]),
                close=float(row["close"]),
                volume=float(row["volume"]),
                amount=float(row.get("amount") or 0.0),
                sector=row.get("sector") or "",
            )
            for row in rows
        ]


def load_universe_from_dir(data_dir: str | Path) -> dict[str, list[Candle]]:
    universe: dict[str, list[Candle]] = {}
    for path in sorted(Path(data_dir).glob("*.csv")):
        candles = load_candles_csv(path)
        if candles:
            universe[candles[-1].code] = candles
    return universe
