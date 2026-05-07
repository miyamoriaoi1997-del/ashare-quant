from ashare_quant.news.providers import GuzhangNewsProvider, parse_guzhang_headlines


def test_parse_guzhang_headlines_extracts_titles_and_dedupes():
    html = """
    <div class="flex1 news-content">
      <h2 class="word-ellipsis3">引入AI一年增收超十亿</h2>
      <p>AI大模型嵌入工业生产核心。</p>
      <span class="from">东方财富</span>
    </div>
    <div class="flex1 news-content">
      <h2 class="word-ellipsis3">兆驰股份：覆盖光芯片、光器件、光模块</h2>
      <p>公司已成功搭建垂直产业链布局。</p>
      <span class="from">证券时报</span>
    </div>
    <div class="flex1 news-content">
      <h2 class="word-ellipsis3">引入AI一年增收超十亿</h2>
      <p>重复标题</p>
    </div>
    """

    headlines = parse_guzhang_headlines(html, limit=10)

    assert headlines == [
        "引入AI一年增收超十亿。AI大模型嵌入工业生产核心。",
        "兆驰股份：覆盖光芯片、光器件、光模块。公司已成功搭建垂直产业链布局。",
    ]


class FakeResponse:
    status_code = 200
    text = '<div class="flex1 news-content"><h2 class="word-ellipsis3">半导体设备方向持续活跃</h2><p>先进封装订单增长。</p></div>'

    def raise_for_status(self):
        return None


class FakeSession:
    def __init__(self):
        self.calls = []

    def get(self, url, timeout, headers):
        self.calls.append((url, timeout, headers))
        return FakeResponse()


def test_guzhang_news_provider_fetches_headlines():
    session = FakeSession()
    provider = GuzhangNewsProvider(session=session, timeout=3)

    headlines = provider.fetch_headlines(limit=5)

    assert headlines == ["半导体设备方向持续活跃。先进封装订单增长。"]
    assert session.calls
    assert "724.guzhang.com" in session.calls[0][0]
