"""
Stage 2: the dashboard.

Shows a candlestick chart for any pair you've collected, plus whichever
indicators you tick in the sidebar. Start it with:

    streamlit run dashboard.py

It opens in your web browser (usually at http://localhost:8501).

You don't need to edit this file to add an indicator: anything registered in
the indicators/ folder shows up in the sidebar automatically.
"""

import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

import collector
from indicators import REGISTRY

st.set_page_config(page_title="Crypto Market Lab", layout="wide")
st.title("Crypto Market Lab")
st.caption(
    "A learning tool for exploring market data. Indicators describe what price "
    "has done; they do not predict what it will do. Not financial advice."
)

# ---------------------------------------------------------------- sidebar: data
st.sidebar.header("Data")

files = sorted(collector.DATA_DIR.glob("*.csv"))
if not files:
    st.info("No data yet. Click the button below, or run `python collector.py` in the terminal.")

if st.sidebar.button("Download / update default coins"):
    with st.spinner("Downloading from Binance..."):
        for symbol in collector.DEFAULT_SYMBOLS:
            try:
                collector.collect(symbol, "1d")
            except RuntimeError as error:
                st.sidebar.error(str(error))
    st.rerun()

if not files:
    st.stop()

# Files are named like BTCUSDT_1d.csv -> show "BTCUSDT (1d)"
labels = {f"{p.stem.split('_')[0]} ({p.stem.split('_')[1]})": p for p in files}
choice = st.sidebar.selectbox("Pair", list(labels))
symbol, interval = labels[choice].stem.split("_")

df = collector.load_existing(symbol, interval)

# Let the user zoom to a recent slice of history.
max_candles = len(df)
show = st.sidebar.slider("Candles to show", min_value=min(30, max_candles),
                         max_value=max_candles, value=min(180, max_candles))

# ---------------------------------------------------------- sidebar: indicators
st.sidebar.header("Indicators")
chosen = {}  # name -> settings
for name, ind in REGISTRY.items():
    on = st.sidebar.checkbox(name, value=name in ("SMA", "RSI"), help=ind.description)
    if on:
        settings = {}
        for param, default in ind.params.items():
            settings[param] = st.sidebar.number_input(
                f"{name} {param}", value=default, key=f"{name}-{param}"
            )
        chosen[name] = settings

# Indicators are computed on the FULL history (so long windows have enough
# data to warm up) and only then trimmed to the visible slice.
results = {name: REGISTRY[name].compute(df, **settings) for name, settings in chosen.items()}
view = df.tail(show)

# ------------------------------------------------------------------ key numbers
last, first = view["close"].iloc[-1], view["close"].iloc[0]
cols = st.columns(4)
cols[0].metric(f"{symbol} last close", f"{last:,.2f}")
cols[1].metric(f"Change over {show} candles", f"{(last / first - 1) * 100:+.1f}%")
cols[2].metric("Highest close", f"{view['close'].max():,.2f}")
cols[3].metric("Lowest close", f"{view['close'].min():,.2f}")

# ----------------------------------------------------------------------- chart
panels = [n for n in chosen if not REGISTRY[n].overlay]
rows = 2 + len(panels)  # price + volume + one per panel indicator
heights = [0.5, 0.15] + [0.35 / max(len(panels), 1)] * len(panels)

fig = make_subplots(rows=rows, cols=1, shared_xaxes=True, vertical_spacing=0.03,
                    row_heights=heights,
                    subplot_titles=["Price", "Volume", *panels])

fig.add_trace(go.Candlestick(x=view["time"], open=view["open"], high=view["high"],
                             low=view["low"], close=view["close"], name="Price"),
              row=1, col=1)
fig.add_trace(go.Bar(x=view["time"], y=view["volume"], name="Volume",
                     marker_color="rgba(120,120,160,0.6)"), row=2, col=1)


def add_lines(result, row):
    """An indicator can return one line (Series) or several (DataFrame)."""
    frame = result.to_frame() if hasattr(result, "to_frame") else result
    frame = frame.loc[view.index]
    for column in frame.columns:
        fig.add_trace(go.Scatter(x=view["time"], y=frame[column], name=column,
                                 mode="lines", line={"width": 1.5}), row=row, col=1)


for name in chosen:
    ind = REGISTRY[name]
    if ind.overlay:
        add_lines(results[name], row=1)
    else:
        row = 3 + panels.index(name)
        add_lines(results[name], row=row)
        for level in ind.levels:
            fig.add_hline(y=level, line_dash="dot", line_color="gray", row=row, col=1)

fig.update_layout(height=350 + 220 * rows, xaxis_rangeslider_visible=False,
                  legend={"orientation": "h", "y": 1.02})
st.plotly_chart(fig, width="stretch")

# --------------------------------------------------------------- explanations
with st.expander("What do these indicators mean?"):
    for name, ind in REGISTRY.items():
        st.markdown(f"**{name}**: {ind.description}")
    st.markdown("Longer explanations are at the top of each file in the `indicators/` folder.")

with st.expander("Raw data"):
    st.dataframe(view.iloc[::-1], width="stretch")
