# Quant Research & Backtesting Platform

Test quantitative trading strategies on historical market data, evaluate risk,
and analyze performance through institutional-style metrics — end to end,
from a browser.

This repo implements the full roadmap in one working codebase:

| Phase | What's implemented |
|---|---|
| 1. Core MVP | Data ingestion (yfinance/Alpha Vantage), Postgres schema, 3 strategies, event-driven backtester |
| 2. Quant-level | Sharpe / Sortino / Max Drawdown / Volatility / Beta / Alpha, Markowitz optimization (`scipy.optimize`) |
| 3. Research framework | FastAPI service + React/TypeScript dashboard (equity curve, drawdown, trade history, metrics) |
| 4. Advanced | Factor investing (momentum/vol/value/quality), Monte Carlo (10k paths), walk-forward testing, grid/random search |
| 5. Resume-worthy | Dockerized: Postgres + FastAPI + React, one `docker-compose up` |

## Architecture

```
quant-platform/
├── backend/
│   └── app/
│       ├── db/            # SQLAlchemy models: stocks, prices, indicators, strategies, backtests, trades
│       ├── data/           # yfinance/Alpha Vantage ingestion + price-panel loader
│       ├── strategies/     # MovingAverageCrossover, Momentum, MeanReversion (common Strategy interface)
│       ├── backtester/     # Backtester engine: orders -> fills -> positions -> equity curve
│       ├── metrics/        # Sharpe, Sortino, Max DD, Volatility, Beta, Alpha
│       ├── optimization/   # Markowitz, Monte Carlo, walk-forward, grid/random search, factors
│       ├── api/            # FastAPI routes + Pydantic schemas
│       └── main.py         # FastAPI app entrypoint
│   └── test_core_engine.py # standalone script proving out the whole engine on synthetic data
├── frontend/
│   └── src/
│       ├── api/client.ts        # typed API client
│       ├── components/          # EquityCurve, DrawdownChart, TradeHistory, MetricStrip
│       └── App.tsx              # dashboard: configure -> run -> view results
└── docker-compose.yml
```

## How the pieces fit together

1. **Ingest** historical OHLCV data for a list of tickers into Postgres (`stocks` + `prices` tables).
2. **Define a strategy** (`POST /api/strategies`) — pick a type (`ma_crossover`, `momentum`,
   `mean_reversion`) and parameters. Every strategy implements one method:
   `generate_weights(prices) -> target portfolio weights per day`. This is the contract that
   keeps the backtester strategy-agnostic — it doesn't know or care *why* the weights are what
   they are, it just rebalances toward them.
3. **Run a backtest** (`POST /api/backtests`) — the `Backtester` walks forward day by day,
   turns weight changes into buy/sell orders, applies commission + slippage, and records the
   resulting trades, equity curve, and drawdown curve.
4. **Evaluate** — `metrics/risk.py` turns the equity curve into Sharpe, Sortino, Max Drawdown,
   annualized volatility, Beta and Alpha vs. a benchmark (defaults to SPY).
5. **Optimize** — `optimization/markowitz.py` finds the max-Sharpe or min-volatility allocation
   across a set of assets using `scipy.optimize.minimize` (SLSQP with a sum-to-1 constraint).
6. **Stress-test** — `optimization/monte_carlo.py` bootstraps 10,000 future paths from the
   strategy's historical daily returns to estimate probability of loss and Value-at-Risk;
   `optimization/walk_forward.py` rolls train/test windows forward to catch overfitting that a
   single backtest would hide; `optimization/grid_search.py` sweeps parameter combinations
   (MA windows, momentum lookback, etc.) and ranks by Sharpe.
7. **View it** — the React dashboard lets a researcher configure a backtest, run it, and see
   the equity curve, drawdown chart, trade blotter, and headline metrics update live.

## Running it

### Option A — Docker (recommended, matches Phase 5)

```bash
docker-compose up --build
```
- Backend: http://localhost:8000/docs (interactive API docs)
- Frontend: http://localhost:5173
- Postgres: localhost:5432 (user/pass/db: `quant`/`quant`/`quant_platform`)

