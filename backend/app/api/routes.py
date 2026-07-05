from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
import pandas as pd

from app.db.database import get_db
from app.db.models import Strategy, Backtest, Trade, EquityPoint
from app.api import schemas
from app.data.loader import load_price_panel
from app.data.ingestion import ingest_tickers
from app.backtester.engine import Backtester
from app.metrics import risk as risk_metrics
from app.optimization import markowitz, monte_carlo

from app.strategies.moving_average import MovingAverageCrossover
from app.strategies.momentum import Momentum
from app.strategies.mean_reversion import MeanReversion

router = APIRouter()

STRATEGY_REGISTRY = {
    "ma_crossover": MovingAverageCrossover,
    "momentum": Momentum,
    "mean_reversion": MeanReversion,
}


# ---------- Data ingestion ----------

@router.post("/data/ingest")
def ingest(request: schemas.IngestRequest):
    report = ingest_tickers(request.tickers, start=request.start, end=request.end)
    return {"report": report}


# ---------- Strategies ----------

@router.post("/strategies", response_model=schemas.StrategyOut)
def create_strategy(payload: schemas.StrategyCreate, db: Session = Depends(get_db)):
    if payload.strategy_type not in STRATEGY_REGISTRY:
        raise HTTPException(400, f"Unknown strategy_type. Choose from {list(STRATEGY_REGISTRY)}")
    strategy = Strategy(name=payload.name, strategy_type=payload.strategy_type, params=payload.params)
    db.add(strategy)
    db.commit()
    db.refresh(strategy)
    return strategy


@router.get("/strategies", response_model=list[schemas.StrategyOut])
def list_strategies(db: Session = Depends(get_db)):
    return db.query(Strategy).all()


# ---------- Backtesting ----------

@router.post("/backtests", response_model=schemas.BacktestOut)
def run_backtest(request: schemas.BacktestRequest, db: Session = Depends(get_db)):
    strategy_row = db.query(Strategy).filter(Strategy.id == request.strategy_id).first()
    if not strategy_row:
        raise HTTPException(404, "Strategy not found")

    strategy_cls = STRATEGY_REGISTRY[strategy_row.strategy_type]
    strategy = strategy_cls(**(strategy_row.params or {}))

    prices = load_price_panel(db, request.tickers, request.start_date, request.end_date)
    if prices.empty:
        raise HTTPException(400, "No price data found for given tickers/date range. Ingest data first.")

    weights = strategy.generate_weights(prices)
    bt = Backtester(starting_capital=request.starting_capital)
    result = bt.run(prices, weights)

    benchmark_equity = None
    if request.benchmark_ticker:
        bm_prices = load_price_panel(db, [request.benchmark_ticker], request.start_date, request.end_date)
        if not bm_prices.empty:
            bm_weights = pd.DataFrame(1.0, index=bm_prices.index, columns=bm_prices.columns)
            bm_result = Backtester(starting_capital=request.starting_capital).run(bm_prices, bm_weights)
            benchmark_equity = bm_result.equity_curve

    metrics = risk_metrics.full_report(result.equity_curve, benchmark_equity)

    backtest_row = Backtest(
        strategy_id=strategy_row.id, tickers=request.tickers,
        start_date=request.start_date, end_date=request.end_date,
        starting_capital=request.starting_capital,
        ending_value=result.ending_value, total_return=metrics["total_return"],
        sharpe_ratio=metrics["sharpe_ratio"], sortino_ratio=metrics["sortino_ratio"],
        max_drawdown=metrics["max_drawdown"], volatility=metrics["annualized_volatility"],
        beta=metrics.get("beta"),
    )
    db.add(backtest_row)
    db.commit()
    db.refresh(backtest_row)

    for t in result.trades:
        db.add(Trade(backtest_id=backtest_row.id, ticker=t.ticker, date=t.date,
                      side=t.side, quantity=t.quantity, price=t.price, value=t.value))
    for date, value in result.equity_curve.items():
        db.add(EquityPoint(backtest_id=backtest_row.id, date=date, portfolio_value=value,
                            cash=result.cash_curve[date], drawdown=result.drawdown_curve[date]))
    db.commit()

    return schemas.BacktestOut(
        id=backtest_row.id,
        metrics=metrics,
        equity_curve={str(d.date()): v for d, v in result.equity_curve.items()},
        drawdown_curve={str(d.date()): v for d, v in result.drawdown_curve.items()},
        trades=[t.__dict__ for t in result.trades],
    )


@router.get("/backtests/{backtest_id}")
def get_backtest(backtest_id: int, db: Session = Depends(get_db)):
    bt = db.query(Backtest).filter(Backtest.id == backtest_id).first()
    if not bt:
        raise HTTPException(404, "Backtest not found")
    return {
        "id": bt.id,
        "strategy_id": bt.strategy_id,
        "tickers": bt.tickers,
        "start_date": str(bt.start_date),
        "end_date": str(bt.end_date),
        "ending_value": bt.ending_value,
        "total_return": bt.total_return,
        "sharpe_ratio": bt.sharpe_ratio,
        "sortino_ratio": bt.sortino_ratio,
        "max_drawdown": bt.max_drawdown,
        "volatility": bt.volatility,
        "beta": bt.beta,
    }


@router.get("/backtests")
def compare_backtests(ids: str, db: Session = Depends(get_db)):
    """Compare multiple backtests side by side: GET /backtests?ids=1,2,3"""
    id_list = [int(i) for i in ids.split(",")]
    rows = db.query(Backtest).filter(Backtest.id.in_(id_list)).all()
    return [{
        "id": r.id, "total_return": r.total_return, "sharpe_ratio": r.sharpe_ratio,
        "sortino_ratio": r.sortino_ratio, "max_drawdown": r.max_drawdown,
        "volatility": r.volatility, "beta": r.beta,
    } for r in rows]


# ---------- Portfolio optimization (Markowitz) ----------

@router.post("/optimize/markowitz")
def optimize_markowitz(request: schemas.OptimizationRequest, db: Session = Depends(get_db)):
    prices = load_price_panel(db, request.tickers, request.start_date, request.end_date)
    if prices.empty:
        raise HTTPException(400, "No price data found. Ingest data first.")
    returns = prices.pct_change().dropna()

    return {
        "max_sharpe": markowitz.max_sharpe_portfolio(returns, request.risk_free_rate, request.allow_short),
        "min_volatility": markowitz.min_volatility_portfolio(returns, allow_short=request.allow_short),
        "efficient_frontier": markowitz.efficient_frontier(returns, allow_short=request.allow_short).to_dict("records"),
    }


# ---------- Monte Carlo ----------

@router.post("/simulate/monte-carlo")
def run_monte_carlo(request: schemas.MonteCarloRequest, db: Session = Depends(get_db)):
    points = (
        db.query(EquityPoint)
        .filter(EquityPoint.backtest_id == request.backtest_id)
        .order_by(EquityPoint.date)
        .all()
    )
    if not points:
        raise HTTPException(404, "Backtest not found or has no equity curve")

    equity = pd.Series([p.portfolio_value for p in points],
                        index=[p.date for p in points])
    returns = equity.pct_change().dropna()

    return monte_carlo.simulate(
        returns, n_simulations=request.n_simulations,
        horizon_days=request.horizon_days,
        starting_value=float(equity.iloc[-1]), method=request.method,
    )
