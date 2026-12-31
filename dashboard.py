"""One-screen dashboard over the JSON written by the CLI: ``streamlit run dashboard.py``."""
import json
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).parent
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
NA = "n/a"


def layout(fig, title, height=230, legend=False):
    fig.update_layout(title=dict(text=title, font=dict(size=13)), height=height, showlegend=legend,
                      margin=dict(l=10, r=10, t=36, b=10), bargap=0.4,
                      legend=dict(orientation="h", y=-0.2))
    return fig


def bars(x, series, title, colours=(BLUE, ORANGE)):
    fig = go.Figure([go.Bar(name=n, x=x, y=y, marker_color=c) for (n, y), c in zip(series.items(), colours)])
    return layout(fig, title, legend=len(series) > 1)


def show(column, figure, caption):
    column.plotly_chart(figure, config={"displayModeBar": False})
    column.caption(caption)


def empty(column, title, why):
    with column.container(border=True, height=270):
        st.markdown(f"**{title}**")
        st.info(f"No data: {why}")


def money(v):
    if v is None:
        return NA
    for size, unit in ((1e9, "B"), (1e6, "M"), (1e3, "k")):
        if abs(v) >= size:
            return f"${v / size:.1f}{unit}"
    return f"${v:,.0f}"


st.set_page_config(page_title="Tokenomics & Post-Launch Listing Performance Tracker", layout="wide")
st.markdown("<style>.block-container{padding-top:2.2rem;padding-bottom:1rem}"
            "[data-testid='stMetricValue']{font-size:1.35rem}</style>", unsafe_allow_html=True)

reports = sorted(ROOT.glob("data/*/report.json")) + sorted(ROOT.glob("examples/*/report.json"))
if not reports:
    st.info("No reports yet. Run: python -m listing_tracker report tokens/arbitrum.yaml")
    st.stop()
choice = st.sidebar.selectbox("Report", reports, format_func=lambda p: str(p.parent.relative_to(ROOT)))
data = json.loads(choice.read_text())
tok, market = data["tokenomics"], data["market"]
ret, depth, flow, dex = (data.get(k) for k in ("retention", "depth", "flow", "dex"))
sample = (dex or {}).get("sample")

st.markdown(f"### {data['name']}: post-launch performance and tokenomics")
st.caption(f"Generated {data['generated_at']}. Schedule input: {data['data_status']}. "
           f"Risk profile: **{data['profile']}**.")
if data["data_status"] == "illustrative":
    st.error("SYNTHETIC / ILLUSTRATIVE DATA - not a real token.")

ratios = (ret or {}).get("retention_vs_d1", {})
band = ((depth or {}).get("bands") or {}).get("2.0%")
pct = lambda v: NA if v is None else f"{v:.0%}"
tiles = [
    ("D7 / D30 retention", f"{pct(ratios.get('D7'))} / {pct(ratios.get('D30'))}"),
    ("Depth ±2% (bid+ask)", money(band["bid_usdt"] + band["ask_usdt"]) if band else NA),
    ("Spread", f"{depth['spread_bps']:.1f} bps" if depth else NA),
    (f"Unique wallets, {sample['window_hours']:.1f}h" if sample else "Unique wallets",
     f"{sample['unique_wallets']:,}" if sample else NA),
    ("CEX taker buy share", pct((flow or {}).get("taker_buy_share"))),
    ("FDV / market cap", NA if tok["fdv_to_mcap"] is None else f"{tok['fdv_to_mcap']:.2f}x"),
    ("Insider allocation", NA if tok["insider_pct"] is None else f"{tok['insider_pct']:.1f}%"),
]
for column, (label, value) in zip(st.columns(len(tiles)), tiles):
    column.metric(label, value)

c1, c2, c3, c4 = st.columns(4)
if ret:
    days = list(ret["volume_usdt"])
    show(c1, bars(days, {"Volume (USDT)": [ret["volume_usdt"][k] for k in days]}, "D1 / D7 / D30 volume"),
         "MEXC klines, 24h windows from listing.")
else:
    empty(c1, "D1 / D7 / D30 volume", "no listing data")
