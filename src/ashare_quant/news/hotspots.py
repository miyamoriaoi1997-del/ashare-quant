from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Iterable

from ashare_quant.realtime.models import Quote


@dataclass(frozen=True)
class Hotspot:
    theme: str
    score: float
    keywords: tuple[str, ...]
    sources: tuple[str, ...] = ()


THEME_KEYWORDS: dict[str, tuple[str, ...]] = {
    "AI算力": ("人工智能", "AI", "算力", "大模型", "数据中心", "服务器", "液冷", "光模块", "CPO"),
    "半导体芯片": ("半导体", "芯片", "晶圆", "先进封装", "存储", "光刻", "芯原", "寒武纪", "科创"),
    "机器人": ("机器人", "人形机器人", "机器视觉", "减速器", "伺服", "工业母机"),
    "新能源车": ("新能源车", "汽车", "智能驾驶", "固态电池", "锂电", "充电桩"),
    "低空经济": ("低空经济", "eVTOL", "无人机", "通航", "飞行汽车"),
    "证券金融": ("券商", "证券", "金融", "牛市", "并购重组", "资本市场"),
    "消费": ("消费", "食品饮料", "白酒", "旅游", "零售", "免税"),
    "医药": ("医药", "创新药", "医疗器械", "减肥药", "CXO", "生物医药"),
}

POLICY_WORDS = ("国家", "政策", "会议", "规划", "发改委", "工信部", "财政部", "央行", "支持", "推动", "加快")
MARKET_WORDS = ("涨停", "走强", "活跃", "爆发", "领涨", "资金", "主线", "龙头")


def extract_hotspots(headlines: Iterable[str], top: int = 5) -> list[Hotspot]:
    """Extract coarse market themes from news headlines.

    This is deliberately lightweight and auditable: keyword scoring first,
    no opaque model and no trading action side effects.
    """
    buckets: dict[str, dict[str, object]] = {}
    for raw in headlines:
        title = _normalize(raw)
        if not title:
            continue
        for theme, keywords in THEME_KEYWORDS.items():
            matched = tuple(keyword for keyword in keywords if _contains_keyword(title, keyword))
            if not matched:
                continue
            bucket = buckets.setdefault(theme, {"score": 0.0, "sources": [], "keywords": set()})
            score = len(matched) * 1.0
            if any(word in title for word in POLICY_WORDS):
                score += 1.0
            if any(word in title for word in MARKET_WORDS):
                score += 0.8
            bucket["score"] = float(bucket["score"]) + score
            bucket["sources"].append(raw)
            bucket["keywords"].update(matched)
    hotspots = [
        Hotspot(
            theme=theme,
            score=round(float(data["score"]), 2),
            keywords=tuple(sorted(data["keywords"])),
            sources=tuple(data["sources"][:3]),
        )
        for theme, data in buckets.items()
    ]
    return sorted(hotspots, key=lambda item: item.score, reverse=True)[:top]


def match_quote_hotspots(quote: Quote, hotspots: Iterable[Hotspot], top: int = 3) -> list[Hotspot]:
    text = _normalize(" ".join([quote.code, quote.name, quote.sector]))
    matches: list[Hotspot] = []
    for hotspot in hotspots:
        if hotspot.theme in text or any(_contains_keyword(text, keyword) for keyword in hotspot.keywords):
            matches.append(hotspot)
    return sorted(matches, key=lambda item: item.score, reverse=True)[:top]


def attach_hotspots_to_quote(quote: Quote, hotspots: Iterable[Hotspot]) -> Quote:
    from dataclasses import replace

    matches = match_quote_hotspots(quote, hotspots)
    if not matches:
        return quote
    return replace(
        quote,
        news_hotspots=tuple(match.theme for match in matches),
        news_hotspot_score=round(sum(match.score for match in matches), 2),
        news_summary="；".join(match.theme for match in matches),
    )


def _normalize(text: str) -> str:
    return re.sub(r"\s+", "", text or "")


def _contains_keyword(text: str, keyword: str) -> bool:
    if not keyword:
        return False
    if re.fullmatch(r"[A-Za-z0-9]+", keyword):
        return keyword.lower() in text.lower()
    return keyword in text
