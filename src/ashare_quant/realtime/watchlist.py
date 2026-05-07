from __future__ import annotations

import json
from pathlib import Path

from ashare_quant.realtime.models import WatchItem


def load_watch_items(path: str | Path) -> list[WatchItem]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    items = []
    for row in payload.get("items", []):
        items.append(WatchItem(
            code=str(row["code"]),
            buy_above=float(row["buy_above"]),
            stop_loss=float(row["stop_loss"]),
            target_1=float(row["target_1"]),
            target_2=float(row["target_2"]),
            position_fraction=float(row.get("position_fraction") or 0.0),
            holding=bool(row.get("holding", False)),
        ))
    return items
