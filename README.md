# Quant Research & Backtesting Platform

A full-stack platform for testing quantitative trading strategies on historical market data, evaluating risk, and analyzing performance through institutional-style metrics — from a browser.

Built to answer one question properly: **does this strategy actually work, or did it just get lucky on the backtest?** That's why the platform goes past raw returns into risk-adjusted metrics, Monte Carlo stress-testing, and walk-forward validation, rather than stopping at "the equity curve goes up."

<!-- Optional: add a screenshot of your dashboard once you have one
![Dashboard screenshot](docs/dashboard.png)
-->

## What it does

1. **Ingests** historical price data (stocks, ETFs, indexes) via yfinance into PostgreSQL
2. **Runs strategies** — Moving Average Crossover, Momentum, and Mean Reversion — through a shared interface, so any strategy plugs into the same backtester
3. **Backtests** with realistic commission + slippage, simulating actual orders, fills, and positions day by day
4. **Evaluates risk** with Sharpe ratio, Sortino ratio, max drawdown, volatility, and beta/alpha vs. a benchmark
5. **Optimizes portfolios** with Markowitz mean-variance optimization (max Sharpe / min volatility / efficient frontier)
6. **Stress-tests** with Monte Carlo simulation (10,000 bootstrapped paths) to estimate probability of loss and Value-at-Risk
7. **Validates out-of-sample** with walk-forward testing (rolling train/test windows) and parameter grid search — designed specifically to catch the overfitting that a single backtest hides
8. **Visualizes** everything — equity curve, drawdown, trade history, headline metrics — in a React/TypeScript dashboard

## Tech stack

| Layer | Tech |
|---|---|
| Backend | Python, FastAPI |
| Database | PostgreSQL, SQLAlchemy |
| Quant / numerical | NumPy, Pandas, SciPy (`scipy.optimize` for Markowitz) |
| Frontend | React, TypeScript, Recharts |
| Infra | Docker, docker-compose |
| Data source | yfinance |

## Architecture

```
quant-platform/
├── backend/
│   └── app/
│       ├── db/            # SQLAlchemy models: stocks, prices, strategies, backtests, trades
│       ├── data/           # yfinance ingestion + price-panel loader
│       ├── strategies/     # MovingAverageCrossover, Momentum, MeanReversion (shared interface)
│       ├── backtester/     # Core simulation engine: orders → fills → positions → equity curve
│       ├── metrics/        # Sharpe, Sortino, Max Drawdown, Volatility, Beta, Alpha
│       ├── optimization/   # Markowitz, Monte Carlo, walk-forward testing, grid/random search
│       └── api/            # FastAPI routes
├── frontend/
│   └── src/                # Dashboard: configure a backtest, view results
└── docker-compose.yml
```

**The key design decision:** every strategy implements one method — `generate_weights(prices) -> target portfolio weights per day`. The backtester doesn't know or care *why* the weights are what they are; it just rebalances toward them. That's what makes the backtester, the walk-forward framework, and the parameter search all reusable across every strategy without special-casing any of them.

## Quick start

**Requires:** Docker Desktop

```bash
git clone https://github.com/<your-username>/quant-platform.git
cd quant-platform
docker-compose up --build
```

- Backend + interactive API docs: **http://localhost:8000/docs**
- Dashboard: **http://localhost:5173**

### Try it out

```bash
# 1. Pull real price data
curl -X POST http://localhost:8000/api/data/ingest \
  -H "Content-Type: application/json" \
  -d '{"tickers": ["AAPL","MSFT","AMZN","GOOGL","SPY"], "start": "2019-01-01"}'

# 2. Define a strategy
curl -X POST http://localhost:8000/api/strategies \
  -H "Content-Type: application/json" \
  -d '{"name":"MA 50/200","strategy_type":"ma_crossover","params":{"fast":50,"slow":200}}'

# 3. Run a backtest (use the id returned above)
curl -X POST http://localhost:8000/api/backtests \
  -H "Content-Type: application/json" \
  -d '{"strategy_id":1,"tickers":["AAPL","MSFT","AMZN","GOOGL"],"start_date":"2019-01-01","end_date":"2026-01-01","starting_capital":100000}'
```

Or skip all of that and just open the dashboard at `:5173` — fill in tickers and dates, hit **Run Backtest**.

### No Docker? Prove out the core engine with zero setup

```bash
cd backend
pip install pandas numpy scipy
python test_core_engine.py
```

Runs every strategy, the backtester, all risk metrics, Markowitz optimization, Monte Carlo, and walk-forward testing against synthetic price data — no database or network required.

## Sample Output 
<img width="877" height="920" alt="image" src="https://github.com/user-attachments/assets/1f577c18-0a2b-41f1-82d1-268bdab0f199" />


## Why walk-forward testing matters here

Most backtesting projects stop at "the strategy made money in the backtest period." That's close to meaningless on its own — with enough parameters, almost any strategy can be tuned to look good on one fixed historical window. This platform's walk-forward module rolls the train/test window forward repeatedly (train 2019–2022, test 2023; train 2020–2023, test 2024; etc.) and reports in-sample vs. out-of-sample Sharpe side by side, so a strategy that only works in-sample is visible immediately rather than hidden behind one flattering number.

## Roadmap / possible extensions

- Real fundamentals data for Value and Quality factors (the factor module already accepts a fundamentals DataFrame — just needs an ingestion job)
- Swap grid search for a real Bayesian optimizer (Optuna / scikit-optimize) over the same objective
- Multi-user auth so strategies/backtests are scoped per researcher
- Options/futures support in the backtester (currently equities/ETFs/indexes only)

## License

MIT — use this however's useful to you.
