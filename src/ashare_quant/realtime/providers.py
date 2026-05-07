from __future__ import annotations

import datetime as dt
from typing import Any

from ashare_quant.realtime.models import Quote


class EastMoneyMarketSnapshotProvider:
    url = "https://push2.eastmoney.com/api/qt/clist/get"

    def __init__(self, session: Any | None = None, timeout: float = 8.0, page_size: int = 200, max_pages: int = 50):
        self.session = session or _requests_session()
        self.timeout = timeout
        self.page_size = page_size
        self.max_pages = max_pages

    def fetch_all(self) -> list[Quote]:
        quotes: list[Quote] = []
        for page in range(1, self.max_pages + 1):
            rows = self._fetch_page(page)
            if not rows:
                break
            quotes.extend(_rows_to_quotes(rows))
            if len(rows) < self.page_size:
                break
        return quotes

    def _fetch_page(self, page: int) -> list[dict[str, Any]]:
        params = {
            "pn": page,
            "pz": self.page_size,
            "po": "1",
            "np": "1",
            "fltt": "2",
            "invt": "2",
            "fid": "f3",
            "fs": "m:0+t:6,m:0+t:80,m:1+t:2,m:1+t:23,m:0+t:81+s:2048",
            "fields": "f12,f14,f2,f3,f6,f8,f20,f124",
        }
        response = self.session.get(self.url, params=params, timeout=self.timeout)
        response.raise_for_status()
        payload = response.json()
        return (payload.get("data") or {}).get("diff") or []


class AkShareMarketSnapshotProvider:
    def __init__(self, ak_module: Any | None = None):
        self.ak_module = ak_module

    def fetch_all(self) -> list[Quote]:
        ak = self.ak_module or _akshare_module()
        frame = ak.stock_zh_a_spot()
        rows = frame.to_dict("records")
        return _akshare_rows_to_quotes(rows)


class FallbackMarketSnapshotProvider:
    def __init__(self, providers: list[Any]):
        self.providers = providers
        self.last_error: str | None = None

    def fetch_all(self) -> list[Quote]:
        errors: list[str] = []
        for provider in self.providers:
            try:
                quotes = provider.fetch_all()
            except Exception as exc:  # pragma: no cover - exact network exceptions vary
                errors.append(f"{provider.__class__.__name__}: {exc}")
                self.last_error = "; ".join(errors)
                continue
            if quotes:
                self.last_error = "; ".join(errors) if errors else None
                return quotes
            errors.append(f"{provider.__class__.__name__}: empty result")
            self.last_error = "; ".join(errors)
        self.last_error = "; ".join(errors) if errors else "no providers configured"
        raise RuntimeError(f"all market snapshot providers failed: {self.last_error}")


class EastMoneyQuoteProvider:
    url = "https://push2.eastmoney.com/api/qt/ulist.np/get"

    def __init__(self, session: Any | None = None, timeout: float = 5.0):
        self.session = session or _requests_session()
        self.timeout = timeout

    def fetch(self, codes: list[str]) -> list[Quote]:
        if not codes:
            return []
        params = {
            "fltt": "2",
            "invt": "2",
            "fields": "f12,f14,f2,f3,f6,f8,f20,f124",
            "secids": ",".join(_eastmoney_secid(code) for code in codes),
        }
        response = self.session.get(self.url, params=params, timeout=self.timeout)
        response.raise_for_status()
        payload = response.json()
        rows = (payload.get("data") or {}).get("diff") or []
        return _rows_to_quotes(rows)


def _rows_to_quotes(rows: list[dict[str, Any]]) -> list[Quote]:
    quotes: list[Quote] = []
    for row in rows:
        price = _safe_float(row.get("f2"))
        if price <= 0:
            continue
        ts = row.get("f124")
        timestamp = dt.datetime.fromtimestamp(ts).isoformat() if isinstance(ts, (int, float)) and ts > 0 else ""
        quotes.append(Quote(
            code=str(row.get("f12")),
            name=str(row.get("f14") or row.get("f12")),
            price=price,
            pct_chg=_safe_float(row.get("f3")),
            amount=_safe_float(row.get("f6")),
            turnover_rate=_safe_float(row.get("f8")),
            market_cap=_safe_float(row.get("f20")),
            timestamp=timestamp,
        ))
    return quotes


def _akshare_rows_to_quotes(rows: list[dict[str, Any]]) -> list[Quote]:
    timestamp = dt.datetime.now().isoformat(timespec="seconds")
    quotes: list[Quote] = []
    for row in rows:
        price = _safe_float(row.get("最新价"))
        if price <= 0:
            continue
        code = str(row.get("代码") or "").strip()
        if not code:
            continue
        timestamp = _akshare_timestamp(row.get("时间戳"), fallback=timestamp)
        quotes.append(Quote(
            code=code,
            name=str(row.get("名称") or code),
            price=price,
            pct_chg=_safe_float(row.get("涨跌幅")),
            amount=_safe_float(row.get("成交额")),
            turnover_rate=_safe_float(row.get("换手率")),
            market_cap=_safe_float(row.get("总市值")),
            timestamp=timestamp,
        ))
    return quotes


def _akshare_timestamp(value: Any, fallback: str) -> str:
    if isinstance(value, str) and value.strip():
        today = dt.date.today().isoformat()
        return f"{today}T{value.strip()}"
    return fallback


def _akshare_module() -> Any:
    import akshare as ak
    return ak


def _requests_session() -> Any:
    import requests
    return requests.Session()


def _eastmoney_secid(code: str) -> str:
    # EastMoney: 1=SH, 0=SZ/BJ-compatible for common A-share codes.
    return f"1.{code}" if code.startswith("6") else f"0.{code}"


def _safe_float(value: Any) -> float:
    try:
        if value in (None, "-", ""):
            return 0.0
        return float(value)
    except (TypeError, ValueError):
        return 0.0
