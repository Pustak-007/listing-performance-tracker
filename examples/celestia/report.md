# Listing feedback report: Celestia

- Generated: 2026-12-31 11:58 UTC
- Token schedule input: DOCUMENTED
- Risk profile: **HIGH RISK**

## Risk flags

- **high**: insiders hold 53.2% of the allocation
- **medium**: D30 volume is only 6% of D1

## Volume retention (MEXC spot, 24h windows from listing)

Listing time (MEXC `firstOpenTime`): 2023-10-31 15:10 UTC

| Window | Volume (USDT) | vs D1 |
|---|---|---|
| D1 | $13,229,745 | 100% |
| D7 | $358,093 | 3% |
| D30 | $842,666 | 6% |

## Order-book depth (MEXC, single snapshot)

Spread: 7.8 bps

| Band around mid | Bids (USDT) | Asks (USDT) | Full band returned |
|---|---|---|---|
| 0.5% | $153,329 | $45,429 | yes |
| 2.0% | $184,605 | $82,280 | yes |

## Taker / maker flow (MEXC, most recent public trades)

Every trade has one taker and one maker, so a taker buy is a maker sell.

201 trades over 1,586 seconds: taker buys $4,234, taker sells $3,214 (buy share 57%). Too short a window to infer a trend.

## Unique active traders and DEX flow (GeckoTerminal)

Not available: no EVM DEX token configured.

## On-chain history (Dune)

Not available: no on-chain address or listing time. Daily D1-D30 on-chain history needs Dune.

## Tokenomics

- Price: $0.255949
- Market cap: $256,815,868; FDV: $303,285,687; FDV/MC: 1.18x
- 30d average daily volume (all venues): $25,360,914
- Insider allocation: 53.2%
- Emissions: 2.33% a year now (protocol inflation: 2.5% from v6, falling 6.7% a year to 1.5%)

### Projected new supply and sell pressure

Modelled from the token YAML (not observed on-chain; unlocked or emitted does not mean sold).

| Horizon | Unlocks | of which insiders | Emissions | Total new | % of circulating | Projected circulating | Value today | Days of volume |
|---|---|---|---|---|---|---|---|---|
| 30d | 5,581,250 | 0 | 2,273,686 | 7,854,936 | 0.8% | 1,011,194,574 | $2,010,463 | 0.1 |
| 90d | 16,743,750 | 0 | 6,834,156 | 23,577,906 | 2.3% | 1,026,917,543 | $6,034,742 | 0.2 |
| 365d | 55,812,500 | 0 | 27,644,792 | 83,457,292 | 8.3% | 1,086,796,929 | $21,360,810 | 0.8 |

## Schedule sources

- Allocation, unlocks, inflation history: https://docs.celestia.org/learn/TIA/staking-governance-supply/
- 2.5% rate and 6.7% annual disinflation to 1.5%: https://cips.celestia.org/cip-041.html

## Metric sources

| Metric | Source |
|---|---|
| D1/D7/D30 volume retention | MEXC `/api/v3/klines` (60m) and `/exchangeInfo` |
| Depth, spread | MEXC `/api/v3/depth` |
| Taker buy/sell flow (CEX) | MEXC `/api/v3/trades` (`isBuyerMaker`) |
| Price, market cap, FDV, circulating supply, 30d volume | CoinGecko |
| Allocations, unlocks, emissions, insider share | token YAML file |
| Unique traders and DEX buy/sell (recent) | GeckoTerminal pools and trades |
| On-chain volume, unique traders, on-chain flow | Dune `dex.trades` via `sql/` |

_Screening aid, not investment advice._
