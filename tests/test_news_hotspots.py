from ashare_quant.news.hotspots import Hotspot, extract_hotspots, match_quote_hotspots
from ashare_quant.realtime.models import Quote


def test_extract_hotspots_scores_repeated_policy_and_tech_terms():
    headlines = [
        "国家推动人工智能和算力基础设施建设，半导体产业链受关注",
        "多地加快机器人产业落地，机器视觉订单增长",
        "AI芯片、半导体设备方向持续活跃",
        "消费板块午后异动，食品饮料走强",
    ]

    hotspots = extract_hotspots(headlines, top=3)

    assert hotspots[0].theme in {"AI算力", "半导体芯片"}
    themes = {item.theme for item in hotspots}
    assert "AI算力" in themes
    assert "半导体芯片" in themes
    assert all(item.score > 0 for item in hotspots)


def test_match_quote_hotspots_uses_name_sector_and_keywords():
    hotspots = [
        Hotspot(theme="AI算力", score=5, keywords=("AI", "算力", "人工智能"), sources=("人工智能算力新闻",)),
        Hotspot(theme="半导体芯片", score=4, keywords=("半导体", "芯片", "芯原"), sources=("芯片新闻",)),
    ]
    quote = Quote(code="688521", name="芯原股份", price=100, pct_chg=10, sector="半导体")

    matches = match_quote_hotspots(quote, hotspots)

    assert matches
    assert matches[0].theme == "半导体芯片"
    assert matches[0].score >= 4
