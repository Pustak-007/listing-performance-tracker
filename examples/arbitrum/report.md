# Listing feedback report: Arbitrum

- Generated: 2026-12-31 11:56 UTC
- Token schedule input: DOCUMENTED
- Risk profile: **ELEVATED**

## Risk flags

- **medium**: insiders hold 44.5% of the allocation
- **medium**: next 90 days of unlocks and emissions add 4.5% to circulating supply
- **medium**: D30 volume is only 6% of D1

## Volume retention (MEXC spot, 24h windows from listing)

Listing time (MEXC `firstOpenTime`): 2023-03-23 13:04 UTC

| Window | Volume (USDT) | vs D1 |
|---|---|---|
| D1 | $56,084,219 | 100% |
| D7 | $5,564,096 | 10% |
| D30 | $3,412,991 | 6% |

## Order-book depth (MEXC, single snapshot)

Spread: 12.1 bps

| Band around mid | Bids (USDT) | Asks (USDT) | Full band returned |
|---|---|---|---|
| 0.5% | $105,352 | $65,000 | yes |
| 2.0% | $380,186 | $303,609 | yes |

## Taker / maker flow (MEXC, most recent public trades)

Every trade has one taker and one maker, so a taker buy is a maker sell.

201 trades over 9,318 seconds: taker buys $2,331, taker sells $2,690 (buy share 46%). Too short a window to infer a trend.

## Unique active traders and DEX flow (GeckoTerminal)

- Largest pool by traders, ARB / WETH 0.05% (uniswap_v3_arbitrum), last 24h: 394 unique traders, 262 buyers, 308 sellers. A lower bound for the token; a wallet can be both.
- Swaps in 20 listed pools, 24h: 13,826 buys, 13,916 sells; pool volume $5,243,187.
- De-duplicated over 5 busiest pools, last 1.0h (since 2026-12-31 10:57 UTC): **136 unique wallets** (101 bought, 102 sold, 67 did both).
- DEX taker flow in that window: buys $104,289, sells $93,957 (the pool is the maker side).

| Pool | DEX | Unique traders 24h | Buyers | Sellers | Volume 24h |
|---|---|---|---|---|---|
| ARB / WETH 0.044% | aero-slipstream-arbitrum | 316 | 202 | 248 | $2,947,419 |
| ARB / WETH 0.05% | uniswap_v3_arbitrum | 394 | 262 | 308 | $1,918,672 |
| ARB / USDC 0.3% | uniswap_v3_arbitrum | 131 | 108 | 97 | $104,544 |
| USDG / ARB 0.012% | aero-slipstream-arbitrum | 106 | 69 | 79 | $75,241 |
| ARB / USDC 0.05% | uniswap_v3_arbitrum | 175 | 129 | 141 | $61,412 |

## On-chain history (Dune)

Not available: DUNE_API_KEY is not set. Daily D1-D30 on-chain history needs Dune.

## Tokenomics

- Price: $0.099203
- Market cap: $714,864,773; FDV: $992,155,447; FDV/MC: 1.39x
- 30d average daily volume (all venues): $94,353,939
- Insider allocation: 44.5%
- Emissions: 2.00% a year now (2% governance cap scenario; not actual issuance)

### Projected new supply and sell pressure

Modelled from the token YAML (not observed on-chain; unlocked or emitted does not mean sold).

| Horizon | Unlocks | of which insiders | Emissions | Total new | % of circulating | Projected circulating | Value today | Days of volume |
|---|---|---|---|---|---|---|---|---|
| 30d | 108,270,833 | 92,645,833 | 0 | 108,270,833 | 1.5% | 7,313,439,895 | $10,740,791 | 0.1 |
| 90d | 324,812,500 | 277,937,500 | 0 | 324,812,500 | 4.5% | 7,529,981,562 | $32,222,374 | 0.3 |
| 365d | 340,437,500 | 277,937,500 | 0 | 340,437,500 | 4.7% | 7,545,606,562 | $33,772,421 | 0.4 |

Cap scenario, **not actual issuance** and not included above: if the maximum were minted, extra tokens would be 16,451,423 (30d), 49,435,510 (90d), 202,007,810 (365d).

## Schedule sources

- https://docs.arbitrum.foundation/airdrop-eligibility-distribution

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
