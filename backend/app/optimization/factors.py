"""
Simple factor investing toolkit.

Given a price panel (and optionally fundamentals for value/quality), builds
a factor score per ticker, forms a long top-quintile / short bottom-quintile
(or long-only top-quintile) portfolio, and reports the forward return spread
so you can answer "which factors outperform?".

Momentum and Volatility are computed purely from price history so they work
out of the box. Value and Quality need fundamentals (P/E, ROE, debt/equity,
etc.) — the functions accept a `fundamentals` DataFrame so they plug in
cleanly once that data is ingested; without it they're skipped gracefully.
"""
from typing import Optional
import pandas as pd
import numpy as np


def momentum_factor(prices: pd.DataFrame, lookback: int = 126) -> pd.Series:
    """Trailing return over `lookback` days, as of the last date in `prices`."""
    return prices.iloc[-1] / prices.iloc[-lookback] - 1.0


def volatility_factor(prices: pd.DataFrame, window: int = 63) -> pd.Series:
    """Trailing realized volatility (lower = 'higher quality' low-vol factor)."""
    return prices.pct_change().tail(window).std()


def value_factor(fundamentals: pd.DataFrame) -> pd.Series:
    """Expects a 'pe_ratio' or 'pb_ratio' column; lower = cheaper = higher value score."""
    col = "pe_ratio" if "pe_ratio" in fundamentals else "pb_ratio"
    return -fundamentals[col]  # invert so higher score = more attractive value


def quality_factor(fundamentals: pd.DataFrame) -> pd.Series:
    """Expects 'roe' and 'debt_to_equity' columns; higher ROE & lower leverage = higher score."""
    roe_z = (fundamentals["roe"] - fundamentals["roe"].mean()) / fundamentals["roe"].std()
    lev_z = (fundamentals["debt_to_equity"] - fundamentals["debt_to_equity"].mean()) / \
        fundamentals["debt_to_equity"].std()
    return roe_z - lev_z


def factor_quintile_spread(factor_scores: pd.Series, forward_returns: pd.Series) -> dict:
    """
    Buckets tickers into quintiles by factor score, and reports the return
    spread between the top and bottom quintile (the standard way to check
    whether a factor 'worked' over a period).
    """
    aligned = pd.concat([factor_scores, forward_returns], axis=1).dropna()
    aligned.columns = ["score", "fwd_return"]
    aligned["quintile"] = pd.qcut(aligned["score"], 5, labels=False, duplicates="drop")

    by_quintile = aligned.groupby("quintile")["fwd_return"].mean()
    top_q = by_quintile.index.max()
    bottom_q = by_quintile.index.min()

    return {
        "quintile_avg_returns": by_quintile.to_dict(),
        "top_quintile_return": float(by_quintile.get(top_q, np.nan)),
        "bottom_quintile_return": float(by_quintile.get(bottom_q, np.nan)),
        "long_short_spread": float(by_quintile.get(top_q, np.nan) - by_quintile.get(bottom_q, np.nan)),
    }


def compare_factors(prices: pd.DataFrame, forward_return_days: int = 21,
                     fundamentals: Optional[pd.DataFrame] = None) -> pd.DataFrame:
    """Runs momentum + volatility (+ value/quality if fundamentals given) and ranks by spread."""
    forward_returns = prices.shift(-forward_return_days) / prices - 1.0
    latest_forward = forward_returns.iloc[-forward_return_days - 1]

    results = {}
    results["momentum"] = factor_quintile_spread(momentum_factor(prices), latest_forward)
    results["low_volatility"] = factor_quintile_spread(-volatility_factor(prices), latest_forward)

    if fundamentals is not None:
        if "pe_ratio" in fundamentals or "pb_ratio" in fundamentals:
            results["value"] = factor_quintile_spread(value_factor(fundamentals), latest_forward)
        if {"roe", "debt_to_equity"}.issubset(fundamentals.columns):
            results["quality"] = factor_quintile_spread(quality_factor(fundamentals), latest_forward)

    summary = pd.DataFrame({
        name: {"long_short_spread": r["long_short_spread"]}
        for name, r in results.items()
    }).T.sort_values("long_short_spread", ascending=False)
    return summary
