"""Streamlit dashboard over the JSON written by the CLI: ``streamlit run dashboard.py``."""
import json
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).parent
BLUE, ORANGE = "#257de0", "#f47230"


def bars(x, series, title, unit="USDT"):
    fig = go.Figure([go.Bar(name=name, x=x, y=y, marker_color=colour)
                     for (name, y), colour in zip(series.items(), (BLUE, ORANGE))])
    fig.update_layout(title=title, yaxis_title=unit, barmode="group", bargap=0.45,
                      showlegend=len(series) > 1, height=340, margin=dict(t=50, b=10))
    return fig


st.set_page_config(page_title="Listing performance tracker", layout="wide")
st.title("Post-launch listing performance and tokenomics")

reports = sorted(ROOT.glob("data/*/report.json")) + sorted(ROOT.glob("examples/*/report.json"))
if not reports:
    st.info("No reports yet. Run: python -m listing_tracker report tokens/arbitrum.yaml")
    st.stop()
choice = st.sidebar.selectbox("Report", reports, format_func=lambda p: str(p.parent.relative_to(ROOT)))
data = json.loads(choice.read_text())
tok, market = data["tokenomics"], data["market"]

st.subheader(data["name"])
st.caption(f"Generated {data['generated_at']}. Token schedule input: {data['data_status']}.")
if data["data_status"] == "illustrative":
    st.error("SYNTHETIC / ILLUSTRATIVE DATA - not a real token.")

na = "not available"
a, b, c, d = st.columns(4)
a.metric("Risk profile", data["profile"])
b.metric("FDV / market cap", na if tok["fdv_to_mcap"] is None else f"{tok['fdv_to_mcap']:.2f}x")
c.metric("Insider allocation", na if tok["insider_pct"] is None else f"{tok['insider_pct']:.1f}%")
share = tok["unlocks"].get("90d", {}).get("pct_of_circulating")
d.metric("90d unlocks / circulating", na if share is None else f"{share:.1f}%")
for flag in data["flags"]:
    (st.error if flag["severity"] == "high" else st.warning)(f"{flag['severity'].upper()}: {flag['text']}")

left, right = st.columns(2)
ret = data.get("retention")
if ret:
    days = list(ret["volume_usdt"])
    left.plotly_chart(bars(days, {"Volume": [ret["volume_usdt"][k] for k in days]},
                           "24h volume by day since MEXC listing"))
    left.caption("vs D1: " + ", ".join(
        f"{k} {v:.0%}" for k, v in ret["retention_vs_d1"].items() if v is not None) + ". Source: MEXC klines.")
else:
    left.info("Volume retention: not available")
depth = data.get("depth")
if depth:
    bands = list(depth["bands"])
    right.plotly_chart(bars([f"within {k}" for k in bands],
                            {"Bids": [depth["bands"][k]["bid_usdt"] for k in bands],
                             "Asks": [depth["bands"][k]["ask_usdt"] for k in bands]},
                            "Order-book depth around mid (snapshot)"))
    right.caption(f"Spread {depth['spread_bps']:.1f} bps. Source: MEXC depth.")
else:
    right.info("Order-book depth: not available")

flow = data.get("flow")
if flow:
    st.plotly_chart(bars(["Recent trades"], {"Taker buy": [flow["taker_buy_usdt"]],
                                              "Taker sell": [flow["taker_sell_usdt"]]},
                         f"Taker flow over {flow['window_seconds']:,.0f}s ({flow['trades']} trades)"))

if tok["unlock_series"]:
    series = pd.DataFrame(tok["unlock_series"])
    fig = go.Figure([go.Scatter(name=label, x=series["date"], y=series[key], mode="lines",
                                line=dict(color=colour, width=2, shape="hv"))
                     for key, label, colour in (("insiders", "Insiders", BLUE), ("others", "Others", ORANGE))])
    fig.update_layout(title="Modelled scheduled unlocks (cumulative tokens)", hovermode="x unified",
                      height=380, margin=dict(t=50, b=10))
    st.plotly_chart(fig)
    st.caption("From the token YAML; discretionary allocations are excluded.")

st.subheader("Unique active traders and on-chain flow")
if data.get("onchain"):
    for name, rows in data["onchain"].items():
        st.write(name.replace("_", " "))
        st.dataframe(pd.DataFrame(rows), hide_index=True)
else:
    st.info(f"Not available: {data.get('onchain_note', 'not requested')}. On-chain metrics need a Dune API key.")

history = choice.parent / "snapshots.csv"
if history.exists():
    st.subheader("Snapshot history")
    st.dataframe(pd.read_csv(history), hide_index=True)

with st.expander("Table view of the data"):
    st.json({"market": market, "retention": ret, "depth": depth, "flow": flow, "unlocks": tok["unlocks"]})
