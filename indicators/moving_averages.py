"""
Moving averages: the average closing price over the last N candles.

They smooth out day-to-day noise so the overall direction (the "trend") is
easier to see.

    SMA (simple)      - every one of the last N closes counts equally.
    EMA (exponential) - recent closes count more, so it reacts faster.

A common thing traders watch: when price is above a long moving average
(like the 200-day) the trend is often described as "up". When a short average
crosses above a long one it's called a "golden cross"; below is a "death
cross". These are descriptions of what already happened, not predictions.
"""

import pandas as pd

from . import indicator


@indicator(
    "SMA",
    overlay=True,
    description="Simple moving average: plain average of the last N closes.",
    params={"window": 20},
)
def sma(df: pd.DataFrame, window: int = 20) -> pd.Series:
    return df["close"].rolling(window).mean().rename(f"SMA {window}")


@indicator(
    "EMA",
    overlay=True,
    description="Exponential moving average: like SMA but recent prices weigh more.",
    params={"window": 50},
)
def ema(df: pd.DataFrame, window: int = 50) -> pd.Series:
    # adjust=False is the formula most charting sites use.
    return df["close"].ewm(span=window, adjust=False).mean().rename(f"EMA {window}")
