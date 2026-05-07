from __future__ import annotations

import argparse
import datetime as dt
import json
from dataclasses import asdict, replace
from pathlib import Path

from ashare_quant.news.hotspots import Hotspot, attach_hotspots_to_quote, extract_hotspots
from ashare_quant.news.providers import GuzhangNewsProvider
from ashare_quant.realtime.models import Quote
from ashare_quant.realtime.providers import AkShareMarketSnapshotProvider, EastMoneyMarketSnapshotProvider, FallbackMarketSnapshotProvider


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Screen online EastMoney full-market snapshot for A-share dragon-leader candidates.")
    parser.add_argument("--top", type=int, default=30, help="Maximum candidates to output.")
    parser.add_argument("--min-pct-chg", type=float, default=5.0, help="Minimum realtime percent change.")
    parser.add_argument("--min-amount", type=float, default=50_000_000.0, help="Minimum realtime amount.")
    parser.add_argument("--output", type=Path, default=Path("reports/online_dragon_watchlist.md"))
    parser.add_argument("--json-output", type=Path, default=Path("reports/online_dragon_watchlist.json"))
    parser.add_argument("--news-headlines", type=Path, default=None, help="Optional UTF-8 text file with one news headline per line for hotspot fusion.")
    parser.add_argument("--news-source", choices=("none", "guzhang"), default="none", help="Optional online news source for hotspot fusion when --news-headlines is not provided.")
    parser.add_argument("--news-limit", type=int, default=80, help="Maximum online news headlines to fetch.")
    return parser


