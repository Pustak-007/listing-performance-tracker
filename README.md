# Tokenomics & Post-Launch Listing Performance Tracker

Builds a listing feedback report for a token: D1/D7/D30 volume retention,
order-book depth, unique active traders, taker/maker flow, tokenomics (FDV vs
market cap, unlocks, emissions, insider allocation) and risk flags, with a
one-screen Streamlit dashboard. Recent on-chain activity comes from
GeckoTerminal; daily on-chain history comes from SQL on Dune.

## Features

- **Post-launch metrics:** D1/D7/D30 volume retention, order-book depth, unique
  active traders and taker/maker flow
- **Structured feedback reports** in Markdown and JSON, plus the dashboard
- **Tokenomics and sell-pressure risk:** FDV vs circulating market cap,
  cliff/linear unlock schedules, inflation emissions and insider allocation
- **Risk flags** for high-risk profiles during listing reviews

[What is and is not verified](#what-is-and-is-not-verified) states what has been
run live.

## Architecture

```
tokens/*.yaml ──> cli.py ──> market.py         MEXC + CoinGecko
                     ├─────> geckoterminal.py  DEX traders and flow
                     ├─────> dune.py ──> sql/*.sql
                     ├─────> tokenomics.py     unlocks, emissions, flags
                     └─────> report.py ──> data/<token>/report.{md,json}
                                                 └──> dashboard.py
```

## Setup and usage

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env && set -a && . ./.env && set +a    # optional keys

python -m listing_tracker report tokens/arbitrum.yaml
python -m listing_tracker report tokens/celestia.yaml
python -m listing_tracker report tokens/example_synthetic.yaml --offline
streamlit run dashboard.py
pytest
```

A live run can take over a minute because GeckoTerminal is rate limited.
Each live run also appends a depth/flow row to `data/<token>/snapshots.csv`;
run it on a schedule to build a history.

To add a token, copy `tokens/arbitrum.yaml`, set `data_status`
(`documented` with `sources`, or `illustrative`), the allocations and, if the
token issues new supply, an `emissions` block: `annual_rate_pct`, `start`,
optional `decay_pct_per_year`, `first_decay`, `floor_pct`, and `kind`
(`issuance`, or `cap_scenario` for a maximum that is not actual issuance).

## Which metric comes from where

| Metric | Source | Definition |
|---|---|---|
| D1/D7/D30 volume retention | MEXC `klines` 60m, `exchangeInfo` | USDT volume in the 1st, 7th, 30th 24h window from listing (start rounded down to the hour), divided by D1 |
| Order-book depth, spread | MEXC `depth` | resting notional within 0.5% and 2% of mid; snapshot |
| Taker/maker flow (CEX) | MEXC `trades` | split by `isBuyerMaker`; a taker buy is a maker sell; only the most recent trades |
| Unique traders per pool, 24h | GeckoTerminal token pools, `transactions.h24` | `unique_traders`, `buyers`, `sellers` as reported; never summed across pools. The largest pool is a lower bound |
| Unique wallets, recent sample | GeckoTerminal pool `trades` | distinct `tx_from_address` over the 5 busiest pools, in the window all of them cover (at most 300 trades per pool, within 24h) |
| DEX taker flow | GeckoTerminal pool `trades` | USD bought and sold in the same window; the pool is the maker side |
| Price, market cap, FDV, supply, 30d volume | CoinGecko | |
| Allocation, cliffs, linear unlocks, insider share | token YAML | unlocks modelled monthly |
| Emissions | token YAML; base = CoinGecko total supply | annual rate compounded daily, stepping down on each decay date |
| Projected circulating supply | CoinGecko + YAML | circulating + unlocks + actual issuance (cap scenarios excluded) |
| Days of volume | YAML + CoinGecko | new supply at today's price / 30d average daily volume |
| DEX volume by day | Dune `dex.trades` | `sql/volume_retention.sql` |
| Unique active traders | Dune `dex.trades` | distinct `tx_from`, `sql/unique_traders.sql` |
| On-chain buy/sell flow | Dune `dex.trades` | `sql/taker_flow.sql` |

CEX data does not identify traders, so trader counts are DEX only. Dune is the
fuller source (every trade, every day since launch); GeckoTerminal covers only
recent activity.

## Risk flags

| Check | Medium | High |
|---|---|---|
| FDV / market cap | ≥ 3x | ≥ 5x |
| Insider allocation | ≥ 30% | ≥ 50% |
| Current annual issuance (not cap scenarios) | ≥ 5% | ≥ 15% |
| 90-day new supply / circulating | ≥ 3% | ≥ 10% |
| 90-day new-supply value / daily volume | ≥ 1 day | ≥ 5 days |
| Cliff within 90 days | | yes |
| D30 volume below 20% of D1 | yes | |
| Under $50k within 2% of mid | yes | |

These thresholds are my own screening judgement, not backtested.

## Sample output

Real MEXC, CoinGecko and GeckoTerminal responses fetched **2026-12-31**, with
allocations from official documentation (assumptions are marked in the YAML).
No Dune data.

- [Arbitrum report](examples/arbitrum/report.md)
- [Celestia report](examples/celestia/report.md): decaying emission schedule;
  not an EVM token, so no DEX trader data
- [Synthetic example](examples/example_synthetic/report.md): **entirely
  invented** token that demonstrates cliff and high-risk flags

## What is and is not verified

- **Run live:** MEXC, CoinGecko and GeckoTerminal collection, the reports and the
  dashboard.
- **Not run live:** everything Dune. No `DUNE_API_KEY` was available, so the SQL
  has never executed on DuneSQL. The client is tested with a fake session; the
  queries are parsed as Trino SQL and their logic is checked on a few synthetic
  rows in DuckDB. Run each query once on Dune before relying on it.

## Limitations

- On-chain queries cover EVM DEX trades for one chain and one contract.
  `dex.trades` has one row per pool hop, so routed trades can count twice.
- A wallet is not a person; bots and wash trading are not filtered.
- D1 includes listing-hour activity and is usually a spike, so ratios look low.
- Taker flow covers minutes to hours, not a trend. Depth is a single moment.
- Unlocked or emitted is not sold. Treasury-style discretionary allocations are
  excluded. Emissions are projected forward from a documented rate, not read
  from the chain.
- The GeckoTerminal sample window can be short (about an hour for a busy token).
  Routers and bots count as wallets.
- MEXC listing time is used as launch time, which may not be the token's first
  trading anywhere.

MIT licence.
