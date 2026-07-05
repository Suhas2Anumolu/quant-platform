"""
Markowitz mean-variance optimization: given historical returns for a set of
assets, find the portfolio weights that either
  - minimize volatility for a target return, or
  - maximize Sharpe ratio, or
  - trace the full efficient frontier.
"""
import numpy as np
import pandas as pd
from scipy.optimize import minimize

TRADING_DAYS = 252


def _annualized_stats(returns: pd.DataFrame):
    mean_returns = returns.mean() * TRADING_DAYS
    cov_matrix = returns.cov() * TRADING_DAYS
    return mean_returns, cov_matrix


def portfolio_performance(weights: np.ndarray, mean_returns: pd.Series,
                          cov_matrix: pd.DataFrame):
    ret = float(np.dot(weights, mean_returns))
    vol = float(np.sqrt(weights @ cov_matrix.values @ weights))
    return ret, vol


def max_sharpe_portfolio(returns: pd.DataFrame, risk_free_rate: float = 0.04,
                          allow_short: bool = False) -> dict:
    """Weights that maximize (return - rf) / volatility."""
    mean_returns, cov_matrix = _annualized_stats(returns)
    n = len(mean_returns)

    def neg_sharpe(w):
        ret, vol = portfolio_performance(w, mean_returns, cov_matrix)
        return -(ret - risk_free_rate) / vol if vol > 0 else 1e6

    bounds = tuple((-1, 1) if allow_short else (0, 1) for _ in range(n))
    constraints = ({"type": "eq", "fun": lambda w: np.sum(w) - 1},)
    x0 = np.repeat(1 / n, n)

    result = minimize(neg_sharpe, x0, method="SLSQP", bounds=bounds, constraints=constraints)
    ret, vol = portfolio_performance(result.x, mean_returns, cov_matrix)
    return {
        "weights": dict(zip(returns.columns, result.x.round(4))),
        "expected_return": ret,
        "expected_volatility": vol,
        "sharpe_ratio": (ret - risk_free_rate) / vol if vol > 0 else None,
        "success": bool(result.success),
    }


def min_volatility_portfolio(returns: pd.DataFrame, target_return: float = None,
                              allow_short: bool = False) -> dict:
    """Weights that minimize volatility, optionally subject to a target return."""
    mean_returns, cov_matrix = _annualized_stats(returns)
    n = len(mean_returns)

    def portfolio_vol(w):
        return np.sqrt(w @ cov_matrix.values @ w)

    bounds = tuple((-1, 1) if allow_short else (0, 1) for _ in range(n))
    constraints = [{"type": "eq", "fun": lambda w: np.sum(w) - 1}]
    if target_return is not None:
        constraints.append({
            "type": "eq",
            "fun": lambda w: np.dot(w, mean_returns) - target_return,
        })
    x0 = np.repeat(1 / n, n)

    result = minimize(portfolio_vol, x0, method="SLSQP", bounds=bounds, constraints=constraints)
    ret, vol = portfolio_performance(result.x, mean_returns, cov_matrix)
    return {
        "weights": dict(zip(returns.columns, result.x.round(4))),
        "expected_return": ret,
        "expected_volatility": vol,
        "success": bool(result.success),
    }


def efficient_frontier(returns: pd.DataFrame, n_points: int = 30,
                        allow_short: bool = False) -> pd.DataFrame:
    """Trace the efficient frontier: min volatility at each of n_points target returns."""
    mean_returns, _ = _annualized_stats(returns)
    target_returns = np.linspace(mean_returns.min(), mean_returns.max(), n_points)

    frontier = []
    for target in target_returns:
        result = min_volatility_portfolio(returns, target_return=target, allow_short=allow_short)
        if result["success"]:
            frontier.append({
                "target_return": target,
                "volatility": result["expected_volatility"],
                "weights": result["weights"],
            })
    return pd.DataFrame(frontier)
