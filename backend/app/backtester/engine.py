"""
Event-driven-ish daily backtester.

Given a strategy's target weight matrix, walks forward day by day:
  1. Marks existing positions to today's close.
  2. Compares current weights to target weights -> generates orders.
  3. Fills orders at today's close (optionally with slippage/commission).
  4. Records trades, portfolio value, cash, and drawdown.

This is intentionally simple (no intraday fills, no partial liquidity
constraints) — appropriate for daily-bar research backtests, and easy to
extend later with slippage models, borrow costs for shorting, etc.
"""
from dataclasses import dataclass, field
from typing import List, Dict, Optional
import pandas as pd
import numpy as np


@dataclass
class TradeRecord:
    date: pd.Timestamp
    ticker: str
    side: str          # "BUY" | "SELL"
    quantity: float
    price: float
    value: float


@dataclass
class BacktestResult:
    equity_curve: pd.Series          # date -> portfolio value
    cash_curve: pd.Series            # date -> cash balance
    drawdown_curve: pd.Series        # date -> drawdown (negative %, 0 = at high-water mark)
    trades: List[TradeRecord]
    weights_history: pd.DataFrame
    starting_capital: float

    @property
    def ending_value(self) -> float:
        return float(self.equity_curve.iloc[-1])

    @property
    def total_return(self) -> float:
        return self.ending_value / self.starting_capital - 1.0

    @property
    def daily_returns(self) -> pd.Series:
        return self.equity_curve.pct_change().dropna()

    def trades_df(self) -> pd.DataFrame:
        return pd.DataFrame([t.__dict__ for t in self.trades])


class Backtester:
    def __init__(self, starting_capital: float = 100_000.0,
                 commission_bps: float = 5.0, slippage_bps: float = 2.0):
        """
        commission_bps / slippage_bps: cost per trade in basis points of
        traded notional value, applied against the fill price. Defaults are
        conservative estimates for liquid large-cap US equities.
        """
        self.starting_capital = starting_capital
        self.commission_bps = commission_bps
        self.slippage_bps = slippage_bps

    def run(self, prices: pd.DataFrame, target_weights: pd.DataFrame) -> BacktestResult:
        dates = prices.index
        tickers = prices.columns

        cash = self.starting_capital
        shares = pd.Series(0.0, index=tickers)

        equity_curve = pd.Series(index=dates, dtype=float)
        cash_curve = pd.Series(index=dates, dtype=float)
        trades: List[TradeRecord] = []
        high_water_mark = self.starting_capital
        drawdown_curve = pd.Series(index=dates, dtype=float)

        cost_rate = (self.commission_bps + self.slippage_bps) / 10_000.0

        for date in dates:
            px = prices.loc[date]
            valid = px.dropna().index

            portfolio_value = cash + float((shares[valid] * px[valid]).sum())

            target = target_weights.loc[date].fillna(0.0)
            target_value = target * portfolio_value

            for ticker in valid:
                price = px[ticker]
                if price <= 0 or np.isnan(price):
                    continue
                current_value = shares[ticker] * price
                delta_value = target_value.get(ticker, 0.0) - current_value
                if abs(delta_value) < 1e-6:
                    continue
                delta_shares = delta_value / price
                trade_cost = abs(delta_value) * cost_rate
                cash -= delta_value + trade_cost
                shares[ticker] += delta_shares
                trades.append(TradeRecord(
                    date=date, ticker=ticker,
                    side="BUY" if delta_shares > 0 else "SELL",
                    quantity=abs(delta_shares), price=price,
                    value=abs(delta_value),
                ))

            portfolio_value = cash + float((shares[valid] * px[valid]).sum())
            equity_curve[date] = portfolio_value
            cash_curve[date] = cash

            high_water_mark = max(high_water_mark, portfolio_value)
            drawdown_curve[date] = portfolio_value / high_water_mark - 1.0

        return BacktestResult(
            equity_curve=equity_curve,
            cash_curve=cash_curve,
            drawdown_curve=drawdown_curve,
            trades=trades,
            weights_history=target_weights,
            starting_capital=self.starting_capital,
        )
