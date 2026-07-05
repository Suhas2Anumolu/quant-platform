"""
Institutional-style performance & risk metrics computed from a daily
returns series (and optionally a benchmark returns series for beta).
"""
import numpy as np
import pandas as pd

TRADING_DAYS = 252


def annualized_return(returns: pd.Series) -> float:
    if len(returns) == 0:
        return 0.0
    cumulative = (1 + returns).prod()
    years = len(returns) / TRADING_DAYS
    return cumulative ** (1 / years) - 1 if years > 0 else 0.0


def annualized_volatility(returns: pd.Series) -> float:
    return float(returns.std() * np.sqrt(TRADING_DAYS))


def sharpe_ratio(returns: pd.Series, risk_free_rate: float = 0.0) -> float:
    """Annualized Sharpe ratio. risk_free_rate is annual (e.g. 0.04 = 4%)."""
    excess = returns - risk_free_rate / TRADING_DAYS
    std = excess.std()
    if std == 0 or np.isnan(std):
        return 0.0
    return float(excess.mean() / std * np.sqrt(TRADING_DAYS))


def sortino_ratio(returns: pd.Series, risk_free_rate: float = 0.0) -> float:
    """Like Sharpe, but only penalizes downside deviation."""
    excess = returns - risk_free_rate / TRADING_DAYS
    downside = excess[excess < 0]
    downside_std = downside.std()
    if downside_std == 0 or np.isnan(downside_std):
        return 0.0
    return float(excess.mean() / downside_std * np.sqrt(TRADING_DAYS))


def max_drawdown(equity_curve: pd.Series) -> float:
    """Worst peak-to-trough decline, expressed as a negative fraction."""
    running_max = equity_curve.cummax()
    drawdown = equity_curve / running_max - 1.0
    return float(drawdown.min())


def beta(returns: pd.Series, benchmark_returns: pd.Series) -> float:
    """Market exposure: cov(strategy, benchmark) / var(benchmark)."""
    aligned = pd.concat([returns, benchmark_returns], axis=1).dropna()
    if len(aligned) < 2:
        return np.nan
    cov_matrix = aligned.cov()
    var_bm = cov_matrix.iloc[1, 1]
    if var_bm == 0:
        return np.nan
    return float(cov_matrix.iloc[0, 1] / var_bm)


def alpha(returns: pd.Series, benchmark_returns: pd.Series,
          risk_free_rate: float = 0.0) -> float:
    """Annualized Jensen's alpha (CAPM excess return not explained by beta)."""
    b = beta(returns, benchmark_returns)
    if np.isnan(b):
        return np.nan
    port_ret = annualized_return(returns)
    bm_ret = annualized_return(benchmark_returns)
    return float(port_ret - (risk_free_rate + b * (bm_ret - risk_free_rate)))


def full_report(equity_curve: pd.Series, benchmark_equity: pd.Series = None,
                 risk_free_rate: float = 0.04) -> dict:
    """One-stop summary of every metric, ready to serialize to JSON for the API/frontend."""
    returns = equity_curve.pct_change().dropna()
    report = {
        "total_return": float(equity_curve.iloc[-1] / equity_curve.iloc[0] - 1.0),
        "annualized_return": annualized_return(returns),
        "annualized_volatility": annualized_volatility(returns),
        "sharpe_ratio": sharpe_ratio(returns, risk_free_rate),
        "sortino_ratio": sortino_ratio(returns, risk_free_rate),
        "max_drawdown": max_drawdown(equity_curve),
    }
    if benchmark_equity is not None:
        bm_returns = benchmark_equity.pct_change().dropna()
        report["beta"] = beta(returns, bm_returns)
        report["alpha"] = alpha(returns, bm_returns, risk_free_rate)
    return report
