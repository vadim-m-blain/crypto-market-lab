"""
Checks for the screener. These never touch the internet: we swap Binance
for a fake that returns made-up answers (this trick is called "mocking").
"""

import pandas as pd

import collector
import screener

DAY = 86_400_000
NOW = int(pd.Timestamp.now(tz="UTC").normalize().timestamp() * 1000)


def candle(t, price):
    return [t, str(price), str(price), str(price), str(price), "100", 0]


FAKE_LISTED = {"OLDUSDT": NOW - 900 * DAY, "NEWUSDT": NOW - 20 * DAY, "MIDUSDT": NOW - 200 * DAY}


def fake_api(endpoint, params=None):
    if endpoint == "/api/v3/exchangeInfo":
        return {"symbols": [
            {"symbol": s, "baseAsset": s[:-4], "quoteAsset": "USDT", "status": "TRADING"}
            for s in [*FAKE_LISTED, "USDCUSDT", "BTCUPUSDT"]
        ]}
    if endpoint == "/api/v3/ticker/24hr":
        return [
            {"symbol": "OLDUSDT", "lastPrice": "10", "priceChangePercent": "1", "quoteVolume": "90000000", "count": "500000"},
            {"symbol": "NEWUSDT", "lastPrice": "3", "priceChangePercent": "20", "quoteVolume": "400000", "count": "2000"},
            {"symbol": "MIDUSDT", "lastPrice": "1", "priceChangePercent": "-3", "quoteVolume": "5000000", "count": "40000"},
            {"symbol": "USDCUSDT", "lastPrice": "1", "priceChangePercent": "0", "quoteVolume": "1e9", "count": "1"},
        ]
    if endpoint == "/api/v3/klines":
        symbol, first = params["symbol"], FAKE_LISTED[params["symbol"]]
        start = max(params["startTime"], first)
        n = min(params["limit"], (NOW - start) // DAY + 1)
        if symbol == "NEWUSDT":  # tripled since listing: should look "pumped"
            return [candle(start + i * DAY, 1 + 2 * i / max(n - 1, 1)) for i in range(n)]
        return [candle(start + i * DAY, 10) for i in range(n)]
    raise AssertionError(endpoint)


def setup(monkeypatch, tmp_path):
    monkeypatch.setattr(collector, "api_get", fake_api)
    monkeypatch.setattr(screener, "LISTING_CACHE", tmp_path / "listing_dates.json")
    monkeypatch.setattr(collector, "DATA_DIR", tmp_path)


def test_stablecoins_and_leveraged_tokens_are_skipped(monkeypatch, tmp_path):
    setup(monkeypatch, tmp_path)
    assert sorted(screener.usdt_pairs()) == ["MIDUSDT", "NEWUSDT", "OLDUSDT"]


def test_new_mode_puts_newest_first_and_flags_it(monkeypatch, tmp_path):
    setup(monkeypatch, tmp_path)
    df = screener.screen("new", top=10, min_volume=0)
    assert list(df["symbol"]) == ["NEWUSDT", "MIDUSDT", "OLDUSDT"]
    flags = " ".join(df.iloc[0]["flags"])
    for word in ["Very new", "Thin trading", "Few traders", "Pumped"]:
        assert word in flags
    assert df.iloc[2]["flags"] == []  # the old, busy, flat coin is calm


def test_quiet_mode_sorts_by_volume(monkeypatch, tmp_path):
    setup(monkeypatch, tmp_path)
    df = screener.screen("quiet", top=2, min_volume=0)
    assert list(df["symbol"]) == ["NEWUSDT", "MIDUSDT"]


def test_listing_dates_are_cached(monkeypatch, tmp_path):
    setup(monkeypatch, tmp_path)
    screener.listing_dates(["OLDUSDT"])
    monkeypatch.setattr(collector, "api_get", lambda *a, **k: 1 / 0)  # any call would crash
    assert "OLDUSDT" in screener.listing_dates(["OLDUSDT"])
