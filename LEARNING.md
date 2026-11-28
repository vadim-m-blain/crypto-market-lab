# Learning notes

My running notes for learning trading concepts alongside this project.

## Focus: crypto first

**I'm focusing my trading learning on crypto first.** Reasons:

- The data is free and easy to get (Binance public API, no account needed).
- Crypto markets trade 24/7, so there's always fresh data to look at.
- It's volatile, which makes indicators and patterns easy to see on a chart
  (and is also a reminder of how risky it is).

Stocks, forex or other markets can come later, once the basics feel solid.

My goal is to *understand* markets, not to make money fast.

## Learning path

Tick these off as I go. Each one should end with something added to the
project (an indicator, a dashboard view, a note here).

- [ ] Candles: open, high, low, close, volume. What a candlestick shows.
- [ ] Trends and moving averages (SMA vs EMA, the 50/200-day lines)
- [ ] Momentum: RSI, what "overbought" and "oversold" really mean
- [ ] Volatility: why crypto swings so much, Bollinger Bands
- [ ] Volume: does volume confirm a price move?
- [ ] Support and resistance
- [ ] MACD (good first indicator to add myself, use `indicators/_template.py`)
- [ ] Risk management: position size, stop losses, never risk more than I can lose
- [ ] Backtesting basics (stage 3): testing a rule on past data, and why
      past results don't guarantee future ones (overfitting)
- [ ] Fees and slippage: why a strategy that looks good on paper can lose money

## Small and new coins: what to watch for

The screener page shows newer and less-traded coins. They're interesting to
study because they move a lot, but that's exactly why they're dangerous:

- **Liquidity**: with little volume, there may be nobody to sell to at a fair
  price. The price on screen isn't always a price you can actually get.
- **Pump and dump**: a group buys a small coin, hypes it, then sells to the
  people who arrive late. Signs: a huge jump in days, volume spiking then fading.
- **New listing drift**: many coins start high on listing day and slide for
  months as early investors and team members unlock and sell their tokens.
- **Thin history**: a coin listed 40 days ago can't have a meaningful 50-day
  moving average. Indicators need data.
- **Survivorship**: the coins that disappeared aren't in any list, so the ones
  that remain look better than the category really was.

Questions to explore with the screener:
- [ ] Do newly listed coins on average go up or down in their first 90 days?
- [ ] Is a big 24h move on a low-volume coin more or less likely to reverse?
- [ ] How does a small coin's volatility compare to BTC's?

## Notes

_Write what I learn here, with the date. Example:_

### 2026-11-28
- Started the project. Collector and dashboard working with BTC, ETH, SOL.
