from ashare_quant.realtime.models import Quote
from ashare_quant.realtime.providers import AkShareMarketSnapshotProvider, EastMoneyMarketSnapshotProvider, EastMoneyQuoteProvider, FallbackMarketSnapshotProvider


class FakeResponse:
    def __init__(self, payload):
        self._payload = payload
    def json(self):
        return self._payload
    def raise_for_status(self):
        return None


class FakeSession:
    def get(self, url, params, timeout):
        assert "secids" in params
        return FakeResponse({
            "data": {
                "diff": [
                    {"f12": "600000", "f14": "浦发银行", "f2": 10.23, "f3": 1.2, "f6": 12345678, "f8": 1.8, "f20": 1000000000, "f124": 1700000000}
                ]
            }
        })


class FakeSnapshotSession:
    def __init__(self):
        self.pages = []
    def get(self, url, params, timeout):
        self.pages.append(params["pn"])
        rows = [
            {"f12": "600000", "f14": "浦发银行", "f2": 10.23, "f3": 1.2, "f6": 12345678, "f8": 0.9, "f20": 1000000000, "f124": 1700000000},
            {"f12": "000001", "f14": "平安银行", "f2": 11.23, "f3": 9.91, "f6": 22345678, "f8": 3.9, "f20": 2000000000, "f124": 1700000000},
        ] if params["pn"] == 1 else []
        return FakeResponse({"data": {"diff": rows}})


class FailingProvider:
    def fetch_all(self):
        raise RuntimeError("primary down")


class StaticProvider:
    def __init__(self, quotes):
        self.quotes = quotes
        self.calls = 0

    def fetch_all(self):
        self.calls += 1
        return self.quotes


class FakeAkFrame:
    def to_dict(self, orient):
        assert orient == "records"
        return [
            {"代码": "600000", "名称": "浦发银行", "最新价": 10.23, "涨跌幅": 1.2, "成交额": 12345678, "换手率": 1.8, "总市值": 1000000000, "时间戳": "09:56:40"},
            {"代码": "000001", "名称": "平安银行", "最新价": "-", "涨跌幅": 9.91, "成交额": 22345678, "换手率": 3.9, "总市值": 2000000000, "时间戳": "09:56:40"},
        ]


def test_eastmoney_quote_provider_parses_quotes():
    provider = EastMoneyQuoteProvider(session=FakeSession())

    quotes = provider.fetch(["600000"])

    assert quotes[0].code == "600000"
    assert quotes[0].price == 10.23
    assert quotes[0].amount == 12345678
    assert quotes[0].turnover_rate == 1.8
    assert quotes[0].market_cap == 1000000000


def test_eastmoney_market_snapshot_provider_paginates_and_parses_quotes():
    session = FakeSnapshotSession()
    provider = EastMoneyMarketSnapshotProvider(session=session, page_size=2, max_pages=3)

    quotes = provider.fetch_all()

    assert session.pages == [1, 2]
    assert [quote.code for quote in quotes] == ["600000", "000001"]
    assert quotes[1].pct_chg == 9.91
    assert quotes[1].amount == 22345678
    assert quotes[1].turnover_rate == 3.9
    assert quotes[1].market_cap == 2000000000


def test_akshare_market_snapshot_provider_parses_spot_rows():
    provider = AkShareMarketSnapshotProvider(ak_module=type("FakeAk", (), {"stock_zh_a_spot": staticmethod(lambda: FakeAkFrame())}))

    quotes = provider.fetch_all()

    assert [quote.code for quote in quotes] == ["600000"]
    assert quotes[0].name == "浦发银行"
    assert quotes[0].price == 10.23
    assert quotes[0].pct_chg == 1.2
    assert quotes[0].amount == 12345678
    assert quotes[0].turnover_rate == 1.8
    assert quotes[0].market_cap == 1000000000
    assert quotes[0].timestamp


def test_fallback_market_snapshot_provider_uses_secondary_after_primary_failure():
    fallback_quote = Quote(code="600000", name="浦发银行", price=10.23, pct_chg=1.2, amount=12345678)
    secondary = StaticProvider([fallback_quote])
    provider = FallbackMarketSnapshotProvider([FailingProvider(), secondary])

    quotes = provider.fetch_all()

    assert quotes == [fallback_quote]
    assert secondary.calls == 1
    assert provider.last_error is not None
    assert "primary down" in provider.last_error
