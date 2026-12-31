"""On-chain DEX activity from GeckoTerminal's free public API (no key).

Two different measures, never added together:

* per pool: GeckoTerminal's own 24h `unique_traders`, `buyers`, `sellers`.
  A wallet can appear in several pools, so pool counts are not summed; the
  largest pool's count is a lower bound for the token.
* trade sample: the pool trades endpoint returns at most the latest 300 trades
  of a pool, with the signing wallet. Wallets are de-duplicated across the
  busiest pools over one window that all of them cover completely.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from .http import FetchError, HttpClient

API = "https://api.geckoterminal.com/api/v2"
NETWORKS = {"ethereum": "eth", "arbitrum": "arbitrum", "bnb": "bsc", "base": "base",
            "optimism": "optimism", "polygon": "polygon_pos"}
TRADE_CAP = 300


def _time(text: str) -> datetime:
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def pool_row(pool: dict, token: str) -> dict:
    """Normalise one pool so that buy/sell always refer to `token`."""
    a = pool["attributes"]
    day = (a.get("transactions") or {}).get("h24") or {}
    is_quote = not pool["relationships"]["base_token"]["data"]["id"].lower().endswith(token.lower())
    buys, sells = ("sells", "buys") if is_quote else ("buys", "sells")
    buyers, sellers = ("sellers", "buyers") if is_quote else ("buyers", "sellers")
    return {"address": a["address"], "name": a.get("name"),
            "dex": pool["relationships"]["dex"]["data"]["id"],
            "volume_24h_usd": float((a.get("volume_usd") or {}).get("h24") or 0),
            "buys_24h": day.get(buys), "sells_24h": day.get(sells),
            "buyers_24h": day.get(buyers), "sellers_24h": day.get(sellers),
            "unique_traders_24h": day.get("unique_traders")}


def sample_metrics(trades_by_pool: list[list[dict]], token: str, now: datetime) -> dict | None:
    """De-duplicate wallets and split buy/sell over the common complete window."""
    token = token.lower()
    start = now - timedelta(hours=24)
    for trades in trades_by_pool:
        if len(trades) >= TRADE_CAP:  # truncated: complete only from its oldest trade
            start = max(start, min(_time(t["block_timestamp"]) for t in trades))
    kept = [t for trades in trades_by_pool for t in trades if _time(t["block_timestamp"]) >= start]
    buys = [t for t in kept if t["to_token_address"].lower() == token]
    sells = [t for t in kept if t["from_token_address"].lower() == token]
    if not buys and not sells:
        return None
    wallets = lambda rows: {t["tx_from_address"].lower() for t in rows}
    usd = lambda rows: sum(float(t["volume_in_usd"]) for t in rows)
    return {"window_start": start.strftime("%Y-%m-%d %H:%M UTC"),
            "window_hours": (now - start).total_seconds() / 3600,
            "trades": len(buys) + len(sells),
            "unique_wallets": len(wallets(buys) | wallets(sells)),
            "unique_buyers": len(wallets(buys)), "unique_sellers": len(wallets(sells)),
            "wallets_on_both_sides": len(wallets(buys) & wallets(sells)),
            "buy_usd": usd(buys), "sell_usd": usd(sells)}


def activity(http: HttpClient, blockchain: str, token: str, sample_pools: int = 5,
             now: datetime | None = None) -> dict:
    network = NETWORKS.get(blockchain)
    if not network:
        raise ValueError(f"no GeckoTerminal network mapped for {blockchain!r}")
    data = http.get_json(f"{API}/networks/{network}/tokens/{token.lower()}/pools", {"page": 1}, ttl=0)
    pools = sorted((pool_row(p, token) for p in data.get("data") or []),
                   key=lambda p: -p["volume_24h_usd"])
    if not pools:
        raise ValueError("GeckoTerminal returned no pools")

    trades, sampled = [], []
    for pool in pools[:sample_pools]:
        try:
            raw = http.get_json(f"{API}/networks/{network}/pools/{pool['address']}/trades", ttl=0)
        except FetchError:
            continue
        trades.append([t["attributes"] for t in raw.get("data") or []])
        sampled.append(pool["name"])
    now = now or datetime.now(timezone.utc)
    largest = max(pools, key=lambda p: p["unique_traders_24h"] or 0)
    total = lambda key: sum(p[key] or 0 for p in pools)
    sample = sample_metrics(trades, token, now)
    if sample:
        sample["pools"] = sampled
    return {"network": network, "pools_listed": len(pools), "pools": pools[:sample_pools],
            "volume_24h_usd": total("volume_24h_usd"), "buys_24h": total("buys_24h"),
            "sells_24h": total("sells_24h"), "largest_pool_by_traders": largest, "sample": sample}
