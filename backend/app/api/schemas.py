from typing import List, Optional, Dict, Any
from pydantic import BaseModel


class StrategyCreate(BaseModel):
    name: str
    strategy_type: str          # "ma_crossover" | "momentum" | "mean_reversion"
    params: Dict[str, Any] = {}


class StrategyOut(BaseModel):
    id: int
    name: str
    strategy_type: str
    params: Dict[str, Any]

    class Config:
        from_attributes = True


class BacktestRequest(BaseModel):
    strategy_id: int
    tickers: List[str]
    start_date: str
    end_date: str
    starting_capital: float = 100_000.0
    benchmark_ticker: Optional[str] = "SPY"


class BacktestOut(BaseModel):
    id: int
    metrics: Dict[str, Any]
    equity_curve: Dict[str, float]
    drawdown_curve: Dict[str, float]
    trades: List[Dict[str, Any]]


class OptimizationRequest(BaseModel):
    tickers: List[str]
    start_date: str
    end_date: str
    risk_free_rate: float = 0.04
    allow_short: bool = False


class MonteCarloRequest(BaseModel):
    backtest_id: int
    n_simulations: int = 10_000
    horizon_days: int = 252
    method: str = "bootstrap"


class IngestRequest(BaseModel):
    tickers: List[str]
    start: str = "2015-01-01"
    end: Optional[str] = None
