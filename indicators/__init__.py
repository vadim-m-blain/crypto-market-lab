"""
The indicators package.

Every indicator lives in its own small file in this folder and registers
itself with the @indicator decorator below. The dashboard simply loops over
everything that is registered, so to add a new indicator you only need to:

    1. Create a new file here, e.g. indicators/macd.py
    2. Write a function that takes the price table (a pandas DataFrame with
       columns time, open, high, low, close, volume) and returns a pandas
       Series (one line) or DataFrame (several lines).
    3. Put @indicator(...) above it.
    4. Import the file at the bottom of this __init__.py.

That's it. See indicators/_template.py for a copy-paste starting point.
"""

from dataclasses import dataclass, field
from typing import Callable

import pandas as pd


@dataclass
class Indicator:
    name: str                 # shown in the dashboard
    func: Callable            # the function that does the maths
    overlay: bool             # True = draw on top of the price chart, False = own panel
    description: str          # one-line plain-English explanation
    params: dict = field(default_factory=dict)  # tunable settings and their defaults
    levels: list = field(default_factory=list)  # reference lines, e.g. RSI 30 / 70

    def compute(self, df: pd.DataFrame, **params):
        settings = {**self.params, **params}
        return self.func(df, **settings)


# name -> Indicator. Filled in automatically by the @indicator decorator.
REGISTRY: dict[str, Indicator] = {}


def indicator(name, overlay=False, description="", params=None, levels=None):
    """Decorator that adds a function to the REGISTRY."""
    def wrap(func):
        REGISTRY[name] = Indicator(
            name=name,
            func=func,
            overlay=overlay,
            description=description,
            params=params or {},
            levels=levels or [],
        )
        return func
    return wrap


# Importing these files runs their @indicator decorators.
from . import moving_averages, rsi, volatility  # noqa: E402,F401
