"""
Every strategy takes a wide DataFrame of adjusted-close prices
(index = date, columns = tickers) and returns a DataFrame of target
portfolio weights on the same index/columns, each row summing to <= 1.0.

This "target weights" contract is what lets the Backtester stay strategy-
agnostic: it just rebalances toward whatever weights the strategy emits.
"""
from abc import ABC, abstractmethod
import pandas as pd


class Strategy(ABC):
    name: str = "base"

    def __init__(self, **params):
        self.params = params

    @abstractmethod
    def generate_weights(self, prices: pd.DataFrame) -> pd.DataFrame:
        """
        prices: DataFrame[date, ticker] of adjusted close prices.
        returns: DataFrame[date, ticker] of target portfolio weights (0..1 each row).
        """
        raise NotImplementedError

    def __repr__(self):
        return f"<{self.__class__.__name__} {self.params}>"
