from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from ashare_quant.data.csv_store import save_candles_csv
from ashare_quant.data.models import Candle


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Download A-share daily bars with akshare into local CSV cache.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--symbols", help="Comma-separated symbols, e.g. 600000,000001")
    group.add_argument("--all-market", action="store_true", help="Download all A-share symbols available from akshare.")
    parser.add_argument("--start", required=True, help="Start date YYYYMMDD")
    parser.add_argument("--end", required=True, help="End date YYYYMMDD")
    parser.add_argument("--output-dir", type=Path, default=Path("data/raw/daily"))
    parser.add_argument("--symbol-file", type=Path, help="Fallback/newline symbol file for --all-market when remote symbol list fails.")
    parser.add_argument("--adjust", default="qfq", choices=["", "qfq", "hfq"])
    return parser


def main(argv: list[str] | None = None, akshare_client: Any | None = None) -> int:
    args = build_parser().parse_args(argv)
    ak = akshare_client or _load_akshare()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    symbols = _resolve_symbols(args, ak)
    for symbol in symbols:
        raw = ak.stock_zh_a_hist(symbol=symbol, period="daily", start_date=args.start, end_date=args.end, adjust=args.adjust)
        candles = _rows_to_candles(symbol, raw)
        save_candles_csv(args.output_dir / f"{symbol}.csv", candles)
        print(f"saved {symbol}: {len(candles)} rows")
    return 0


def _resolve_symbols(args: argparse.Namespace, ak: Any) -> list[str]:
    if args.all_market:
        try:
            if not hasattr(ak, "stock_info_a_code_name"):
                raise RuntimeError("akshare client does not provide stock_info_a_code_name for --all-market")
            rows = ak.stock_info_a_code_name()
            records = rows.to_dict("records") if hasattr(rows, "to_dict") else list(rows)
            symbols = []
            for row in records:
                code = str(row.get("code") or row.get("代码") or row.get("symbol") or "").strip()
                if code:
                    symbols.append(code)
            if symbols:
                return symbols
        except Exception as exc:
            if not args.symbol_file:
                raise SystemExit(f"Failed to fetch all-market symbol list: {exc}. Provide --symbol-file as fallback.") from exc
        if args.symbol_file:
            symbols = _read_symbol_file(args.symbol_file)
            if symbols:
                return symbols
        raise SystemExit("No symbols returned for --all-market")
    return [item.strip() for item in args.symbols.split(",") if item.strip()]


def _read_symbol_file(path: Path) -> list[str]:
    symbols: list[str] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        code = line.strip().split(",")[0].strip()
        if code and not code.startswith("#"):
            symbols.append(code)
    return symbols


def _load_akshare() -> Any:
    try:
        import akshare as ak  # type: ignore
    except ImportError as exc:
        raise SystemExit("akshare is not installed. Install with: pip install akshare") from exc
    return ak


def _rows_to_candles(symbol: str, raw: Any) -> list[Candle]:
    records = raw.to_dict("records") if hasattr(raw, "to_dict") else list(raw)
    candles: list[Candle] = []
    for row in records:
        candles.append(
            Candle(
                date=str(row.get("日期") or row.get("date")),
                code=symbol,
                name=str(row.get("名称") or row.get("name") or symbol),
                open=float(row.get("开盘") or row.get("open")),
                high=float(row.get("最高") or row.get("high")),
                low=float(row.get("最低") or row.get("low")),
                close=float(row.get("收盘") or row.get("close")),
                volume=float(row.get("成交量") or row.get("volume") or 0.0),
                amount=float(row.get("成交额") or row.get("amount") or 0.0),
            )
        )
    return candles


if __name__ == "__main__":
    raise SystemExit(main())
