from __future__ import annotations

import re
from html import unescape
from typing import Any


class GuzhangNewsProvider:
    """Fetch public 7x24 finance headlines from https://724.guzhang.com/.

    The page is currently server-rendered and contains recent news blocks in HTML.
    This provider intentionally returns plain headline strings so the downstream
    hotspot scorer remains source-agnostic and auditable.
    """

    url = "https://724.guzhang.com/"

    def __init__(self, session: Any | None = None, timeout: float = 10.0):
        self.session = session or _requests_session()
        self.timeout = timeout

    def fetch_headlines(self, limit: int = 80) -> list[str]:
        response = self.session.get(
            self.url,
            timeout=self.timeout,
            headers={"User-Agent": "Mozilla/5.0 (compatible; ashare-quant/0.1)"},
        )
        response.raise_for_status()
        return parse_guzhang_headlines(response.text, limit=limit)


def parse_guzhang_headlines(html: str, limit: int = 80) -> list[str]:
    blocks = re.findall(
        r'<div[^>]+class="[^"]*news-content[^"]*"[^>]*>(.*?)</div>\s*</div>',
        html or "",
        flags=re.S | re.I,
    )
    if not blocks:
        blocks = re.findall(r'<div[^>]+class="[^"]*news-content[^"]*"[^>]*>(.*?)</div>', html or "", flags=re.S | re.I)
    headlines: list[str] = []
    seen_titles: set[str] = set()
    for block in blocks:
        title = _first_tag_text(block, "h2")
        body = _first_tag_text(block, "p")
        title = _clean_text(title)
        body = _clean_text(body)
        if not title or title in seen_titles:
            continue
        seen_titles.add(title)
        combined = title
        if body and body not in title:
            combined = f"{title}。{body}"
        combined = _clean_text(combined)
        if len(combined) < 6:
            continue
        headlines.append(combined)
        if len(headlines) >= limit:
            break
    if headlines:
        return headlines
    return _fallback_visible_lines(html, limit=limit)


def _first_tag_text(block: str, tag: str) -> str:
    match = re.search(rf"<{tag}[^>]*>(.*?)</{tag}>", block or "", flags=re.S | re.I)
    return _strip_tags(match.group(1)) if match else ""


def _strip_tags(value: str) -> str:
    return re.sub(r"<[^>]+>", "", value or "")


def _clean_text(value: str) -> str:
    text = unescape(_strip_tags(value))
    text = re.sub(r"\s+", " ", text).strip()
    text = text.replace(" 。", "。")
    return text


def _fallback_visible_lines(html: str, limit: int) -> list[str]:
    text = re.sub(r"<script.*?</script>|<style.*?</style>", "", html or "", flags=re.S | re.I)
    text = re.sub(r"<[^>]+>", "\n", text)
    lines: list[str] = []
    seen: set[str] = set()
    for raw in text.splitlines():
        line = _clean_text(raw)
        if len(line) < 12 or line in seen:
            continue
        if not any(key in line for key in ("AI", "半导体", "芯片", "市场", "公司", "涨", "跌", "证券", "央行", "快讯")):
            continue
        seen.add(line)
        lines.append(line)
        if len(lines) >= limit:
            break
    return lines


def _requests_session() -> Any:
    import requests

    return requests.Session()
