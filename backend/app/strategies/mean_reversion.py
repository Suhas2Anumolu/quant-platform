import pandas as pd
from app.strategies.base import Strategy


class MeanReversion(Strategy):
    """
    Z-score mean reversion: compute (price - rolling_mean) / rolling_std over
    `window` days. Go long assets with z-score below -entry_z (oversold),
    exit once z-score rises back above -exit_z. Equal-weighted among current
    longs. This is intentionally long-only (no shorting overbought names) to
    keep the backtester's capital accounting simple; overbought assets are
    just excluded rather than shorted.

    params: window (default 20), entry_z (default 1.0), exit_z (default 0.2)
    """
    name = "mean_reversion"

    def __init__(self, window: int = 20, entry_z: float = 1.0,
                 exit_z: float = 0.2, **kwargs):
        super().__init__(window=window, entry_z=entry_z, exit_z=exit_z, **kwargs)
        self.window = window
        self.entry_z = entry_z
        self.exit_z = exit_z

    def generate_weights(self, prices: pd.DataFrame) -> pd.DataFrame:
        rolling_mean = prices.rolling(self.window).mean()
        rolling_std = prices.rolling(self.window).std()
        zscore = (prices - rolling_mean) / rolling_std

        weights = pd.DataFrame(0.0, index=prices.index, columns=prices.columns)
        in_position = pd.Series(False, index=prices.columns)

        for date in prices.index:
            z = zscore.loc[date]
            enter = z < -self.entry_z
            exit_ = z > -self.exit_z
            in_position = (in_position | enter) & ~exit_
            active = in_position[in_position].index
            if len(active) > 0:
                weights.loc[date, active] = 1.0 / len(active)

        return weights
