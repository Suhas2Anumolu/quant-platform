"""
Loads price data out of Postgres into the wide DataFrame[date, ticker]
format that strategies/backtester/optimizer all expect.
"""
import pandas as pd
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.db.models import Stock, Price


def load_price_panel(db: Session, tickers: list, start_date: str, end_date: str,
                      field: str = "adj_close") -> pd.DataFrame:
    stocks = db.query(Stock).filter(Stock.ticker.in_(tickers)).all()
    ticker_to_id = {s.ticker: s.id for s in stocks}

    frames = {}
    for ticker, stock_id in ticker_to_id.items():
        rows = (
            db.query(Price.date, getattr(Price, field))
            .filter(Price.stock_id == stock_id, Price.date >= start_date, Price.date <= end_date)
            .order_by(Price.date)
            .all()
        )
        if rows:
            dates, values = zip(*rows)
            frames[ticker] = pd.Series(values, index=pd.to_datetime(dates))

    if not frames:
        return pd.DataFrame()

    panel = pd.DataFrame(frames).sort_index()
    return panel.ffill().dropna(how="all")
