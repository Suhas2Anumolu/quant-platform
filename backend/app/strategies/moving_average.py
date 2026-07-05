import pandas as pd
from app.strategies.base import Strategy


class MovingAverageCrossover(Strategy):
    """
    Buy when fast MA > slow MA, flat (0 weight) when fast MA < slow MA.
    Equal-weights across every ticker currently on a "buy" signal.

    params: fast (default 50), slow (default 200)
    """
    name = "ma_crossover"

    def __init__(self, fast: int = 50, slow: int = 200, **kwargs):
        super().__init__(fast=fast, slow=slow, **kwargs)
        self.fast = fast
        self.slow = slow

    def generate_weights(self, prices: pd.DataFrame) -> pd.DataFrame:
        fast_ma = prices.rolling(self.fast).mean()
        slow_ma = prices.rolling(self.slow).mean()
        signal = (fast_ma > slow_ma).astype(float)  # 1 = long, 0 = flat

        # equal-weight among assets currently signaling "buy"
        active_count = signal.sum(axis=1).replace(0, pd.NA)
        weights = signal.div(active_count, axis=0).fillna(0.0)
        return weights
