from datetime import date, datetime
from pathlib import Path

from ashare_quant.cli.screen_online_dragon import main, _default_snapshot_provider, _latest_trading_date, _main_force_score, _risk_tag, _snapshot_status, _with_main_force_signal
from ashare_quant.realtime.models import Quote


class FakeSnapshotProvider:
    def fetch_all(self):
        return [
            Quote(code="000001", name="平安银行", price=11.0, pct_chg=2.1, amount=60_000_000, turnover_rate=1.0, market_cap=200_000_000_000, timestamp="sample"),
            Quote(code="600001", name="算力龙头", price=17.83, pct_chg=9.96, amount=180_000_000, turnover_rate=6.5, market_cap=5_000_000_000, timestamp="sample"),
            Quote(code="600002", name="算力跟风", price=9.35, pct_chg=9.88, amount=90_000_000, turnover_rate=4.0, market_cap=3_000_000_000, timestamp="sample"),
        ]


class FakeNewsProvider:
    def __init__(self):
        self.limits = []

    def fetch_headlines(self, limit=80):
        self.limits.append(limit)
        return [
            "人工智能算力基础设施建设加快，AI芯片产业链受关注",
            "半导体设备方向持续活跃",
        ]


def test_default_snapshot_provider_uses_eastmoney_then_akshare_fallback():
    provider = _default_snapshot_provider()

    assert [item.__class__.__name__ for item in provider.providers] == [
        "EastMoneyMarketSnapshotProvider",
        "AkShareMarketSnapshotProvider",
    ]


def test_screen_online_dragon_writes_ranked_snapshot_report(tmp_path: Path):
    output = tmp_path / "online.md"
    json_output = tmp_path / "online.json"

    code = main([
        "--top", "2",
        "--min-pct-chg", "5",
        "--min-amount", "50000000",
        "--output", str(output),
        "--json-output", str(json_output),
    ], provider=FakeSnapshotProvider())

    assert code == 0
    text = output.read_text(encoding="utf-8")
    payload = json_output.read_text(encoding="utf-8")
    assert "在线龙头快照" in text
    assert "快照状态：`unknown`" in text
    assert "600001" in text
    assert "600002" in text
    assert "000001" not in text
    assert '"code": "600001"' in payload
    assert '"pct_chg": 9.96' in payload
    assert '"main_force_score"' in payload
    assert "主力强度分" in text
    assert "风险标签" in text


def test_screen_online_dragon_fuses_news_hotspots_into_report(tmp_path: Path):
    output = tmp_path / "online.md"
    json_output = tmp_path / "online.json"
    headlines = tmp_path / "headlines.txt"
    headlines.write_text("人工智能算力基础设施建设加快，AI芯片产业链受关注\n半导体设备方向持续活跃\n", encoding="utf-8")

    code = main([
        "--top", "2",
        "--min-pct-chg", "5",
        "--min-amount", "50000000",
        "--output", str(output),
        "--json-output", str(json_output),
        "--news-headlines", str(headlines),
    ], provider=FakeSnapshotProvider())

    assert code == 0
    text = output.read_text(encoding="utf-8")
    payload = json_output.read_text(encoding="utf-8")
    assert "新闻热点" in text
    assert "AI算力" in text
    assert "半导体芯片" in text
    assert "热点分" in text
    assert '"news_hotspots"' in payload


def test_screen_online_dragon_fuses_guzhang_news_source_into_report(tmp_path: Path):
    output = tmp_path / "online.md"
    json_output = tmp_path / "online.json"
    news_provider = FakeNewsProvider()

    code = main([
        "--top", "2",
        "--min-pct-chg", "5",
        "--min-amount", "50000000",
        "--output", str(output),
        "--json-output", str(json_output),
        "--news-source", "guzhang",
        "--news-limit", "2",
    ], provider=FakeSnapshotProvider(), news_provider=news_provider)

    assert code == 0
    text = output.read_text(encoding="utf-8")
    payload = json_output.read_text(encoding="utf-8")
    assert news_provider.limits == [2]
    assert "新闻热点" in text
    assert "AI算力" in text
    assert "半导体芯片" in text
    assert '"news_hotspots"' in payload


def test_news_headlines_file_takes_precedence_over_online_source(tmp_path: Path):
    output = tmp_path / "online.md"
    json_output = tmp_path / "online.json"
    headlines = tmp_path / "headlines.txt"
    headlines.write_text("机器人产业链订单增长，人形机器人方向活跃\n", encoding="utf-8")
    news_provider = FakeNewsProvider()

    code = main([
        "--top", "2",
        "--min-pct-chg", "5",
        "--min-amount", "50000000",
        "--output", str(output),
        "--json-output", str(json_output),
        "--news-headlines", str(headlines),
        "--news-source", "guzhang",
    ], provider=FakeSnapshotProvider(), news_provider=news_provider)

    assert code == 0
    text = output.read_text(encoding="utf-8")
    assert news_provider.limits == []
    assert "机器人" in text
    assert "AI算力" not in text


def test_snapshot_status_accepts_latest_previous_trading_day_during_holiday():
    status, message = _snapshot_status(
        [Quote(code="600001", name="算力龙头", price=17.83, pct_chg=9.96, amount=180_000_000, timestamp="2026-04-30T15:34:48")],
        now=datetime(2026, 5, 5, 10, 0, 0),
    )

    assert status == "current"
    assert "最近交易日 2026-04-30" in message


def test_snapshot_status_marks_stale_when_older_than_latest_trading_day():
    status, message = _snapshot_status(
        [Quote(code="600001", name="算力龙头", price=17.83, pct_chg=9.96, amount=180_000_000, timestamp="2026-04-29T15:34:48")],
        now=datetime(2026, 5, 5, 10, 0, 0),
    )

    assert status == "stale"
    assert "早于最近交易日 2026-04-30" in message
    assert "不能当实时买点" in message


def test_latest_trading_date_skips_weekend_and_holidays():
    assert _latest_trading_date(date(2026, 5, 5)) == date(2026, 4, 30)
    assert _latest_trading_date(date(2026, 5, 9)) == date(2026, 5, 8)


def test_main_force_score_uses_amount_turnover_and_limit_up_proxy():
    quote = Quote(code="600001", name="算力龙头", price=17.83, pct_chg=9.96, amount=350_000_000, turnover_rate=8.0, market_cap=5_000_000_000)

    scored = _with_main_force_signal(quote)

    assert _main_force_score(quote) >= 60
    assert scored.main_force_tag == "资金明显活跃"
    assert scored.risk_tag == "可重点盯盘"


def test_risk_tag_blocks_new_stock_abnormal_move():
    quote = Quote(code="301599", name="N理奇", price=62.4, pct_chg=348.6, amount=2_200_000_000, turnover_rate=75.0, market_cap=9_000_000_000)

    assert _risk_tag(quote, 100) == "新股/异常波动，禁止直接追"
