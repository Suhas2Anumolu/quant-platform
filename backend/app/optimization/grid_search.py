"""
Grid search over strategy hyperparameters (MA windows, momentum lookback,
mean-reversion z-thresholds, etc). For a lighter-weight alternative to full
grid search on larger param spaces, a simple random-search / successive-
halving is also provided (a practical stand-in for Bayesian optimization
without adding a heavy extra dependency like scikit-optimize).
"""
import itertools
from typing import Callable, Dict, List
import pandas as pd
import numpy as np

from app.backtester.engine import Backtester
from app.metrics import risk as risk_metrics


def grid_search(prices: pd.DataFrame, strategy_class, param_grid: Dict[str, List],
                 starting_capital: float = 100_000.0,
                 objective: str = "sharpe_ratio") -> pd.DataFrame:
    """
    param_grid example: {"fast": [20, 50, 100], "slow": [150, 200, 250]}
    Runs a full backtest for every combination and ranks by `objective`
    (any key returned by risk_metrics.full_report, e.g. "sharpe_ratio",
    "total_return", "max_drawdown").
    """
    keys = list(param_grid.keys())
    combos = list(itertools.product(*param_grid.values()))
    rows = []

    for combo in combos:
        params = dict(zip(keys, combo))
        strategy = strategy_class(**params)
        bt = Backtester(starting_capital=starting_capital)
        weights = strategy.generate_weights(prices)
        result = bt.run(prices, weights)
        metrics = risk_metrics.full_report(result.equity_curve)
        rows.append({**params, **metrics})

    df = pd.DataFrame(rows)
    ascending = objective == "max_drawdown"  # less negative drawdown is "better"
    return df.sort_values(objective, ascending=ascending).reset_index(drop=True)


def random_search(prices: pd.DataFrame, strategy_class, param_space: Dict[str, tuple],
                   n_iter: int = 30, starting_capital: float = 100_000.0,
                   objective: str = "sharpe_ratio", seed: int = 42) -> pd.DataFrame:
    """
    Lightweight stand-in for Bayesian optimization: samples n_iter random
    param combos from continuous/integer ranges instead of exhausting a grid.
    param_space example: {"lookback": (20, 252), "top_n": (1, 10)}
    """
    rng = np.random.default_rng(seed)
    rows = []

    for _ in range(n_iter):
        params = {}
        for key, (lo, hi) in param_space.items():
            if isinstance(lo, int) and isinstance(hi, int):
                params[key] = int(rng.integers(lo, hi + 1))
            else:
                params[key] = float(rng.uniform(lo, hi))

        strategy = strategy_class(**params)
        bt = Backtester(starting_capital=starting_capital)
        weights = strategy.generate_weights(prices)
        result = bt.run(prices, weights)
        metrics = risk_metrics.full_report(result.equity_curve)
        rows.append({**params, **metrics})

    df = pd.DataFrame(rows)
    ascending = objective == "max_drawdown"
    return df.sort_values(objective, ascending=ascending).reset_index(drop=True)
