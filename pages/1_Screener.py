"""
Screener page: newer and less-followed coins.

Streamlit turns every file in the pages/ folder into an extra page in the
sidebar menu. The heavy lifting is in screener.py; this file only draws it.
"""

import plotly.graph_objects as go
import streamlit as st

import collector
import screener

st.set_page_config(page_title="Screener", layout="wide")
st.title("Newer and less-followed coins")
st.warning(
    "Small and new coins are where most crypto losses happen: prices are easy to "
    "push around, and many projects fade or turn out to be scams. Use this page "
    "to study how they behave, not to pick bets. Not financial advice."
)



@st.cache_data(ttl=600)  # remember downloads for 10 minutes so the page stays fast
def candles_for(symbol):
    return screener.recent_candles(symbol)


# ---------------------------------------------------------------- options
mode_label = st.sidebar.radio("Show", ["Newest listings", "Least traded"])
mode = "new" if mode_label == "Newest listings" else "quiet"
top = st.sidebar.slider("How many coins", 5, 50, 20)
min_volume = st.sidebar.number_input(
    "Skip coins trading less than ($ per day)", value=50_000, step=10_000,
    help="Pairs that barely trade give meaningless numbers.",
)

if st.sidebar.button("Run screener", type="primary"):
    bar = st.progress(0.0, text="Starting...")
    try:
        st.session_state["screen"] = screener.screen(mode, top, min_volume, progress=bar.progress)
        st.session_state["screen_mode"] = mode_label
    except RuntimeError as error:
        st.error(str(error))
    bar.empty()

if "screen" not in st.session_state:
    st.info(
        "Pick options in the sidebar and click **Run screener**. The first run looks "
        "up when every coin was listed, which takes about a minute; after that it's quick."
    )
    st.stop()

df = st.session_state["screen"]
st.subheader(st.session_state["screen_mode"])

# ---------------------------------------------------------------- the table
show = df[["symbol", "listed", "age_days", "price", "volume_24h_usd", "trades_24h",
           "change_30d_%", "volatility_%", "from_peak_%", "risk_count"]]
st.dataframe(
    show,
    hide_index=True,
    width="stretch",
    column_config={
        "symbol": "Pair",
        "listed": "Listed on",
        "age_days": st.column_config.NumberColumn("Age (days)"),
        "price": st.column_config.NumberColumn("Price", format="%.6g"),
        "volume_24h_usd": st.column_config.NumberColumn("24h volume ($)", format="localized"),
        "trades_24h": st.column_config.NumberColumn("24h trades", format="localized"),
        "change_30d_%": st.column_config.NumberColumn("30d change %", format="%+.1f"),
        "volatility_%": st.column_config.NumberColumn("Volatility %", format="%.0f"),
        "from_peak_%": st.column_config.NumberColumn("From peak %", format="%.0f"),
        "risk_count": st.column_config.ProgressColumn("Risk flags", min_value=0, max_value=6, format="%d"),
    },
)

# ---------------------------------------------------------------- one coin
st.subheader("Look closer")
symbol = st.selectbox("Coin", df["symbol"])
row = df[df["symbol"] == symbol].iloc[0]

left, right = st.columns([2, 1])
with left:
    candles = candles_for(symbol)
    fig = go.Figure(go.Candlestick(x=candles["time"], open=candles["open"], high=candles["high"],
                                   low=candles["low"], close=candles["close"], name=symbol))
    fig.update_layout(height=400, xaxis_rangeslider_visible=False, margin={"t": 10})
    st.plotly_chart(fig, width="stretch")
with right:
    if row["flags"]:
        st.markdown("**Risk flags**")
        for flag in row["flags"]:
            st.markdown(f"- {flag}")
    else:
        st.markdown("No risk flags triggered. Remember the thresholds are rough rules of thumb.")
    if st.button(f"Save {symbol} for the main dashboard"):
        collector.collect(symbol, "1d")
        st.success(f"Saved. Open the main dashboard page and pick {symbol} (1d) to add indicators.")

with st.expander("How to read this page"):
    st.markdown(f"""
- **Age** is days since the coin started trading on Binance. Under {screener.NEW_DAYS} days means
  indicators like a 50-day average barely have data.
- **24h volume** is dollars traded in the last day. Big coins like BTC trade billions; under
  ${screener.THIN_VOLUME:,} is thin, so selling can be hard and one large order moves the price.
- **24h trades** counts individual trades, a rough clue to how many people are active.
- **Volatility** is how much the price has swung over the last 30 days, scaled to a year.
- **From peak** is how far today's price is below the highest close of the past year.
  New coins often start high and drift down as early holders sell.
- Thresholds live at the top of `screener.py`. Try changing them.
""")
