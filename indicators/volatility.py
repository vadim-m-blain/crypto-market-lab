"""
Volatility: how much the price jumps around.

We measure it as the standard deviation of daily percentage returns over the
last N candles, then "annualise" it so different coins and periods can be
compared. Crypto trades every day, so a year has 365 daily candles.

    40%  annualised volatility is calm for crypto
    80%+ is wild (for comparison, big US stock indexes are often 15-20%)

Higher volatility means bigger possible gains AND bigger possible losses.
"""

import numpy as np
import pandas as pd

from . import indicator


@indicator(
    "Volatility",
    overlay=False,
    description="Annualised volatility (%) of returns over the last N candles.",
    params={"window": 30, "periods_per_year": 365},
)
def volatility(df: pd.DataFrame, window: int = 30, periods_per_year: int = 365) -> pd.Series:
    returns = df["close"].pct_change()
    vol = returns.rolling(window).std() * np.sqrt(periods_per_year) * 100
    return vol.rename(f"Volatility {window} (%)")


@indicator(
    "Bollinger Bands",
    overlay=True,
    description="SMA with bands 2 standard deviations above and below. Bands widen when volatility rises.",
    params={"window": 20, "num_std": 2},
)
def bollinger(df: pd.DataFrame, window: int = 20, num_std: float = 2) -> pd.DataFrame:
    mid = df["close"].rolling(window).mean()
    std = df["close"].rolling(window).std()
    return pd.DataFrame({
        "BB upper": mid + num_std * std,
        "BB middle": mid,
        "BB lower": mid - num_std * std,
    })
