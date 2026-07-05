"""
Monte Carlo simulation of future portfolio paths.

Two engines:
  - parametric: samples daily returns from a Normal(mu, sigma) fit to
    historical daily returns (fast, standard baseline).
  - bootstrap: resamples actual historical daily returns with replacement
    (captures real fat tails / skew better than the Normal assumption).
"""
import numpy as np
import pandas as pd


def simulate(returns: pd.Series, n_simulations: int = 10_000, horizon_days: int = 252,
             starting_value: float = 100_000.0, method: str = "bootstrap",
             seed: int = 42) -> dict:
    rng = np.random.default_rng(seed)
    mu, sigma = returns.mean(), returns.std()

    if method == "parametric":
        daily_returns = rng.normal(mu, sigma, size=(n_simulations, horizon_days))
    else:  # bootstrap
        hist = returns.values
        idx = rng.integers(0, len(hist), size=(n_simulations, horizon_days))
        daily_returns = hist[idx]

    growth = np.cumprod(1 + daily_returns, axis=1)
    paths = starting_value * growth
    ending_values = paths[:, -1]

    probability_of_loss = float((ending_values < starting_value).mean())
    var_95 = float(np.percentile(ending_values, 5))
    var_99 = float(np.percentile(ending_values, 1))

    percentiles = {
        "p5": float(np.percentile(ending_values, 5)),
        "p25": float(np.percentile(ending_values, 25)),
        "p50": float(np.percentile(ending_values, 50)),
        "p75": float(np.percentile(ending_values, 75)),
        "p95": float(np.percentile(ending_values, 95)),
    }

    # a small sample of paths for charting on the frontend (don't ship all 10k points)
    sample_paths = paths[rng.choice(n_simulations, size=min(200, n_simulations), replace=False)]

    return {
        "n_simulations": n_simulations,
        "horizon_days": horizon_days,
        "starting_value": starting_value,
        "mean_ending_value": float(ending_values.mean()),
        "probability_of_loss": probability_of_loss,
        "value_at_risk_95": starting_value - var_95,
        "value_at_risk_99": starting_value - var_99,
        "percentiles": percentiles,
        "sample_paths": sample_paths.tolist(),
    }
