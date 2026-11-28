"""
TEMPLATE: copy this file to start a new indicator.

    cp indicators/_template.py indicators/my_indicator.py

Then rename the function, fill in the maths, and add
`my_indicator` to the import line at the bottom of indicators/__init__.py.

(This file starts with an underscore and is NOT imported, so it never shows
up in the dashboard.)
"""

import pandas as pd

from . import indicator


@indicator(
    "My Indicator",          # name shown in the dashboard
    overlay=False,           # True = on the price chart, False = its own panel
    description="What it shows, in one plain sentence.",
    params={"window": 10},   # settings the dashboard lets you tweak
    levels=[],               # optional horizontal reference lines
)
def my_indicator(df: pd.DataFrame, window: int = 10) -> pd.Series:
    # df has columns: time, open, high, low, close, volume
    # Example: how far the close is from its N-candle average, in percent.
    average = df["close"].rolling(window).mean()
    return ((df["close"] / average - 1) * 100).rename(f"My Indicator {window}")
