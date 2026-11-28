"""
RSI (Relative Strength Index), invented by J. Welles Wilder in 1978.

It compares the size of recent up-moves with recent down-moves and squeezes
the result into a 0-100 scale:

    RSI near 100 -> recent candles have been mostly up
    RSI near 0   -> recent candles have been mostly down

Traditionally above 70 is called "overbought" and below 30 "oversold". In
strong trends RSI can stay above 70 (or below 30) for a long time, so on its
own it is not a buy or sell signal.

How it's calculated:
    1. change = today's close - yesterday's close
    2. gains  = the positive changes (0 otherwise); losses = the negative ones, made positive
    3. average them with Wilder's smoothing (an EMA with alpha = 1 / window)
    4. RS  = average gain / average loss
    5. RSI = 100 - 100 / (1 + RS)
"""

import pandas as pd

from . import indicator


@indicator(
    "RSI",
    overlay=False,
    description="0-100 momentum gauge. Above 70 'overbought', below 30 'oversold'.",
    params={"window": 14},
    levels=[30, 70],
)
def rsi(df: pd.DataFrame, window: int = 14) -> pd.Series:
    change = df["close"].diff()
    gains = change.clip(lower=0)
    losses = -change.clip(upper=0)

    avg_gain = gains.ewm(alpha=1 / window, adjust=False, min_periods=window).mean()
    avg_loss = losses.ewm(alpha=1 / window, adjust=False, min_periods=window).mean()

    rs = avg_gain / avg_loss
    result = 100 - 100 / (1 + rs)
    # If there were no losses at all, RS is infinite and RSI is 100.
    result = result.where(avg_loss != 0, 100.0)
    result[avg_gain.isna()] = float("nan")
    return result.rename(f"RSI {window}")