### Option B — Run locally without Docker

```bash
cd backend
pip install -r requirements.txt
python -c "from app.db.database import init_db; init_db()"    # creates a local SQLite DB if DATABASE_URL isn't set
python -m app.data.ingestion                                    # pulls a sample of S&P 500 names + SPY/QQQ/^GSPC via yfinance
uvicorn app.main:app --reload
```

```bash
cd frontend
npm install
npm run dev
```

### Option C — Prove out the engine with zero setup

No network or database needed — runs every strategy, the backtester, all risk
metrics, Markowitz optimization, Monte Carlo, walk-forward testing, and grid
search against synthetic price data, and prints results:

```bash
cd backend
python test_core_engine.py
```

## Example workflow (once running)

```bash
# 1. Ingest data
curl -X POST http://localhost:8000/api/data/ingest \
  -H "Content-Type: application/json" \
  -d '{"tickers": ["AAPL","MSFT","AMZN","GOOGL","SPY"], "start": "2018-01-01"}'

# 2. Create a strategy
curl -X POST http://localhost:8000/api/strategies \
  -H "Content-Type: application/json" \
  -d '{"name":"MA 50/200","strategy_type":"ma_crossover","params":{"fast":50,"slow":200}}'

# 3. Run a backtest (use the id returned above)
curl -X POST http://localhost:8000/api/backtests \
  -H "Content-Type: application/json" \
  -d '{"strategy_id":1,"tickers":["AAPL","MSFT","AMZN","GOOGL"],"start_date":"2018-01-01","end_date":"2026-01-01","starting_capital":100000}'

# 4. Optimize allocation across the same tickers (Markowitz)
curl -X POST http://localhost:8000/api/optimize/markowitz \
  -H "Content-Type: application/json" \
  -d '{"tickers":["AAPL","MSFT","AMZN","GOOGL"],"start_date":"2018-01-01","end_date":"2026-01-01"}'

# 5. Monte Carlo stress-test the backtest (use the id from step 3)
curl -X POST http://localhost:8000/api/simulate/monte-carlo \
  -H "Content-Type: application/json" \
  -d '{"backtest_id":1,"n_simulations":10000,"horizon_days":252}'
```

## Design notes / what to say in an interview

- **Strategy interface is the seam.** Every strategy returns target weights, not
  buy/sell decisions — that's what makes the backtester, the walk-forward
  framework, and the grid search all reusable across every strategy without
  special-casing.
- **Costs are modeled, not ignored.** Every simulated fill pays commission +
  slippage in basis points — a naive backtest that ignores transaction costs
  systematically overstates strategy performance, especially for
  higher-turnover strategies like mean reversion.
- **Walk-forward exists to catch overfitting.** `test_core_engine.py`'s output
  shows in-sample Sharpe consistently diverging from out-of-sample Sharpe on
  synthetic (i.e., genuinely random) data — a strong reminder that a single
  backtest's Sharpe ratio is close to meaningless without out-of-sample
  validation.
- **Markowitz optimization is a real constrained optimization problem** (sum
  of weights = 1, optionally no shorting), solved with SLSQP — the same
  general-purpose nonlinear solver used across quant research, not a
  strategy-specific hack.

## Extending it

- **More strategies**: subclass `app/strategies/base.py::Strategy`, implement
  `generate_weights`, register it in `STRATEGY_REGISTRY` in `app/api/routes.py`.
- **Real fundamentals for Value/Quality factors**: `app/optimization/factors.py`
  already accepts a `fundamentals` DataFrame (P/E, ROE, debt/equity) — wire up
  a fundamentals ingestion job the same way `data/ingestion.py` does for prices.
- **Bayesian optimization**: `optimization/grid_search.py::random_search` is a
  lightweight stand-in; swap in `scikit-optimize` or `optuna` for a proper
  surrogate-model search over the same objective.
- **Auth / multi-user**: add a `users` table + JWT auth in FastAPI so strategies
  and backtests are scoped per researcher.
