"""Markdown feedback report."""
from __future__ import annotations


def _money(v) -> str:
    return "not available" if v is None else f"${v:,.0f}"


def _fmt(v, spec) -> str:
    return "not available" if v is None else spec.format(v)


def dex_lines(data: dict) -> list[str]:
    dex = data.get("dex")
    if not dex:
        why = data.get("errors", {}).get("geckoterminal") or data.get("dex_note") or "not collected"
        return [f"Not available: {why}."]
    top, sample = dex["largest_pool_by_traders"], dex["sample"]
    out = [f"- Largest pool by traders, {top['name']} ({top['dex']}), last 24h: "
           f"{_fmt(top['unique_traders_24h'], '{:,}')} unique traders, {_fmt(top['buyers_24h'], '{:,}')} buyers, "
           f"{_fmt(top['sellers_24h'], '{:,}')} sellers. A lower bound for the token; a wallet can be both.",
           f"- Swaps in {dex['pools_listed']} listed pools, 24h: {dex['buys_24h']:,} buys, "
           f"{dex['sells_24h']:,} sells; pool volume {_money(dex['volume_24h_usd'])}."]
    if sample:
        out += [f"- De-duplicated over {len(sample['pools'])} busiest pools, last {sample['window_hours']:.1f}h "
                f"(since {sample['window_start']}): **{sample['unique_wallets']:,} unique wallets** "
                f"({sample['unique_buyers']:,} bought, {sample['unique_sellers']:,} sold, "
                f"{sample['wallets_on_both_sides']:,} did both).",
                f"- DEX taker flow in that window: buys {_money(sample['buy_usd'])}, "
                f"sells {_money(sample['sell_usd'])} (the pool is the maker side)."]
    out += ["", "| Pool | DEX | Unique traders 24h | Buyers | Sellers | Volume 24h |", "|---|---|---|---|---|---|"]
    out += [f"| {p['name']} | {p['dex']} | {_fmt(p['unique_traders_24h'], '{:,}')} | "
            f"{_fmt(p['buyers_24h'], '{:,}')} | {_fmt(p['sellers_24h'], '{:,}')} | {_money(p['volume_24h_usd'])} |"
            for p in dex["pools"]]
    return out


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

    out += ["", "## Taker / maker flow (MEXC, most recent public trades)", "",
            "Every trade has one taker and one maker, so a taker buy is a maker sell.", ""]
    flow = data.get("flow")
    if flow:
        out.append(f"{flow['trades']} trades over {flow['window_seconds']:,.0f} seconds: taker buys "
                   f"{_money(flow['taker_buy_usdt'])}, taker sells {_money(flow['taker_sell_usdt'])} "
                   f"(buy share {_fmt(flow['taker_buy_share'], '{:.0%}')}). Too short a window to infer a trend.")
    else:
        out.append("not available")

    out += ["", "## Unique active traders and DEX flow (GeckoTerminal)", ""]
    out += dex_lines(data)

    out += ["", "## On-chain history (Dune)", ""]
    onchain = data.get("onchain")
    if onchain:
        for name, rows in onchain.items():
            shown = [r for r in rows if r.get("day_n") in (1, 7, 30)]
            out += [f"### {name.replace('_', ' ')}", ""] + [f"- {r}" for r in shown] + [""]
    else:
        out.append(f"Not available: {data.get('onchain_note', 'not requested')}. "
                   "Daily D1-D30 on-chain history needs Dune.")

    out += ["", "## Tokenomics", "",
            f"- Price: {_fmt(market.get('price_usd'), '${:,.6g}')}",
            f"- Market cap: {_money(market.get('market_cap_usd'))}; FDV: {_money(market.get('fdv_usd'))}; "
            f"FDV/MC: {_fmt(tok['fdv_to_mcap'], '{:.2f}x')}",
            f"- 30d average daily volume (all venues): {_money(market.get('avg_daily_volume_30d_usd'))}",
            f"- Insider allocation: {_fmt(tok['insider_pct'], '{:.1f}%')}"]
    emissions = tok.get("emissions")
    if emissions:
        out.append(f"- Emissions: {emissions['current_annual_rate_pct']:.2f}% a year now ({emissions['note']})")
    else:
        out.append("- Emissions: no schedule supplied")
    out.append("")
    if tok["unlocks"]:
        scenario = bool(emissions) and emissions["kind"] == "cap_scenario"
        out += ["### Projected new supply and sell pressure", "",
                "Modelled from the token YAML (not observed on-chain; unlocked or emitted does not mean sold).", "",
                "| Horizon | Unlocks | of which insiders | Emissions | Total new | % of circulating | "
                "Projected circulating | Value today | Days of volume |",
                "|---|---|---|---|---|---|---|---|---|"]
        out += [f"| {h} | {u['unlock_tokens']:,.0f} | {u['insider_tokens']:,.0f} | {u['emission_tokens']:,.0f} | "
                f"{u['total_tokens']:,.0f} | {_fmt(u['pct_of_circulating'], '{:.1f}%')} | "
                f"{_fmt(u['projected_circulating'], '{:,.0f}')} | {_money(u['value_usd'])} | "
                f"{_fmt(u['days_of_volume'], '{:.1f}')} |" for h, u in tok["unlocks"].items()]
        if scenario:
            out += ["", "Cap scenario, **not actual issuance** and not included above: if the maximum were "
                    "minted, extra tokens would be " + ", ".join(
                        f"{u['scenario_emission_tokens']:,.0f} ({h})" for h, u in tok["unlocks"].items()) + "."]
    else:
        out.append("No unlock schedule supplied.")
    if data.get("sources"):
        out += ["", "## Schedule sources", ""] + [f"- {s}" for s in data["sources"]]

    if data["errors"]:
        out += ["", "## Collection errors", ""] + [f"- {k}: {v}" for k, v in data["errors"].items()]
    out += ["", "## Metric sources", "",
            "| Metric | Source |", "|---|---|",
            "| D1/D7/D30 volume retention | MEXC `/api/v3/klines` (60m) and `/exchangeInfo` |",
            "| Depth, spread | MEXC `/api/v3/depth` |",
            "| Taker buy/sell flow (CEX) | MEXC `/api/v3/trades` (`isBuyerMaker`) |",
            "| Price, market cap, FDV, circulating supply, 30d volume | CoinGecko |",
            "| Allocations, unlocks, emissions, insider share | token YAML file |",
            "| Unique traders and DEX buy/sell (recent) | GeckoTerminal pools and trades |",
            "| On-chain volume, unique traders, on-chain flow | Dune `dex.trades` via `sql/` |",
            "", "_Screening aid, not investment advice._", ""]
    if data["data_status"] == "illustrative":
        start = out.index("## Metric sources")
        out[start:] = ["## Metric sources", "", "All figures come from the synthetic YAML file.", ""]
    return "\n".join(out)
