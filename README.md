# Crypto Market Lab

A personal learning project for exploring crypto market data with Python.
It downloads price and volume history, calculates common indicators, and
shows them on an interactive dashboard. It is meant to grow as I learn new
trading concepts.

> **Honest disclaimer:** this is a learning and analysis tool, not a
> prediction machine. Indicators like moving averages and RSI only describe
> what price has *already* done. Nothing here tells you what the market will
> do next, and nothing here is financial advice. Do not trade real money based
> on it.

## What it does today

| Stage | Status | What it is |
|-------|--------|-----------|
| 1. Data collector | done | `collector.py` downloads daily (or hourly, etc.) candles from Binance's free public API into `data/*.csv`. No account or API key needed. |
| 2. Dashboard | done | `dashboard.py` shows a candlestick chart with volume, SMA, EMA, RSI, volatility and Bollinger Bands. |
| 2b. Screener | done | A second dashboard page (and `screener.py`) that lists the newest or least-traded coins on Binance and flags typical small-coin risks. |
| 3. Backtester | later | Test my own rules ("buy when RSI < 30...") on past data. |
| 4. Experiments | later | Whatever I want to try next. |

## Setup on a MacBook (one time)

1. **Open Terminal** (press `Cmd + Space`, type "Terminal", press Enter).

2. **Check you have Python 3.10 or newer:**
   ```bash
   python3 --version
   ```
   If it says "command not found" or a version below 3.10, install Python from
   [python.org/downloads](https://www.python.org/downloads/) (download the
   macOS installer and double-click it), then close and reopen Terminal.
   If macOS asks to install "command line developer tools", click Install.

3. **Download this project** (pick a folder, here it's your home folder):
   ```bash
   cd ~
   git clone https://github.com/vadim-m-blain/crypto-market-lab.git
   cd crypto-market-lab
   ```

4. **Create a virtual environment** (a private box of Python packages just for
   this project, so it never interferes with anything else on your Mac):
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
   Your Terminal prompt now starts with `(.venv)`. That means it's active.

## Every time you use it

```bash
cd ~/crypto-market-lab
source .venv/bin/activate        # turn the virtual environment on

python collector.py              # download / update BTC, ETH and SOL daily data
streamlit run dashboard.py       # open the dashboard in your browser
```

Press `Ctrl + C` in Terminal to stop the dashboard.

### Screener: newer and less-followed coins

In the dashboard, click **Screener** in the left sidebar. Choose **Newest
listings** or **Least traded**, then click **Run screener**. The first run takes
about a minute because it looks up when every coin was listed (saved in
`data/listing_dates.json` so later runs are quick). Each coin gets plain-English
risk flags: very new, thin trading, few traders, extreme swings, pumped, crashed.
Click **Save ... for the main dashboard** to study a coin with all the indicators.

You can also run it in Terminal:
```bash
python screener.py               # newest listings
python screener.py --mode quiet  # least-traded coins
```

Note: Binance only lists coins that passed its review, so the tiniest and newest
tokens (on decentralised exchanges) won't appear. Those are even riskier.

More collector options:
```bash
python collector.py --symbols BTCUSDT ADAUSDT DOGEUSDT   # other coins
python collector.py --interval 4h --days 60              # 4-hour candles
python collector.py --days 1500                          # ~4 years of daily data
```
Symbol names are Binance pairs: the coin followed by `USDT` (a dollar stablecoin).

Run the tests (checks that the indicator maths is right):
```bash
pytest
```

## Project layout

```
crypto-market-lab/
├── collector.py          # stage 1: downloads candles to data/
├── dashboard.py          # stage 2: the Streamlit dashboard
├── screener.py           # finds newer / less-traded coins and flags risks
├── pages/1_Screener.py   # the screener page in the dashboard
├── indicators/           # one small file per indicator
│   ├── __init__.py       #   the registry that makes adding indicators easy
│   ├── moving_averages.py
│   ├── rsi.py
│   ├── volatility.py
│   └── _template.py      #   copy this to make a new indicator
├── tests/                # pytest checks for the maths
├── data/                 # downloaded CSVs (not committed to git)
├── LEARNING.md           # my learning notes and plan
└── requirements.txt
```

## Adding a new indicator

1. `cp indicators/_template.py indicators/macd.py`
2. Edit the new file: change the name and write the calculation. It receives a
   table with `time, open, high, low, close, volume` and returns a pandas Series
   (one line) or DataFrame (several lines).
3. Add `macd` to the import line at the bottom of `indicators/__init__.py`.
4. Restart the dashboard. The new indicator appears in the sidebar.

## Troubleshooting

- **`Could not download ... from Binance`**: check your internet connection.
  Binance blocks some countries; the collector already tries the
  `data-api.binance.vision` mirror first, which works in more places.
- **`streamlit: command not found`**: you forgot `source .venv/bin/activate`.
- **Dashboard says "No data yet"**: run `python collector.py` first, or click
  the download button in the sidebar.
