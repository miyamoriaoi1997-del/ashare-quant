from __future__ import annotations

import argparse
from pathlib import Path

from ashare_quant.data.csv_store import load_universe_from_dir
from ashare_quant.reports.json_plan import watchlist_to_json
from ashare_quant.reports.watchlist import render_watchlist
from ashare_quant.screening.screener import sample_universe, screen
from ashare_quant.strategies.dragon_leader_context import enrich_dragon_leader_context
from ashare_quant.strategies.lingdao_strategy import DragonLeaderStrategy
from ashare_quant.strategies.trend_pullback import TrendPullbackStrategy


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate A-share manual trading watchlist.")
    parser.add_argument("--sample", action="store_true", help="Use deterministic built-in sample data.")
    parser.add_argument("--data-dir", type=Path, help="Directory containing per-symbol daily CSV files.")
    parser.add_argument("--min-amount", type=float, default=10_000_000.0, help="Minimum latest daily amount filter.")
    parser.add_argument("--output", type=Path, default=Path("reports/watchlist.md"), help="Markdown report path.")
    parser.add_argument("--json-output", type=Path, help="Optional machine-readable JSON watch plan path.")
    parser.add_argument("--strategy", choices=("trend-pullback", "dragon-leader"), default="trend-pullback", help="Screening strategy.")
    parser.add_argument("--dragon-require-limit-up", action="store_true", help="Dragon leader mode: require limit-up streak evidence.")
    parser.add_argument("--dragon-min-sector-limit-ups", type=int, default=0, help="Dragon leader mode: minimum same-sector limit-up count.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.sample:
        universe = sample_universe()
    elif args.data_dir:
        universe = load_universe_from_dir(args.data_dir)
    else:
        raise SystemExit("Use --sample or --data-dir for MVP screening.")
    if args.strategy == "dragon-leader":
        universe = enrich_dragon_leader_context(universe)
        strategy = DragonLeaderStrategy(require_limit_up=args.dragon_require_limit_up, min_sector_limit_ups=args.dragon_min_sector_limit_ups, volume_ratio_min=1.0)
    else:
        strategy = TrendPullbackStrategy()
    signals = screen(universe, strategy, min_amount=args.min_amount)
    report = render_watchlist(signals)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(report, encoding="utf-8")
    if args.json_output:
        watchlist_to_json(signals, args.json_output)
    print(str(args.output))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
