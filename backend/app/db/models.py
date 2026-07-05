"""
Core schema.

    stocks       -> master list of tickers (stocks / ETFs / indexes)
    prices       -> daily OHLCV history per ticker
    indicators   -> derived technical indicators per ticker/date (cache layer)
    strategies   -> user-defined strategy configs (type + params, JSON)
    backtests    -> a single run of a strategy over a date range
    trades       -> individual simulated fills belonging to a backtest
    equity_curve -> daily portfolio value belonging to a backtest
"""
from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Float, Date, DateTime, ForeignKey, JSON, Enum
)
from sqlalchemy.orm import relationship
import enum

from app.db.database import Base


class AssetType(str, enum.Enum):
    STOCK = "stock"
    ETF = "etf"
    INDEX = "index"


class Stock(Base):
    __tablename__ = "stocks"

    id = Column(Integer, primary_key=True)
    ticker = Column(String(10), unique=True, nullable=False, index=True)
    name = Column(String(255))
    sector = Column(String(100), nullable=True)
    asset_type = Column(Enum(AssetType), default=AssetType.STOCK)

    prices = relationship("Price", back_populates="stock", cascade="all, delete-orphan")
    indicators = relationship("Indicator", back_populates="stock", cascade="all, delete-orphan")


class Price(Base):
    __tablename__ = "prices"

    id = Column(Integer, primary_key=True)
    stock_id = Column(Integer, ForeignKey("stocks.id"), nullable=False, index=True)
    date = Column(Date, nullable=False, index=True)
    open = Column(Float)
    high = Column(Float)
    low = Column(Float)
    close = Column(Float)
    adj_close = Column(Float)
    volume = Column(Float)

    stock = relationship("Stock", back_populates="prices")


class Indicator(Base):
    __tablename__ = "indicators"

    id = Column(Integer, primary_key=True)
    stock_id = Column(Integer, ForeignKey("stocks.id"), nullable=False, index=True)
    date = Column(Date, nullable=False, index=True)
    name = Column(String(50))   # e.g. "sma_50", "sma_200", "rsi_14"
    value = Column(Float)

    stock = relationship("Stock", back_populates="indicators")


class Strategy(Base):
    __tablename__ = "strategies"

    id = Column(Integer, primary_key=True)
    name = Column(String(255), nullable=False)
    strategy_type = Column(String(50), nullable=False)   # "ma_crossover" | "momentum" | "mean_reversion"
    params = Column(JSON, default=dict)                  # e.g. {"fast": 50, "slow": 200}
    created_at = Column(DateTime, default=datetime.utcnow)

    backtests = relationship("Backtest", back_populates="strategy", cascade="all, delete-orphan")


class Backtest(Base):
    __tablename__ = "backtests"

    id = Column(Integer, primary_key=True)
    strategy_id = Column(Integer, ForeignKey("strategies.id"), nullable=False)
    tickers = Column(JSON)              # list of tickers used
    start_date = Column(Date)
    end_date = Column(Date)
    starting_capital = Column(Float)
    created_at = Column(DateTime, default=datetime.utcnow)

    # cached summary metrics (also recomputable from trades/equity_curve)
    ending_value = Column(Float, nullable=True)
    total_return = Column(Float, nullable=True)
    sharpe_ratio = Column(Float, nullable=True)
    sortino_ratio = Column(Float, nullable=True)
    max_drawdown = Column(Float, nullable=True)
    volatility = Column(Float, nullable=True)
    beta = Column(Float, nullable=True)

    strategy = relationship("Strategy", back_populates="backtests")
    trades = relationship("Trade", back_populates="backtest", cascade="all, delete-orphan")
    equity_curve = relationship("EquityPoint", back_populates="backtest", cascade="all, delete-orphan")


class Trade(Base):
    __tablename__ = "trades"

    id = Column(Integer, primary_key=True)
    backtest_id = Column(Integer, ForeignKey("backtests.id"), nullable=False, index=True)
    ticker = Column(String(10))
    date = Column(Date)
    side = Column(String(4))          # "BUY" | "SELL"
    quantity = Column(Float)
    price = Column(Float)
    value = Column(Float)

    backtest = relationship("Backtest", back_populates="trades")


class EquityPoint(Base):
    __tablename__ = "equity_curve"

    id = Column(Integer, primary_key=True)
    backtest_id = Column(Integer, ForeignKey("backtests.id"), nullable=False, index=True)
    date = Column(Date)
    portfolio_value = Column(Float)
    cash = Column(Float)
    drawdown = Column(Float)

    backtest = relationship("Backtest", back_populates="equity_curve")
