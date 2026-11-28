"""
Small checks that the indicator maths behaves as expected.
Run with:  pytest
"""

import numpy as np
import pandas as pd

from indicators import REGISTRY


def prices(closes):
    """Build a fake price table from a list of closing prices."""
    closes = pd.Series(closes, dtype=float)
    return pd.DataFrame({
        "time": pd.date_range("2024-01-01", periods=len(closes), freq="D", tz="UTC"),
        "open": closes, "high": closes, "low": closes, "close": closes,
        "volume": 1.0,
    })


def test_sma_is_plain_average():
    df = prices([1, 2, 3, 4, 5])
    result = REGISTRY["SMA"].compute(df, window=3)
    assert np.isnan(result.iloc[1])
    assert result.iloc[2] == 2  # (1+2+3)/3
    assert result.iloc[4] == 4  # (3+4+5)/3


def test_rsi_is_100_when_price_only_rises():
    df = prices(range(1, 40))
    assert REGISTRY["RSI"].compute(df, window=14).iloc[-1] == 100


def test_rsi_is_0_when_price_only_falls():
    df = prices(range(40, 1, -1))
    assert REGISTRY["RSI"].compute(df, window=14).iloc[-1] == 0


def test_rsi_stays_between_0_and_100():
    rng = np.random.default_rng(0)
    df = prices(100 + rng.normal(0, 1, 300).cumsum())
    rsi = REGISTRY["RSI"].compute(df).dropna()
    assert rsi.between(0, 100).all()


def test_volatility_is_zero_for_flat_price():
    df = prices([10] * 50)
    assert REGISTRY["Volatility"].compute(df, window=30).iloc[-1] == 0


def test_bollinger_bands_surround_the_middle():
    rng = np.random.default_rng(1)
    df = prices(100 + rng.normal(0, 1, 100).cumsum())
    bands = REGISTRY["Bollinger Bands"].compute(df).dropna()
    assert (bands["BB upper"] >= bands["BB middle"]).all()
    assert (bands["BB lower"] <= bands["BB middle"]).all()