def main(argv: list[str] | None = None, provider=None, news_provider=None) -> int:
    args = build_parser().parse_args(argv)
    snapshot_provider = provider or _default_snapshot_provider()
    quotes = snapshot_provider.fetch_all()
    candidates = _rank_candidates(quotes, min_pct_chg=args.min_pct_chg, min_amount=args.min_amount, top=args.top)
    candidates = [_with_main_force_signal(quote) for quote in candidates]
    hotspots = _load_hotspots(args.news_headlines, source=args.news_source, limit=args.news_limit, provider=news_provider)
    if hotspots:
        candidates = [attach_hotspots_to_quote(quote, hotspots) for quote in candidates]
    report = _render_report(candidates, hotspots=hotspots)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(report, encoding="utf-8")
    if args.json_output:
        args.json_output.parent.mkdir(parents=True, exist_ok=True)
        args.json_output.write_text(json.dumps({"kind": "online_dragon_snapshot", "items": [asdict(q) for q in candidates]}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(str(args.output))
    return 0


def _default_snapshot_provider() -> FallbackMarketSnapshotProvider:
    return FallbackMarketSnapshotProvider([
        EastMoneyMarketSnapshotProvider(),
        AkShareMarketSnapshotProvider(),
    ])


def _load_hotspots(path: Path | None, source: str = "none", limit: int = 80, provider=None) -> list[Hotspot]:
    if path is not None:
        if not path.exists():
            raise FileNotFoundError(f"news headlines file not found: {path}")
        headlines = [line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
        return extract_hotspots(headlines)
    if source == "none":
        return []
    if source == "guzhang":
        online_provider = provider or GuzhangNewsProvider()
        return extract_hotspots(online_provider.fetch_headlines(limit=limit))
    raise ValueError(f"unsupported news source: {source}")


def _rank_candidates(quotes: list[Quote], min_pct_chg: float, min_amount: float, top: int) -> list[Quote]:
    filtered = [
        quote for quote in quotes
        if quote.pct_chg >= min_pct_chg and quote.amount >= min_amount and not _is_blocked_name(quote.name)
    ]
    return sorted(filtered, key=lambda q: (q.pct_chg, q.amount), reverse=True)[:top]


def _with_main_force_signal(quote: Quote) -> Quote:
    score = _main_force_score(quote)
    return replace(
        quote,
        main_force_score=score,
        main_force_tag=_main_force_tag(score),
        risk_tag=_risk_tag(quote, score),
    )


def _main_force_score(quote: Quote) -> float:
    score = 0.0
    score += _bucket_score(quote.pct_chg, [(5, 8), (8, 14), (9.8, 18), (19.5, 20), (29.5, 22)])
    score += _bucket_score(quote.amount, [(50_000_000, 8), (100_000_000, 14), (300_000_000, 20), (1_000_000_000, 26)])
    score += _bucket_score(quote.turnover_rate, [(3, 6), (5, 10), (10, 16), (20, 20)])
    if quote.market_cap > 0 and quote.amount > 0:
        amount_to_cap = quote.amount / quote.market_cap
        score += _bucket_score(amount_to_cap, [(0.02, 6), (0.05, 10), (0.08, 14), (0.12, 16)])
    if _looks_limit_up(quote):
        score += 16
    return min(round(score, 1), 100.0)


def _bucket_score(value: float, buckets: list[tuple[float, float]]) -> float:
    score = 0.0
    for threshold, points in buckets:
        if value >= threshold:
            score = points
    return score


def _looks_limit_up(quote: Quote) -> bool:
    if quote.code.startswith(("300", "301", "688")):
        return quote.pct_chg >= 19.5
    if quote.code.startswith(("8", "9")):
        return quote.pct_chg >= 29.5
    return quote.pct_chg >= 9.8


def _main_force_tag(score: float) -> str:
    if score >= 80:
        return "疑似强主力推动"
    if score >= 60:
        return "资金明显活跃"
    if score >= 40:
        return "资金活跃待确认"
    return "资金证据偏弱"


def _risk_tag(quote: Quote, score: float) -> str:
    if quote.name.startswith("N") or quote.pct_chg >= 100:
        return "新股/异常波动，禁止直接追"
    if quote.turnover_rate >= 30:
        return "高换手，防出货"
    if quote.pct_chg >= 19.5 and score < 60:
        return "涨幅强但资金证据不足"
    if score >= 80 and _looks_limit_up(quote):
        return "强势封板观察"
    if score >= 60:
        return "可重点盯盘"
    return "仅观察"


def _snapshot_status(candidates: list[Quote], now: dt.datetime | None = None) -> tuple[str, str]:
    timestamps = [_parse_timestamp(quote.timestamp) for quote in candidates if quote.timestamp]
    timestamps = [timestamp for timestamp in timestamps if timestamp is not None]
    if not timestamps:
        return "unknown", "候选时间缺失，不能确认快照所属交易日。"
    latest = max(timestamps)
    now = now or dt.datetime.now(latest.tzinfo)
    expected_date = _latest_trading_date(now.date())
    latest_date = latest.date()
    if latest_date == expected_date:
        return "current", f"最新候选时间 {latest.isoformat(timespec='seconds')}，符合最近交易日 {expected_date.isoformat()}。"
    if latest_date > expected_date:
        return "current", f"最新候选时间 {latest.isoformat(timespec='seconds')}，晚于本地估算交易日 {expected_date.isoformat()}；按当前快照处理。"
    return "stale", f"最新候选时间 {latest.isoformat(timespec='seconds')}，早于最近交易日 {expected_date.isoformat()}；只能当历史强势观察，不能当实时买点。"


def _latest_trading_date(current_date: dt.date) -> dt.date:
    cursor = current_date
    while cursor.weekday() >= 5 or cursor in _CHINA_MARKET_HOLIDAYS:
        cursor -= dt.timedelta(days=1)
    return cursor


_CHINA_MARKET_HOLIDAYS = {
    dt.date(2026, 1, 1),
    dt.date(2026, 1, 2),
    dt.date(2026, 2, 16),
    dt.date(2026, 2, 17),
    dt.date(2026, 2, 18),
    dt.date(2026, 2, 19),
    dt.date(2026, 2, 20),
    dt.date(2026, 4, 6),
    dt.date(2026, 5, 1),
    dt.date(2026, 5, 4),
    dt.date(2026, 5, 5),
    dt.date(2026, 6, 19),
    dt.date(2026, 9, 25),
    dt.date(2026, 10, 1),
    dt.date(2026, 10, 2),
    dt.date(2026, 10, 5),
    dt.date(2026, 10, 6),
    dt.date(2026, 10, 7),
}


def _parse_timestamp(value: str) -> dt.datetime | None:
    try:
        return dt.datetime.fromisoformat(value)
    except ValueError:
        return None


def _is_blocked_name(name: str) -> bool:
    upper = name.upper()
    return "ST" in upper or "退" in name


def _render_report(candidates: list[Quote], hotspots: list[Hotspot] | None = None) -> str:
    hotspots = hotspots or []
    status, status_message = _snapshot_status(candidates)
    lines = [
        "# 在线龙头快照",
        "",
        "数据源：东方财富在线全市场快照优先；失败时 fallback 到 AkShare/Sina 实时快照。交易方式：手动确认，不自动下单。",
        f"快照状态：`{status}`。{status_message}",
        "",
    ]
    if hotspots:
        lines.extend([
            "## 新闻热点",
            "",
        ])
        for hotspot in hotspots[:5]:
            source = hotspot.sources[0] if hotspot.sources else "无样例标题"
            lines.append(f"- `{hotspot.theme}` 分数 `{hotspot.score}`；关键词：`{', '.join(hotspot.keywords)}`；样例：{source}")
        lines.append("")
    if not candidates:
        lines.append("当前无符合条件的在线龙头候选。")
        return "\n".join(lines) + "\n"
    for index, quote in enumerate(candidates, start=1):
        lines.extend([
            f"## {index}. {quote.code} {quote.name}",
            "",
            f"- 最新价：`{quote.price}`",
            f"- 涨跌幅：`{quote.pct_chg:.2f}%`",
            f"- 成交额：`{quote.amount:.0f}`",
            f"- 换手率：`{quote.turnover_rate:.2f}%`",
            f"- 主力强度分：`{quote.main_force_score:.1f}`",
            f"- 主力判断：`{quote.main_force_tag}`",
            f"- 风险标签：`{quote.risk_tag}`",
            f"- 新闻热点：`{quote.news_summary or '未匹配'}`；热点分：`{quote.news_hotspot_score:.1f}`",
            f"- 时间：`{quote.timestamp or 'unknown'}`",
            f"- 初步判断：在线强势候选，需结合日线/连板/板块热度二次确认",
            "",
        ])
    return "\n".join(lines)


if __name__ == "__main__":
    raise SystemExit(main())
