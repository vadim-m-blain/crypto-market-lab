"""
Screener: find newer and less-followed coins on Binance.

"Less-followed" is hard to measure directly, so we use two clues the free
Binance API gives us:
    - 24h volume in dollars: how much money changed hands in the last day
    - 24h trade count: how many separate trades happened

"Newer" means recently listed on Binance. Binance doesn't publish listing
dates, so we ask for each pair's very first daily candle; its date is the day
trading started. Those dates never change, so they're saved in
data/listing_dates.json and only downloaded once per coin.

Important: Binance only lists coins that passed its own review, so the
smallest and newest coins out there (thousands of them on decentralised
exchanges) never show up here. That's a feature for a learner: even the
"small" coins here are far less risky than random new tokens elsewhere.

Usage:
    python screener.py               # newest listings
    python screener.py --mode quiet  # least-traded coins
"""

import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

import numpy as np
import pandas as pd

import collector

LISTING_CACHE = collector.DATA_DIR / "listing_dates.json"

# Bases that are stablecoins (they track a currency, so there's nothing to
# analyse) or fiat currencies.
STABLECOINS = {
    "USDC", "FDUSD", "TUSD", "BUSD", "DAI", "USDP", "USDE", "PYUSD", "USD1",
    "EUR", "EURI", "AEUR", "GBP", "TRY", "BRL", "XUSD", "USDS", "RLUSD", "BFUSD",
}

# Thresholds for the risk flags. Tweak them and see what changes!
NEW_DAYS = 90                 # younger than this = "very new"
THIN_VOLUME = 1_000_000       # less than $1M traded per day = "thin trading"
FEW_TRADES = 5_000            # fewer trades than this per day = "few traders"
WILD_VOLATILITY = 150         # annualised volatility above this % = "extreme"
PUMP_30D = 100                # up more than this % in 30 days = "pumped"
FAR_FROM_PEAK = -70           # more than this % below the highest close = "crashed"


# ------------------------------------------------------------ talking to Binance

def usdt_pairs() -> list[str]:
    """All coins currently trading against USDT, minus stablecoins and leveraged tokens."""
    info = collector.api_get("/api/v3/exchangeInfo", {"permissions": "SPOT"})
    pairs = []
    for s in info["symbols"]:
        base = s["baseAsset"]
        if s["status"] != "TRADING" or s["quoteAsset"] != "USDT":
            continue
        if base in STABLECOINS:
            continue
        # Old leveraged tokens like BTCUP / BTCDOWN behave very differently.
        if base.endswith(("UP", "DOWN", "BULL", "BEAR")) and len(base) > 4:
            continue
        pairs.append(s["symbol"])
    return pairs


def tickers_24h() -> pd.DataFrame:
    """Last-24-hour stats for every pair in a single request."""
    raw = collector.api_get("/api/v3/ticker/24hr")
    df = pd.DataFrame(raw)[["symbol", "lastPrice", "priceChangePercent", "quoteVolume", "count"]]
    df = df.rename(columns={
        "lastPrice": "price",
        "priceChangePercent": "change_24h_%",
        "quoteVolume": "volume_24h_usd",
        "count": "trades_24h",
    })
    for col in ["price", "change_24h_%", "volume_24h_usd", "trades_24h"]:
        df[col] = df[col].astype(float)
    return df


def listing_dates(symbols: list[str], progress=None) -> dict[str, str]:
    """
    First trading day for each symbol, as "YYYY-MM-DD". Uses the cache file
    and only downloads the ones we don't know yet.
    """
    cache = json.loads(LISTING_CACHE.read_text()) if LISTING_CACHE.exists() else {}
    missing = [s for s in symbols if s not in cache]

    def first_day(symbol):
        raw = collector.fetch_klines(symbol, "1d", start_ms=0, limit=1)
        if not raw:
            return symbol, None
        return symbol, datetime.fromtimestamp(raw[0][0] / 1000, timezone.utc).strftime("%Y-%m-%d")

    # Several requests at once makes the first run much faster.
    with ThreadPoolExecutor(max_workers=8) as pool:
        for i, (symbol, day) in enumerate(pool.map(first_day, missing), start=1):
            if day:
                cache[symbol] = day
            if progress:
                progress(i / len(missing), f"Looking up listing dates: {i}/{len(missing)}")

    if missing:
        collector.DATA_DIR.mkdir(exist_ok=True)
        LISTING_CACHE.write_text(json.dumps(cache, indent=0, sort_keys=True))
    return {s: cache[s] for s in symbols if s in cache}


