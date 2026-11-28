"""
Stage 1: the data collector.

Downloads historical "candles" (also called klines or OHLCV bars) for crypto
pairs from Binance's free public market-data API and saves them as CSV files
in the data/ folder. No account or API key is needed.

What is a candle?
    For each time period (for example one day) the exchange records:
      open   - the first traded price in the period
      high   - the highest price
      low    - the lowest price
      close  - the last traded price
      volume - how much of the coin was traded (e.g. how many BTC)

Usage examples (run from the project folder, with the venv active):
    python collector.py                              # default coins, daily candles
    python collector.py --symbols BTCUSDT SOLUSDT    # pick your own pairs
    python collector.py --interval 4h --days 90      # 4-hour candles, last 90 days

Running it again only downloads candles that are newer than what you already
have, so it is cheap to run every day.
"""

import argparse
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
import requests

# Binance offers two hosts for public market data. The first is a
# "market data only" mirror that works in more countries; if it fails we
# try the main one.
BASE_URLS = [
    "https://data-api.binance.vision",
    "https://api.binance.com",
]

DATA_DIR = Path(__file__).parent / "data"

# A few well-known pairs to start with. "USDT" is a stablecoin that tracks
# the US dollar, so BTCUSDT is "the price of 1 bitcoin in dollars".
DEFAULT_SYMBOLS = ["BTCUSDT", "ETHUSDT", "SOLUSDT"]

# Binance returns at most 1000 candles per request.
MAX_LIMIT = 1000

COLUMNS = ["time", "open", "high", "low", "close", "volume"]


def csv_path(symbol: str, interval: str) -> Path:
    """Where the CSV for one pair + interval lives, e.g. data/BTCUSDT_1d.csv."""
    return DATA_DIR / f"{symbol}_{interval}.csv"


def api_get(endpoint: str, params: dict | None = None):
    """
    Call one Binance public endpoint (e.g. "/api/v3/klines") and return the
    JSON answer. Tries each host in BASE_URLS until one works.
    """
    last_error = None
    for base in BASE_URLS:
        try:
            response = requests.get(f"{base}{endpoint}", params=params, timeout=15)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as error:
            last_error = error
    raise RuntimeError(f"Could not reach Binance ({endpoint}): {last_error}")


def fetch_klines(symbol: str, interval: str, start_ms: int, limit: int = MAX_LIMIT) -> list:
    """Ask Binance for up to `limit` candles starting at start_ms (milliseconds)."""
    params = {
        "symbol": symbol,
        "interval": interval,
        "startTime": start_ms,
        "limit": limit,
    }
    return api_get("/api/v3/klines", params)


def to_dataframe(raw: list) -> pd.DataFrame:
    """
    Turn Binance's raw lists into a tidy table.

    Each raw candle is a list like:
    [open_time, open, high, low, close, volume, close_time, ...more fields]
    We keep only the first six fields.
    """
    df = pd.DataFrame([row[:6] for row in raw], columns=COLUMNS)
    df["time"] = pd.to_datetime(df["time"], unit="ms", utc=True)
    for col in ["open", "high", "low", "close", "volume"]:
        df[col] = df[col].astype(float)
    return df


def load_existing(symbol: str, interval: str) -> pd.DataFrame | None:
    """Read data we already saved, if any."""
    path = csv_path(symbol, interval)
    if not path.exists():
        return None
    df = pd.read_csv(path, parse_dates=["time"])
    df["time"] = pd.to_datetime(df["time"], utc=True)
    return df


def collect(symbol: str, interval: str = "1d", days: int = 365) -> pd.DataFrame:
    """Download (or top up) the candles for one pair and save them to CSV."""
    existing = load_existing(symbol, interval)

    if existing is not None and not existing.empty:
        # Start from the last candle we have. We re-download it because the
        # most recent candle may still have been "in progress" last time.
        start = existing["time"].max()
    else:
        start = datetime.now(timezone.utc) - timedelta(days=days)

    start_ms = int(start.timestamp() * 1000)
    new_parts = []

    # Keep asking for the next page until Binance has nothing newer.
    while True:
        raw = fetch_klines(symbol, interval, start_ms)
        if not raw:
            break
        new_parts.append(to_dataframe(raw))
        if len(raw) < MAX_LIMIT:
            break
        start_ms = raw[-1][0] + 1  # just after the last candle we received
        time.sleep(0.2)  # be polite to the free API

    frames = [f for f in [existing, *new_parts] if f is not None and not f.empty]
    if not frames:
        print(f"{symbol}: no data returned (is the symbol spelled right?)")
        return pd.DataFrame(columns=COLUMNS)

    df = (
        pd.concat(frames)
        .drop_duplicates(subset="time", keep="last")  # newest copy wins
        .sort_values("time")
        .reset_index(drop=True)
    )

    DATA_DIR.mkdir(exist_ok=True)
    df.to_csv(csv_path(symbol, interval), index=False)
    print(f"{symbol} {interval}: {len(df)} candles saved, latest {df['time'].max():%Y-%m-%d %H:%M} UTC")
    return df


def main():
    parser = argparse.ArgumentParser(description="Download crypto candles from Binance.")
    parser.add_argument("--symbols", nargs="+", default=DEFAULT_SYMBOLS,
                        help="Trading pairs, e.g. BTCUSDT ETHUSDT")
    parser.add_argument("--interval", default="1d",
                        help="Candle size: 1m, 5m, 15m, 1h, 4h, 1d, 1w ...")
    parser.add_argument("--days", type=int, default=365,
                        help="How far back to go on the first download")
    args = parser.parse_args()

    for symbol in args.symbols:
        try:
            collect(symbol.upper(), args.interval, args.days)
        except RuntimeError as error:
            print(error)


if __name__ == "__main__":
    main()
