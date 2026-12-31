"""Command line: ``python -m listing_tracker report tokens/arbitrum.yaml``."""
from __future__ import annotations

import argparse
import csv
import json
import time
from datetime import datetime, timezone
from pathlib import Path

from . import dune, geckoterminal, market, report, tokenomics
from .http import FetchError, HttpClient


def build(token: dict, http: HttpClient, use_dune: bool = True, offline: bool = False,
          now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    errors: dict[str, str] = {}

    def attempt(label, fn):
        try:
            return fn()
        except (FetchError, dune.DuneError, ValueError, KeyError) as exc:
            errors[label] = f"{type(exc).__name__}: {exc}"
            return None

    data = {"name": token["name"], "data_status": token["data_status"],
            "generated_at": now.strftime("%Y-%m-%d %H:%M UTC"), "market": {}, "retention": None,
            "depth": None, "flow": None, "listing_time": None, "onchain": None, "dex": None,
            "sources": token.get("sources") or []}
    listing_ms = None

    if offline:
        data["market"] = token.get("market") or {}
        data["onchain_note"] = "offline run"
    else:
        if token.get("coingecko_id"):
            data["market"] = attempt("coingecko", lambda: market.coingecko_snapshot(http, token["coingecko_id"])) or {}
        symbol = token.get("mexc_symbol")
        if symbol:
            listing_ms = attempt("mexc listing time", lambda: market.listing_time_ms(http, symbol))
            if listing_ms:
                data["listing_time"] = datetime.fromtimestamp(
                    listing_ms / 1000, tz=timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
                data["retention"] = attempt("mexc klines", lambda: market.retention(
                    http, symbol, listing_ms, int(now.timestamp() * 1000)))
            data["depth"] = attempt("mexc depth", lambda: market.order_book(http, symbol))
            data["flow"] = attempt("mexc trades", lambda: market.recent_flow(http, symbol))

        chain = token.get("onchain")
        if chain:
            data["dex"] = attempt("geckoterminal", lambda: geckoterminal.activity(
                http, chain["blockchain"], chain["address"]))
        else:
            data["dex_note"] = "no EVM DEX token configured"
        if not use_dune:
            data["onchain_note"] = "skipped (--no-dune)"
        elif not chain or not listing_ms:
            data["onchain_note"] = "no on-chain address or listing time"
        else:
            try:
                client = dune.DuneClient()
                data["onchain"] = {q: client.run_sql(dune.render_sql(
                    q, chain["blockchain"], chain["address"], listing_ms)) for q in dune.QUERIES}
            except (dune.DuneError, ValueError) as exc:
                data["onchain_note"] = str(exc)

    data["tokenomics"] = tokenomics.analyse(token, data["market"], now.date())
    data["flags"] = tokenomics.risk_flags(data["tokenomics"], data["retention"], data["depth"])
    data["profile"] = tokenomics.profile(data["flags"])
    data["errors"] = errors
    return data


def append_snapshot(data: dict, path: Path) -> None:
    """Keep a depth/flow history, since the exchange API only shows the present."""
    depth, flow = data.get("depth"), data.get("flow")
    if not depth or not flow:
        return
    band = depth["bands"]["2.0%"]
    sample = (data.get("dex") or {}).get("sample") or {}
    row = {"generated_at": data["generated_at"], "spread_bps": round(depth["spread_bps"], 2),
           "bid_2pct_usdt": round(band["bid_usdt"]), "ask_2pct_usdt": round(band["ask_usdt"]),
           "taker_buy_share": flow["taker_buy_share"],
           "dex_sampled_wallets": sample.get("unique_wallets"),
           "dex_sample_hours": round(sample["window_hours"], 2) if sample else None}
    new = not path.exists()
    with path.open("a", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(row))
        if new:
            writer.writeheader()
        writer.writerow(row)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="listing_tracker", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    rep = sub.add_parser("report", help="build a feedback report for one token")
    rep.add_argument("token_file", help="YAML file, see tokens/")
    rep.add_argument("--out", default="data", help="output directory (default: data)")
    rep.add_argument("--no-dune", action="store_true", help="skip on-chain queries")
    rep.add_argument("--offline", action="store_true", help="no network; use the YAML 'market' block")
    args = parser.parse_args(argv)

    start = time.monotonic()
    token = tokenomics.load_token(args.token_file)
    data = build(token, HttpClient(), use_dune=not args.no_dune, offline=args.offline)
    out_dir = Path(args.out) / Path(args.token_file).stem
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "report.json").write_text(json.dumps(data, indent=2))
    (out_dir / "report.md").write_text(report.render(data))
    append_snapshot(data, out_dir / "snapshots.csv")
    print(f"{data['name']}: {data['profile']} ({len(data['flags'])} flags)")
    print(f"Wrote {out_dir}/ in {time.monotonic() - start:.1f}s")
    return 0