if depth:
    names = list(depth["bands"])
    show(c2, bars([f"±{k}" for k in names], {"Bids": [depth["bands"][k]["bid_usdt"] for k in names],
                                             "Asks": [depth["bands"][k]["ask_usdt"] for k in names]},
                  "Order-book depth (USDT)"), "MEXC depth, one snapshot.")
else:
    empty(c2, "Order-book depth", "no order book")
if flow:
    show(c3, bars(["Taker buy /<br>maker sell", "Taker sell /<br>maker buy"],
                  {"USDT": [flow["taker_buy_usdt"], flow["taker_sell_usdt"]]}, "CEX taker / maker flow"),
         f"MEXC, {flow['trades']} trades over {flow['window_seconds'] / 60:,.0f} min.")
else:
    empty(c3, "CEX taker / maker flow", "no trades")
if sample:
    show(c4, bars(["Buy", "Sell"], {"USD": [sample["buy_usd"], sample["sell_usd"]]}, "DEX taker flow (USD)"),
         f"GeckoTerminal, {sample['window_hours']:.1f}h: {sample['unique_buyers']:,} buyers, "
         f"{sample['unique_sellers']:,} sellers ({sample['wallets_on_both_sides']:,} both).")
else:
    empty(c4, "DEX taker flow", data.get("dex_note") or "GeckoTerminal data unavailable")

left, middle, right, side = st.columns([2.2, 1, 1, 1.4])
if tok["unlock_series"]:
    series = pd.DataFrame(tok["unlock_series"])
    emissions = tok.get("emissions")
    label = "Emissions (cap scenario)" if emissions and emissions["kind"] == "cap_scenario" else "Emissions"
    lines = [("insiders", "Insider unlocks", BLUE, "solid"), ("others", "Other unlocks", ORANGE, "solid")]
    if emissions:
        lines.append(("emissions", f"{label}, from today", AQUA, "dash"))
    fig = go.Figure([go.Scatter(name=n, x=series["date"], y=series[k], mode="lines",
                                line=dict(color=c, width=2, dash=d, shape="hv")) for k, n, c, d in lines])
    fig.update_layout(hovermode="x unified")
    show(left, layout(fig, "Unlocks and emissions (cumulative tokens)", 300, legend=True),
         "Modelled from the token YAML; discretionary allocations excluded.")
else:
    empty(left, "Unlocks and emissions", "no schedule")
if market.get("fdv_usd") and market.get("market_cap_usd"):
    show(middle, layout(go.Figure(go.Bar(x=["Market cap", "FDV"], y=[market["market_cap_usd"], market["fdv_usd"]],
                                         marker_color=BLUE)), "FDV vs market cap (USD)", 300), "CoinGecko.")
else:
    empty(middle, "FDV vs market cap", "not reported")
if tok["insider_pct"] is not None:
    show(right, layout(go.Figure(go.Bar(x=["Insiders", "Others"], y=[tok["insider_pct"], 100 - tok["insider_pct"]],
                                        marker_color=BLUE)), "Allocation (%)", 300), "Token YAML.")
else:
    empty(right, "Insider allocation", "no schedule")
with side.container(height=350, border=True):
    st.markdown("**Risk flags**")
    for flag in data["flags"]:
        icon = "🔴" if flag["severity"] == "high" else "🟠"
        st.markdown(f"{icon} **{flag['severity']}**: {flag['text']}")
    if not data["flags"]:
        st.write("None raised.")

dune_column, pool_column = st.columns(2)
with dune_column.container(border=True):
    st.markdown("**Dune: daily on-chain history**")
    if data.get("onchain"):
        for name, rows in data["onchain"].items():
            st.write(name.replace("_", " "))
            st.dataframe(pd.DataFrame(rows), hide_index=True)
    else:
        st.info(f"Empty: {data.get('onchain_note', 'not requested')}. Set a Dune API key to fill this panel.")
with pool_column.expander("Tables: pools, projected supply, snapshot history"):
    if dex:
        st.dataframe(pd.DataFrame(dex["pools"]).drop(columns="address"), hide_index=True)
    if tok["unlocks"]:
        st.dataframe(pd.DataFrame(tok["unlocks"]).T)
    history = choice.parent / "snapshots.csv"
    if history.exists():
        st.dataframe(pd.read_csv(history), hide_index=True)
