import pandas as pd
from app.strategies.base import Strategy


class Momentum(Strategy):
    """
    Cross-sectional momentum: rank assets by trailing return over `lookback`
    days, go equal-weight long the top `top_n`, avoid ("sell" / stay out of)
    the rest. Rebalanced every `rebalance_freq` trading days.

    params: lookback (default 126 ~ 6mo), top_n (default 3), rebalance_freq (default 21)
    """
    name = "momentum"

    def __init__(self, lookback: int = 126, top_n: int = 3,
                 rebalance_freq: int = 21, **kwargs):
        super().__init__(lookback=lookback, top_n=top_n,
                          rebalance_freq=rebalance_freq, **kwargs)
        self.lookback = lookback
        self.top_n = top_n
        self.rebalance_freq = rebalance_freq

    def generate_weights(self, prices: pd.DataFrame) -> pd.DataFrame:
        trailing_return = prices.pct_change(self.lookback)
        weights = pd.DataFrame(0.0, index=prices.index, columns=prices.columns)

        rebalance_dates = prices.index[self.lookback::self.rebalance_freq]
        last_weights = pd.Series(0.0, index=prices.columns)

        for date in prices.index:
            if date in rebalance_dates:
                row = trailing_return.loc[date].dropna()
                top = row.sort_values(ascending=False).head(self.top_n)
                top = top[top > 0]  # only go long assets with positive momentum
                last_weights = pd.Series(0.0, index=prices.columns)
                if len(top) > 0:
                    last_weights[top.index] = 1.0 / len(top)
            weights.loc[date] = last_weights

        return weights
