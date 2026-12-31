# Tokenomics and post-launch listing performance tracker

Builds a listing feedback report for a token: post-launch volume retention,
order-book depth, taker flow, tokenomics and sell-pressure risk, with a
Streamlit dashboard. On-chain metrics come from SQL on Dune.

## Architecture

```
tokens/*.yaml ──> cli.py ──> market.py      MEXC + CoinGecko
                     ├─────> dune.py ──> sql/*.sql
                     ├─────> tokenomics.py  unlocks, sell pressure, flags
                     └─────> report.py ──> data/<token>/report.{md,json}
                                                 └──> dashboard.py
```

## Setup and usage

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env && set -a && . ./.env && set +a    # optional keys

python -m listing_tracker report tokens/arbitrum.yaml
python -m listing_tracker report tokens/example_synthetic.yaml --offline
streamlit run dashboard.py
pytest
```

Each live run also appends a depth/flow row to `data/<token>/snapshots.csv`;
run it on a schedule to build a history.

To add a token, copy `tokens/arbitrum.yaml`, set `data_status`
(`documented` with a source, or `illustrative`) and the schedule.

## Which metric comes from where

| Metric | Source | Definition |
|---|---|---|
| D1/D7/D30 volume retention | MEXC `klines` 60m, `exchangeInfo` | USDT volume in the 1st, 7th, 30th 24h window from listing (start rounded down to the hour), divided by D1 |
| Order-book depth, spread | MEXC `depth` | resting notional within 0.5% and 2% of mid; snapshot |
| Taker buy/sell flow (CEX) | MEXC `trades` | split by `isBuyerMaker`; only the most recent trades |
| Price, market cap, FDV, supply, 30d volume | CoinGecko | |
| Allocation, cliffs, linear unlocks, inflation cap, insider share | token YAML | unlocks modelled monthly |
| Days of volume | YAML + CoinGecko | unlock value at today's price / 30d average daily volume |
| DEX volume by day | Dune `dex.trades` | `sql/volume_retention.sql` |
| Unique active traders | Dune `dex.trades` | distinct `tx_from`, `sql/unique_traders.sql` |
| On-chain buy/sell flow | Dune `dex.trades` | `sql/taker_flow.sql` |

CEX depth and trades do not identify traders, so unique traders is available
only from Dune.

## Risk flags

| Check | Medium | High |
|---|---|---|
| FDV / market cap | ≥ 3x | ≥ 5x |
| Insider allocation | ≥ 30% | ≥ 50% |
| Maximum annual inflation | ≥ 5% | ≥ 15% |
| 90-day unlocks / circulating | ≥ 3% | ≥ 10% |
| 90-day unlock value / daily volume | ≥ 1 day | ≥ 5 days |
| Cliff within 90 days | | yes |
| D30 volume below 20% of D1 | yes | |
| Under $50k within 2% of mid | yes | |

These thresholds are my own screening judgement, not backtested.

## Sample output

- [Arbitrum report](examples/arbitrum/report.md): real MEXC and CoinGecko
  responses fetched **2026-12-31**; allocation from the Arbitrum DAO docs, with
  the stated assumptions in `tokens/arbitrum.yaml`. No Dune data.
- [Synthetic example](examples/example_synthetic/report.md): **entirely
  invented** token that demonstrates cliff and high-risk flags.

## What is and is not verified

- **Run live:** MEXC and CoinGecko collection, the report and the dashboard.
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
- Unlocked is not sold. Treasury-style discretionary allocations are excluded
  from the schedule, and inflation is only flagged, not projected.
- MEXC listing time is used as launch time, which may not be the token's first
  trading anywhere.

MIT licence.
