from ashare_quant.realtime.alerts import evaluate_quote_alerts
from ashare_quant.realtime.models import Quote, WatchItem


def test_evaluate_quote_alerts_emits_buy_trigger_once_price_crosses_buy_above():
    item = WatchItem(code="600000", buy_above=10.0, stop_loss=9.5, target_1=10.8, target_2=11.5, position_fraction=0.1)
    quote = Quote(code="600000", name="浦发银行", price=10.02, timestamp="09:35:00")

    alerts = evaluate_quote_alerts(item, quote)

    assert alerts[0].kind == "buy_trigger"
    assert "600000" in alerts[0].message


def test_evaluate_quote_alerts_emits_stop_loss_for_holding():
    item = WatchItem(code="600000", buy_above=10.0, stop_loss=9.5, target_1=10.8, target_2=11.5, position_fraction=0.1, holding=True)
    quote = Quote(code="600000", name="浦发银行", price=9.49, timestamp="10:30:00")

    alerts = evaluate_quote_alerts(item, quote)

    assert alerts[0].kind == "stop_loss"


def test_evaluate_quote_alerts_emits_take_profit_for_holding():
    item = WatchItem(code="600000", buy_above=10.0, stop_loss=9.5, target_1=10.8, target_2=11.5, position_fraction=0.1, holding=True)
    quote = Quote(code="600000", name="浦发银行", price=10.81, timestamp="10:30:00")

    alerts = evaluate_quote_alerts(item, quote)

    assert alerts[0].kind == "take_profit_1"
