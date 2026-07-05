"""
Walk-forward testing: repeatedly fit/tune a strategy on a rolling "train"
window, then evaluate it out-of-sample on the following "test" window.
Comparing in-sample vs out-of-sample metrics is the standard way to catch
overfitting that a single backtest hides.

Example fold structure with train_years=5, test_years=1:
    Train 2015-2020 -> Test 2021
    Train 2016-2021 -> Test 2022
    Train 2017-2022 -> Test 2023
    ...
"""
from dataclasses import dataclass
from typing import Callable, List
import pandas as pd

from app.backtester.engine import Backtester
from app.metrics import risk as risk_metrics


@dataclass
class Fold:
    train_start: pd.Timestamp
    train_end: pd.Timestamp
    test_start: pd.Timestamp
    test_end: pd.Timestamp
    in_sample_metrics: dict
    out_sample_metrics: dict


def make_folds(prices: pd.DataFrame, train_years: int = 5, test_years: int = 1) -> List[Fold]:
    start_year = prices.index.min().year
    end_year = prices.index.max().year

    folds = []
    train_start_year = start_year
    while True:
        train_end_year = train_start_year + train_years
        test_end_year = train_end_year + test_years
        if test_end_year > end_year + 1:
            break
        folds.append((
            pd.Timestamp(f"{train_start_year}-01-01"),
            pd.Timestamp(f"{train_end_year}-01-01"),
            pd.Timestamp(f"{train_end_year}-01-01"),
            pd.Timestamp(f"{test_end_year}-01-01"),
        ))
        train_start_year += test_years
    return folds


def run_walk_forward(prices: pd.DataFrame, strategy_factory: Callable,
                      train_years: int = 5, test_years: int = 1,
                      starting_capital: float = 100_000.0) -> List[Fold]:
    """
    strategy_factory: a zero-arg callable returning a fresh Strategy instance
    (e.g. lambda: MovingAverageCrossover(fast=50, slow=200)). Pass a factory
    that internally selects/tunes params on the train slice if you want true
    walk-forward *optimization* rather than a fixed-parameter walk-forward test.
    """
    fold_ranges = make_folds(prices, train_years, test_years)
    results = []

    for train_start, train_end, test_start, test_end in fold_ranges:
        train_prices = prices.loc[train_start:train_end]
        test_prices = prices.loc[test_start:test_end]
        if len(train_prices) < 30 or len(test_prices) < 5:
            continue

        strategy = strategy_factory()
        bt = Backtester(starting_capital=starting_capital)

        train_weights = strategy.generate_weights(train_prices)
        train_result = bt.run(train_prices, train_weights)
        in_sample = risk_metrics.full_report(train_result.equity_curve)

        test_weights = strategy.generate_weights(test_prices)
        test_result = bt.run(test_prices, test_weights)
        out_sample = risk_metrics.full_report(test_result.equity_curve)

        results.append(Fold(
            train_start=train_start, train_end=train_end,
            test_start=test_start, test_end=test_end,
            in_sample_metrics=in_sample, out_sample_metrics=out_sample,
        ))

    return results


def summarize_folds(folds: List[Fold]) -> pd.DataFrame:
    """Flatten fold results into a comparison table (in-sample vs out-of-sample)."""
    rows = []
    for f in folds:
        rows.append({
            "train_period": f"{f.train_start.date()} - {f.train_end.date()}",
            "test_period": f"{f.test_start.date()} - {f.test_end.date()}",
            "in_sample_sharpe": f.in_sample_metrics["sharpe_ratio"],
            "out_sample_sharpe": f.out_sample_metrics["sharpe_ratio"],
            "in_sample_return": f.in_sample_metrics["total_return"],
            "out_sample_return": f.out_sample_metrics["total_return"],
            "out_sample_max_dd": f.out_sample_metrics["max_drawdown"],
        })
    return pd.DataFrame(rows)
