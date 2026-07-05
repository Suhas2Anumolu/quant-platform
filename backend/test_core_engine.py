"""
Validates the core Phase 1 + Phase 2 engine (strategies, backtester, risk
metrics, Markowitz optimization, Monte Carlo, walk-forward) end-to-end using
synthetic price data, so it doesn't require network access or a live DB.

Run: python test_core_engine.py
"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))

import numpy as np
import pandas as pd

from app.strategies.moving_average import MovingAverageCrossover
from app.strategies.momentum import Momentum
from app.strategies.mean_reversion import MeanReversion
from app.backtester.engine import Backtester
from app.metrics import risk as risk_metrics
from app.optimization import markowitz, monte_carlo, walk_forward, grid_search


def make_synthetic_prices(tickers, n_days=1500, seed=7):
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range("2018-01-01", periods=n_days)
    data = {}
    for i, t in enumerate(tickers):
        drift = 0.0003 + 0.0001 * i
        vol = 0.012 + 0.003 * (i % 3)
        returns = rng.normal(drift, vol, n_days)
        prices = 100 * np.cumprod(1 + returns)
        data[t] = prices
    return pd.DataFrame(data, index=dates)


def section(title):
    print("\n" + "=" * 70)
    print(title)
    print("=" * 70)


if __name__ == "__main__":
    tickers = ["AAA", "BBB", "CCC", "DDD", "SPY_BENCH"]
    prices = make_synthetic_prices(tickers)
    bench_prices = prices[["SPY_BENCH"]]
    asset_prices = prices.drop(columns=["SPY_BENCH"])

    section("1. MOVING AVERAGE CROSSOVER BACKTEST")
    strat = MovingAverageCrossover(fast=50, slow=200)
    weights = strat.generate_weights(asset_prices)
    bt = Backtester(starting_capital=100_000)
    result = bt.run(asset_prices, weights)
    print(f"Ending value: ${result.ending_value:,.2f}  (total return {result.total_return:.2%})")
    print(f"# trades: {len(result.trades)}")

    bench_weights = pd.DataFrame(1.0, index=bench_prices.index, columns=bench_prices.columns)
    bench_result = Backtester(starting_capital=100_000).run(bench_prices, bench_weights)

    metrics = risk_metrics.full_report(result.equity_curve, bench_result.equity_curve)
    for k, v in metrics.items():
        print(f"  {k:25s}: {v:.4f}" if isinstance(v, float) else f"  {k:25s}: {v}")

    section("2. MOMENTUM STRATEGY BACKTEST")
    mom = Momentum(lookback=126, top_n=2, rebalance_freq=21)
    mom_weights = mom.generate_weights(asset_prices)
    mom_result = bt.run(asset_prices, mom_weights)
    mom_metrics = risk_metrics.full_report(mom_result.equity_curve)
    print(f"Ending value: ${mom_result.ending_value:,.2f}  Sharpe: {mom_metrics['sharpe_ratio']:.3f}  "
          f"MaxDD: {mom_metrics['max_drawdown']:.2%}")

    section("3. MEAN REVERSION STRATEGY BACKTEST")
    mr = MeanReversion(window=20, entry_z=1.0, exit_z=0.2)
    mr_weights = mr.generate_weights(asset_prices)
    mr_result = bt.run(asset_prices, mr_weights)
    mr_metrics = risk_metrics.full_report(mr_result.equity_curve)
    print(f"Ending value: ${mr_result.ending_value:,.2f}  Sharpe: {mr_metrics['sharpe_ratio']:.3f}  "
          f"MaxDD: {mr_metrics['max_drawdown']:.2%}")

    section("4. MARKOWITZ PORTFOLIO OPTIMIZATION")
    returns = asset_prices.pct_change().dropna()
    max_sharpe = markowitz.max_sharpe_portfolio(returns)
    print("Max Sharpe weights:", max_sharpe["weights"])
    print(f"  Expected return: {max_sharpe['expected_return']:.2%}  "
          f"Expected vol: {max_sharpe['expected_volatility']:.2%}  "
          f"Sharpe: {max_sharpe['sharpe_ratio']:.3f}")
    min_vol = markowitz.min_volatility_portfolio(returns)
    print("Min volatility weights:", min_vol["weights"])

    section("5. MONTE CARLO SIMULATION (10,000 paths)")
    mc = monte_carlo.simulate(result.daily_returns, n_simulations=10_000, horizon_days=252,
                               starting_value=result.ending_value, method="bootstrap")
    print(f"Mean ending value in 1yr: ${mc['mean_ending_value']:,.2f}")
    print(f"Probability of loss: {mc['probability_of_loss']:.2%}")
    print(f"95% VaR: ${mc['value_at_risk_95']:,.2f}   99% VaR: ${mc['value_at_risk_99']:,.2f}")
    print("Percentiles:", {k: f"${v:,.0f}" for k, v in mc["percentiles"].items()})

    section("6. WALK-FORWARD TESTING (train 3yr / test 1yr)")
    folds = walk_forward.run_walk_forward(
        asset_prices, lambda: MovingAverageCrossover(fast=50, slow=200),
        train_years=3, test_years=1,
    )
    summary = walk_forward.summarize_folds(folds)
    print(summary.to_string(index=False))

    section("7. GRID SEARCH PARAMETER OPTIMIZATION")
    grid_results = grid_search.grid_search(
        asset_prices, MovingAverageCrossover,
        param_grid={"fast": [20, 50], "slow": [100, 200]},
        objective="sharpe_ratio",
    )
    print(grid_results[["fast", "slow", "sharpe_ratio", "total_return", "max_drawdown"]].to_string(index=False))

    section("ALL CORE MODULES RAN SUCCESSFULLY")
