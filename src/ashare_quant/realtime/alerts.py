from __future__ import annotations

from ashare_quant.realtime.models import Alert, Quote, WatchItem


def evaluate_quote_alerts(item: WatchItem, quote: Quote) -> list[Alert]:
    alerts: list[Alert] = []
    if not item.holding and quote.price >= item.buy_above:
        alerts.append(Alert(
            "buy_trigger",
            item.code,
            quote.price,
            f"buy_trigger {item.code} {quote.name}: 现价 {quote.price} >= 买入触发 {item.buy_above}; 止损 {item.stop_loss}; 止盈 {item.target_1}/{item.target_2}",
        ))
    if item.holding and quote.price <= item.stop_loss:
        alerts.append(Alert(
            "stop_loss",
            item.code,
            quote.price,
            f"stop_loss {item.code} {quote.name}: 现价 {quote.price} <= 止损 {item.stop_loss}",
        ))
    if item.holding and quote.price >= item.target_1:
        alerts.append(Alert(
            "take_profit_1",
            item.code,
            quote.price,
            f"take_profit_1 {item.code} {quote.name}: 现价 {quote.price} >= 止盈一 {item.target_1}",
        ))
    if item.holding and quote.price >= item.target_2:
        alerts.append(Alert(
            "take_profit_2",
            item.code,
            quote.price,
            f"take_profit_2 {item.code} {quote.name}: 现价 {quote.price} >= 止盈二 {item.target_2}",
        ))
    return alerts
