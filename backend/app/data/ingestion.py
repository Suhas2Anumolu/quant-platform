"""
Data ingestion: pulls historical OHLCV data and upserts it into Postgres.

Primary source: yfinance (free, no key, good coverage for stocks/ETFs/indexes).
Fallback source: Alpha Vantage (requires ALPHAVANTAGE_API_KEY env var; rate-limited
to 5 calls/min on the free tier, so it's used only as a fallback / for single tickers).

Usage:
    from app.data.ingestion import ingest_tickers
    ingest_tickers(["AAPL", "MSFT", "SPY", "^GSPC"], start="2015-01-01", end="2026-01-01")
"""
import os
import time
from datetime import datetime
from typing import List, Optional

import pandas as pd
import requests
from sqlalchemy.orm import Session

from app.db.database import SessionLocal
from app.db.models import Stock, Price, AssetType

ALPHA_VANTAGE_KEY = os.getenv("ALPHAVANTAGE_API_KEY")


def _classify(ticker: str) -> AssetType:
    if ticker.startswith("^"):
        return AssetType.INDEX
    # crude heuristic; in production cross-reference a real ETF list
    known_etfs = {"SPY", "QQQ", "IWM", "DIA",
                  "VOO", "VTI", "XLF", "XLK", "GLD"}
    if ticker.upper() in known_etfs:
        return AssetType.ETF
    return AssetType.STOCK


def fetch_yfinance(ticker: str, start: str, end: str) -> pd.DataFrame:
    """
    Uses Ticker().history() rather than yf.download(): download() is hit far
    more often by Yahoo's anti-bot throttling (returns an empty frame with a
    "possibly delisted" warning even for valid tickers), while history() is
    noticeably more reliable for the same request.
    """
    import yfinance as yf
    ticker_obj = yf.Ticker(ticker)
    df = ticker_obj.history(start=start, end=end, auto_adjust=True)
    if df.empty:
        return df
    df = df.reset_index().rename(columns={
        "Date": "date", "Open": "open", "High": "high", "Low": "low",
        "Close": "close", "Volume": "volume",
    })
    df["date"] = pd.to_datetime(df["date"]).dt.tz_localize(None)
    df["adj_close"] = df["close"]  # already adjusted since auto_adjust=True
    return df[["date", "open", "high", "low", "close", "adj_close", "volume"]]


def fetch_alpha_vantage(ticker: str) -> pd.DataFrame:
    if not ALPHA_VANTAGE_KEY:
        raise RuntimeError("ALPHAVANTAGE_API_KEY not set")
    url = (
        "https://www.alphavantage.co/query"
        f"?function=TIME_SERIES_DAILY_ADJUSTED&symbol={ticker}"
        f"&outputsize=full&apikey={ALPHA_VANTAGE_KEY}"
    )
    resp = requests.get(url, timeout=30)
    resp.raise_for_status()
    data = resp.json().get("Time Series (Daily)", {})
    rows = []
    for date_str, vals in data.items():
        rows.append({
            "date": datetime.strptime(date_str, "%Y-%m-%d").date(),
            "open": float(vals["1. open"]),
            "high": float(vals["2. high"]),
            "low": float(vals["3. low"]),
            "close": float(vals["4. close"]),
            "adj_close": float(vals["5. adjusted close"]),
            "volume": float(vals["6. volume"]),
        })
    return pd.DataFrame(rows).sort_values("date")


def get_or_create_stock(db: Session, ticker: str, name: Optional[str] = None) -> Stock:
    stock = db.query(Stock).filter(Stock.ticker == ticker).first()
    if stock:
        return stock
    stock = Stock(ticker=ticker, name=name or ticker,
                  asset_type=_classify(ticker))
    db.add(stock)
    db.commit()
    db.refresh(stock)
    return stock


def upsert_prices(db: Session, stock: Stock, df: pd.DataFrame) -> int:
    if df.empty:
        return 0
    existing_dates = {
        d for (d,) in db.query(Price.date).filter(Price.stock_id == stock.id).all()
    }
    to_add = []
    for _, row in df.iterrows():
        d = pd.to_datetime(row["date"]).date()
        if d in existing_dates:
            continue
        to_add.append(Price(
            stock_id=stock.id, date=d,
            open=float(row["open"]), high=float(row["high"]),
            low=float(row["low"]), close=float(row["close"]),
            adj_close=float(row["adj_close"]), volume=float(row["volume"]),
        ))
    db.bulk_save_objects(to_add)
    db.commit()
    return len(to_add)


def ingest_tickers(tickers: List[str], start: str = "2015-01-01",
                   end: Optional[str] = None, use_fallback: bool = False) -> dict:
    """Ingest a list of tickers, one at a time, into the database."""
    end = end or datetime.utcnow().strftime("%Y-%m-%d")
    db = SessionLocal()
    report = {}
    try:
        for ticker in tickers:
            try:
                df = fetch_yfinance(ticker, start, end)
                if df.empty and use_fallback:
                    df = fetch_alpha_vantage(ticker)
                    # respect Alpha Vantage free-tier rate limit
                    time.sleep(12)
                stock = get_or_create_stock(db, ticker)
                n = upsert_prices(db, stock, df)
                report[ticker] = f"{n} rows ingested"
            except Exception as e:
                report[ticker] = f"FAILED: {e}"
        return report
    finally:
        db.close()


SP500_SAMPLE = [
    "AAPL", "MSFT", "AMZN", "GOOGL", "META", "NVDA", "TSLA", "BRK-B", "JPM", "V",
]

if __name__ == "__main__":
    from app.db.database import init_db
    init_db()
    print(ingest_tickers(SP500_SAMPLE +
          ["SPY", "QQQ", "^GSPC"], start="2015-01-01"))