def recent_candles(symbol: str, days: int = 365) -> pd.DataFrame:
    """Up to a year of daily candles, kept in memory (not saved to data/)."""
    start = datetime.now(timezone.utc).timestamp() - days * 86400
    raw = collector.fetch_klines(symbol, "1d", start_ms=int(start * 1000), limit=days)
    return collector.to_dataframe(raw)


# ----------------------------------------------------------------- the analysis

def coin_stats(df: pd.DataFrame) -> dict:
    """A few numbers that sum up a coin's recent behaviour."""
    close = df["close"]
    returns = close.pct_change()
    return {
        "volatility_%": returns.tail(30).std() * np.sqrt(365) * 100,
        "change_30d_%": (close.iloc[-1] / close.iloc[-min(31, len(close))] - 1) * 100,
        "from_peak_%": (close.iloc[-1] / close.max() - 1) * 100,
        "biggest_day_%": returns.abs().max() * 100,
    }


def risk_flags(row) -> list[str]:
    """Plain-English warnings. Each one is a reason to be careful, not a verdict."""
    flags = []
    if row["age_days"] < NEW_DAYS:
        flags.append("Very new: under 3 months of history, so indicators have little to go on")
    if row["volume_24h_usd"] < THIN_VOLUME:
        flags.append("Thin trading: under $1M a day, so one big order can move the price")
    if row["trades_24h"] < FEW_TRADES:
        flags.append("Few traders: a small group can push the price around")
    if row.get("volatility_%", 0) > WILD_VOLATILITY:
        flags.append(f"Extreme swings: volatility above {WILD_VOLATILITY}% a year")
    if row.get("change_30d_%", 0) > PUMP_30D:
        flags.append("Pumped: more than doubled in 30 days, a common pump-and-dump shape")
    if row.get("from_peak_%", 0) < FAR_FROM_PEAK:
        flags.append("Crashed: over 70% below its highest price")
    return flags


def screen(mode: str = "new", top: int = 25, min_volume: float = 50_000, progress=None) -> pd.DataFrame:
    """
    Build the screener table.

    mode="new"   -> most recently listed coins first
    mode="quiet" -> least-traded coins first (by 24h dollar volume)

    min_volume skips pairs that barely trade at all (their numbers are mostly noise).
    """
    pairs = usdt_pairs()
    table = tickers_24h()
    table = table[table["symbol"].isin(pairs) & (table["volume_24h_usd"] >= min_volume)]

    # The listing-date lookup is needed for both modes (for the age column).
    dates = listing_dates(table["symbol"].tolist(), progress)
    table = table.assign(listed=table["symbol"].map(dates)).dropna(subset=["listed"])
    today = pd.Timestamp.now(tz="UTC").normalize()
    table["age_days"] = (today - pd.to_datetime(table["listed"], utc=True)).dt.days

    if mode == "new":
        table = table.sort_values("age_days")
    else:
        table = table.sort_values("volume_24h_usd")
    table = table.head(top).copy()

    # Only now fetch price history, for the short list.
    stats = {}
    for i, symbol in enumerate(table["symbol"], start=1):
        if progress:
            progress(i / len(table), f"Analysing {symbol} ({i}/{len(table)})")
        candles = recent_candles(symbol)
        if len(candles) >= 2:
            stats[symbol] = coin_stats(candles)
    table = table.join(pd.DataFrame.from_dict(stats, orient="index"), on="symbol")

    table["flags"] = table.apply(risk_flags, axis=1)
    table["risk_count"] = table["flags"].str.len()
    return table.reset_index(drop=True)


def main():
    parser = argparse.ArgumentParser(description="Find newer or less-traded coins on Binance.")
    parser.add_argument("--mode", choices=["new", "quiet"], default="new")
    parser.add_argument("--top", type=int, default=20)
    args = parser.parse_args()

    df = screen(args.mode, args.top, progress=lambda f, msg: print(f"\r{msg}", end="", flush=True))
    print()
    for _, row in df.iterrows():
        print(f"\n{row['symbol']:<14} listed {row['listed']} ({row['age_days']} days)  "
              f"24h volume ${row['volume_24h_usd']:,.0f}  trades {row['trades_24h']:,.0f}")
        for flag in row["flags"]:
            print(f"    ! {flag}")


if __name__ == "__main__":
    main()
