from __future__ import annotations

from dataclasses import dataclass

from ashare_quant.data.models import Candle
from ashare_quant.strategies.trend_pullback import TrendPullbackStrategy


@dataclass(frozen=True)
class BacktestConfig:
    initial_cash: float = 100_000.0
    position_fraction: float = 0.1
    lot_size: int = 100
    commission_rate: float = 0.0003
    stamp_tax_rate: float = 0.0005


@dataclass(frozen=True)
class Trade:
    code: str
    name: str
    buy_date: str
    buy_price: float
    shares: int
    sell_date: str | None = None
    sell_price: float | None = None
    pnl: float = 0.0
    reason: str = ""


@dataclass(frozen=True)
class BacktestResult:
    initial_cash: float
    final_equity: float
    trades: list[Trade]
    metrics: dict[str, float]


def run_backtest(candles: list[Candle], strategy: TrendPullbackStrategy, config: BacktestConfig) -> BacktestResult:
    cash = config.initial_cash
    position: Trade | None = None
    trades: list[Trade] = []
    equity_curve: list[float] = []
    last_close = candles[-1].close if candles else 0.0

    for index, candle in enumerate(candles):
        if position is not None:
            can_sell = candle.date != position.buy_date
            if can_sell and (candle.low <= position.buy_price * (1 - strategy.stop_loss_pct) or candle.high >= position.buy_price * (1 + strategy.target_1_pct)):
                sell_price = position.buy_price * (1 + strategy.target_1_pct) if candle.high >= position.buy_price * (1 + strategy.target_1_pct) else position.buy_price * (1 - strategy.stop_loss_pct)
                gross = sell_price * position.shares
                fees = gross * (config.commission_rate + config.stamp_tax_rate)
                cash += gross - fees
                pnl = (sell_price - position.buy_price) * position.shares - fees
                closed = Trade(position.code, position.name, position.buy_date, position.buy_price, position.shares, candle.date, sell_price, pnl, "take_profit" if pnl > 0 else "stop_loss")
                trades.append(closed)
                position = None
        if position is None:
            signal = strategy.evaluate(candles[: index + 1])
            if signal.action == "watch_buy" and candle.high >= signal.buy_above:
                budget = config.initial_cash * config.position_fraction
                shares = int(budget // (signal.buy_above * config.lot_size)) * config.lot_size
                if shares > 0:
                    cost = signal.buy_above * shares
                    fee = cost * config.commission_rate
                    if cash >= cost + fee:
                        cash -= cost + fee
                        position = Trade(candle.code, candle.name, candle.date, signal.buy_above, shares, reason=signal.reason)
        holding_value = position.shares * candle.close if position is not None else 0.0
        equity_curve.append(cash + holding_value)
        last_close = candle.close

    final_equity = cash + (position.shares * last_close if position else 0.0)
    wins = sum(1 for t in trades if t.pnl > 0)
    losses = sum(1 for t in trades if t.pnl < 0)
    gross_profit = sum(t.pnl for t in trades if t.pnl > 0)
    gross_loss = abs(sum(t.pnl for t in trades if t.pnl < 0))
    closed = len(trades)
    metrics = {
        "closed_trades": closed,
        "winning_trades": wins,
        "losing_trades": losses,
        "win_rate": wins / closed if closed else 0.0,
        "profit_factor": (gross_profit / gross_loss) if gross_loss else (float("inf") if gross_profit > 0 else 0.0),
        "total_return": final_equity / config.initial_cash - 1 if config.initial_cash else 0.0,
        "total_net_pnl": sum(t.pnl for t in trades),
        "max_drawdown": _max_drawdown(equity_curve),
    }
    return BacktestResult(config.initial_cash, final_equity, trades, metrics)


def _max_drawdown(equity_curve: list[float]) -> float:
    if not equity_curve:
        return 0.0
    peak = equity_curve[0]
    worst = 0.0
    for equity in equity_curve:
        peak = max(peak, equity)
        worst = max(worst, (peak - equity) / peak if peak else 0.0)
    return worst
