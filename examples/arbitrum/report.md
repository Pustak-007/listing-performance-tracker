# Listing feedback report: Arbitrum

- Generated: 2026-12-31 11:49 UTC
- Token schedule input: DOCUMENTED
- Risk profile: **ELEVATED**

## Risk flags

- **medium**: insiders hold 44.5% of the allocation
- **medium**: next 90 days unlock 4.5% of circulating supply
- **medium**: D30 volume is only 6% of D1

## Volume retention (MEXC spot, 24h windows from listing)

Listing time (MEXC `firstOpenTime`): 2023-03-23 13:04 UTC

| Window | Volume (USDT) | vs D1 |
|---|---|---|
| D1 | $56,084,219 | 100% |
| D7 | $5,564,096 | 10% |
| D30 | $3,412,991 | 6% |

## Order-book depth (MEXC, single snapshot)

Spread: 9.1 bps

| Band around mid | Bids (USDT) | Asks (USDT) | Full band returned |
|---|---|---|---|
| 0.5% | $78,779 | $80,247 | yes |
| 2.0% | $391,809 | $316,454 | yes |

## Taker flow (MEXC, most recent public trades)

201 trades over 8,879 seconds: taker buys $3,285, taker sells $2,641 (buy share 55%). Too short a window to infer a trend.

## On-chain activity (Dune, DEX only)

Not available: DUNE_API_KEY is not set. Unique active traders therefore has no value in this report.

## Tokenomics

- Price: $0.099138
- Market cap: $714,303,816; FDV: $991,376,899; FDV/MC: 1.39x
- 30d average daily volume (all venues): $94,330,089
- Insider allocation: 44.5%
- Maximum annual inflation: 2%

Modelled scheduled unlocks (an estimate from the YAML schedule, not on-chain observation; unlocked does not mean sold):

| Horizon | Tokens | of which insiders | % of circulating | Value today | Days of volume |
|---|---|---|---|---|---|
| 30d | 108,270,833 | 92,645,833 | 1.5% | $10,733,754 | 0.1 |
| 90d | 324,812,500 | 277,937,500 | 4.5% | $32,201,262 | 0.3 |
| 365d | 340,437,500 | 277,937,500 | 4.7% | $33,750,293 | 0.4 |

## Metric sources

| Metric | Source |
|---|---|
| D1/D7/D30 volume retention | MEXC `/api/v3/klines` (60m) and `/exchangeInfo` |
| Depth, spread | MEXC `/api/v3/depth` |
| Taker buy/sell flow (CEX) | MEXC `/api/v3/trades` (`isBuyerMaker`) |
| Price, market cap, FDV, circulating supply, 30d volume | CoinGecko |
| Allocations, unlocks, inflation, insider share | token YAML file |
| On-chain volume, unique traders, on-chain flow | Dune `dex.trades` via `sql/` |

_Screening aid, not investment advice._
