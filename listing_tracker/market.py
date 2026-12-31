"""Public market data: MEXC spot API (no key) and CoinGecko."""
from __future__ import annotations

import os

from .http import HttpClient

MEXC = "https://api.mexc.com/api/v3"
COINGECKO = "https://api.coingecko.com/api/v3"
HOUR_MS = 3_600_000
DAY_MS = 24 * HOUR_MS


def listing_time_ms(http: HttpClient, symbol: str) -> int | None:
    """MEXC's first trading time for a spot symbol (exchangeInfo.firstOpenTime)."""
    info = http.get_json(f"{MEXC}/exchangeInfo", {"symbol": symbol})
    symbols = info.get("symbols") or []
    return (symbols[0].get("firstOpenTime") or None) if symbols else None


def window_volume(http: HttpClient, symbol: str, listing_ms: int, day: int, now_ms: int) -> float | None:
    """Quote volume in the 24h window number `day` after listing (day 1 = first 24h).

    Returns None if the window has not finished or the API has no candles for it.
    """
    start = listing_ms - listing_ms % HOUR_MS + (day - 1) * DAY_MS
    end = start + DAY_MS
    if end > now_ms:
        return None
    candles = http.get_json(f"{MEXC}/klines", {
        "symbol": symbol, "interval": "60m", "startTime": start, "endTime": end - 1, "limit": 500})
    volumes = [float(c[7]) for c in candles if start <= c[0] < end]
    return sum(volumes) if volumes else None


def retention(http: HttpClient, symbol: str, listing_ms: int, now_ms: int, days=(1, 7, 30)) -> dict:
    volumes = {f"D{d}": window_volume(http, symbol, listing_ms, d, now_ms) for d in days}
    base = volumes.get("D1")
    ratios = {k: (v / base if v is not None and base else None) for k, v in volumes.items()}
    return {"volume_usdt": volumes, "retention_vs_d1": ratios}


def depth_metrics(book: dict, bands=(0.005, 0.02)) -> dict:
    """Spread and resting notional within +/- each band of the mid price."""
    bids = [(float(p), float(q)) for p, q in book.get("bids", [])]
    asks = [(float(p), float(q)) for p, q in book.get("asks", [])]
    if not bids or not asks:
        raise ValueError("order book is empty")
    best_bid, best_ask = max(p for p, _ in bids), min(p for p, _ in asks)
    mid = (best_bid + best_ask) / 2
    out = {"mid": mid, "spread_bps": (best_ask - best_bid) / mid * 1e4, "bands": {}}
    for band in bands:
        low, high = mid * (1 - band), mid * (1 + band)
        out["bands"][f"{band:.1%}"] = {
            "bid_usdt": sum(p * q for p, q in bids if p >= low),
            "ask_usdt": sum(p * q for p, q in asks if p <= high),
            # False means the returned book ends inside the band: a lower bound only
            "complete": min(p for p, _ in bids) <= low and max(p for p, _ in asks) >= high,
        }
    return out


def order_book(http: HttpClient, symbol: str) -> dict:
    return depth_metrics(http.get_json(f"{MEXC}/depth", {"symbol": symbol, "limit": 5000}, ttl=0))  # live snapshot


def flow_metrics(trades: list[dict]) -> dict:
    """Taker buy/sell split. isBuyerMaker=True means the taker was the seller."""
    if not trades:
        raise ValueError("no trades returned")
    buy = sum(float(t["quoteQty"]) for t in trades if not t["isBuyerMaker"])
    sell = sum(float(t["quoteQty"]) for t in trades if t["isBuyerMaker"])
    times = [t["time"] for t in trades]
    return {"trades": len(trades), "window_seconds": (max(times) - min(times)) / 1000,
            "taker_buy_usdt": buy, "taker_sell_usdt": sell,
            "taker_buy_share": buy / (buy + sell) if buy + sell else None}


def recent_flow(http: HttpClient, symbol: str) -> dict:
    return flow_metrics(http.get_json(f"{MEXC}/trades", {"symbol": symbol, "limit": 1000}, ttl=0))


def coingecko_snapshot(http: HttpClient, coin_id: str) -> dict:
    key = os.environ.get("COINGECKO_API_KEY")
    headers = {"x-cg-demo-api-key": key} if key else {}
    d = http.get_json(f"{COINGECKO}/coins/{coin_id}", {
        "localization": "false", "tickers": "false",
        "community_data": "false", "developer_data": "false"}, headers)
    m = d.get("market_data") or {}
    chart = http.get_json(f"{COINGECKO}/coins/{coin_id}/market_chart",
                          {"vs_currency": "usd", "days": 30, "interval": "daily"}, headers)
    volumes = [v for _, v in chart.get("total_volumes", [])]
    return {
        "price_usd": (m.get("current_price") or {}).get("usd"),
        "market_cap_usd": (m.get("market_cap") or {}).get("usd") or None,
        "fdv_usd": (m.get("fully_diluted_valuation") or {}).get("usd") or None,
        "circulating_supply": m.get("circulating_supply") or None,
        "total_supply": m.get("total_supply"),
        "avg_daily_volume_30d_usd": sum(volumes) / len(volumes) if volumes else None,
    }
