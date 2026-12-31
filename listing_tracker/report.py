"""Markdown feedback report."""
from __future__ import annotations


def _money(v) -> str:
    return "not available" if v is None else f"${v:,.0f}"


def _fmt(v, spec) -> str:
    return "not available" if v is None else spec.format(v)


def render(data: dict) -> str:
    market, tok = data["market"], data["tokenomics"]
    out = [f"# Listing feedback report: {data['name']}", "",
           f"- Generated: {data['generated_at']}",
           f"- Token schedule input: {data['data_status'].upper()}"]
    if data["data_status"] == "illustrative":
        out.append("- **SYNTHETIC / ILLUSTRATIVE DATA. Not a statement about any real token.**")
    out += [f"- Risk profile: **{data['profile']}**", "", "## Risk flags", ""]
    out += [f"- **{f['severity']}**: {f['text']}" for f in data["flags"]] or ["- none"]

    out += ["", "## Volume retention (MEXC spot, 24h windows from listing)", ""]
    ret = data.get("retention")
    if ret:
        out += [f"Listing time (MEXC `firstOpenTime`): {data['listing_time']}", "",
                "| Window | Volume (USDT) | vs D1 |", "|---|---|---|"]
        out += [f"| {d} | {_money(v)} | {_fmt(ret['retention_vs_d1'][d], '{:.0%}')} |"
                for d, v in ret["volume_usdt"].items()]
    else:
        out.append("not available")

    out += ["", "## Order-book depth (MEXC, single snapshot)", ""]
    depth = data.get("depth")
    if depth:
        out += [f"Spread: {depth['spread_bps']:.1f} bps", "",
                "| Band around mid | Bids (USDT) | Asks (USDT) | Full band returned |", "|---|---|---|---|"]
        out += [f"| {k} | {_money(v['bid_usdt'])} | {_money(v['ask_usdt'])} | {'yes' if v['complete'] else 'no (lower bound)'} |"
                for k, v in depth["bands"].items()]
    else:
        out.append("not available")

    out += ["", "## Taker flow (MEXC, most recent public trades)", ""]
    flow = data.get("flow")
    if flow:
        out.append(f"{flow['trades']} trades over {flow['window_seconds']:,.0f} seconds: taker buys "
                   f"{_money(flow['taker_buy_usdt'])}, taker sells {_money(flow['taker_sell_usdt'])} "
                   f"(buy share {_fmt(flow['taker_buy_share'], '{:.0%}')}). Too short a window to infer a trend.")
    else:
        out.append("not available")

    out += ["", "## On-chain activity (Dune, DEX only)", ""]
    onchain = data.get("onchain")
    if onchain:
        for name, rows in onchain.items():
            shown = [r for r in rows if r.get("day_n") in (1, 7, 30)]
            out += [f"### {name.replace('_', ' ')}", ""] + [f"- {r}" for r in shown] + [""]
    else:
        out.append(f"Not available: {data.get('onchain_note', 'not requested')}. "
                   "Unique active traders therefore has no value in this report.")

    out += ["", "## Tokenomics", "",
            f"- Price: {_fmt(market.get('price_usd'), '${:,.6g}')}",
            f"- Market cap: {_money(market.get('market_cap_usd'))}; FDV: {_money(market.get('fdv_usd'))}; "
            f"FDV/MC: {_fmt(tok['fdv_to_mcap'], '{:.2f}x')}",
            f"- 30d average daily volume (all venues): {_money(market.get('avg_daily_volume_30d_usd'))}",
            f"- Insider allocation: {_fmt(tok['insider_pct'], '{:.1f}%')}",
            f"- Maximum annual inflation: {_fmt(tok['annual_inflation_cap_pct'], '{}%')}", ""]
    if tok["unlocks"]:
        out += ["Modelled scheduled unlocks (an estimate from the YAML schedule, not on-chain "
                "observation; unlocked does not mean sold):", "",
                "| Horizon | Tokens | of which insiders | % of circulating | Value today | Days of volume |",
                "|---|---|---|---|---|---|"]
        out += [f"| {h} | {u['tokens']:,.0f} | {u['insider_tokens']:,.0f} | "
                f"{_fmt(u['pct_of_circulating'], '{:.1f}%')} | {_money(u['value_usd'])} | "
                f"{_fmt(u['days_of_volume'], '{:.1f}')} |" for h, u in tok["unlocks"].items()]
    else:
        out.append("No unlock schedule supplied.")

    if data["errors"]:
        out += ["", "## Collection errors", ""] + [f"- {k}: {v}" for k, v in data["errors"].items()]
    out += ["", "## Metric sources", "",
            "| Metric | Source |", "|---|---|",
            "| D1/D7/D30 volume retention | MEXC `/api/v3/klines` (60m) and `/exchangeInfo` |",
            "| Depth, spread | MEXC `/api/v3/depth` |",
            "| Taker buy/sell flow (CEX) | MEXC `/api/v3/trades` (`isBuyerMaker`) |",
            "| Price, market cap, FDV, circulating supply, 30d volume | CoinGecko |",
            "| Allocations, unlocks, inflation, insider share | token YAML file |",
            "| On-chain volume, unique traders, on-chain flow | Dune `dex.trades` via `sql/` |",
            "", "_Screening aid, not investment advice._", ""]
    if data["data_status"] == "illustrative":
        start = out.index("## Metric sources")
        out[start:] = ["## Metric sources", "", "All figures come from the synthetic YAML file.", ""]
    return "\n".join(out)
