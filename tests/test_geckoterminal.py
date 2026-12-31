"""All inputs here are synthetic."""
from datetime import datetime, timezone

from listing_tracker import geckoterminal as g

TOKEN = "0xaaa"
NOW = datetime(2026, 1, 2, 12, 0, tzinfo=timezone.utc)


def trade(wallet, side, minute, usd="10"):
    ends = ("0xother", TOKEN) if side == "buy" else (TOKEN, "0xother")
    return {"tx_from_address": wallet, "from_token_address": ends[0], "to_token_address": ends[1],
            "block_timestamp": f"2026-01-02T11:{minute:02d}:00Z", "volume_in_usd": usd}


def test_wallets_deduplicated_across_pools_and_sides():
    out = g.sample_metrics([[trade("w1", "buy", 1), trade("w1", "sell", 2)],
                            [trade("W1", "buy", 3), trade("w2", "sell", 4)]], TOKEN, NOW)
    assert (out["unique_wallets"], out["unique_buyers"], out["unique_sellers"]) == (2, 1, 2)
    assert out["wallets_on_both_sides"] == 1 and out["buy_usd"] == 20


def test_truncated_pool_shortens_the_common_window(monkeypatch):
    monkeypatch.setattr(g, "TRADE_CAP", 2)
    out = g.sample_metrics([[trade("w1", "buy", 30), trade("w2", "buy", 40)],
                            [trade("w3", "buy", 10)]], TOKEN, NOW)
    assert out["unique_wallets"] == 2 and out["window_hours"] == 0.5


def test_buy_sell_flipped_when_token_is_quote():
    pool = {"attributes": {"address": "p", "name": "X / AAA", "volume_usd": {"h24": "5"},
                           "transactions": {"h24": {"buys": 3, "sells": 1, "buyers": 2, "sellers": 1,
                                                    "unique_traders": 3}}},
            "relationships": {"base_token": {"data": {"id": "eth_0xbbb"}}, "dex": {"data": {"id": "d"}}}}
    row = g.pool_row(pool, TOKEN)
    assert (row["buys_24h"], row["sells_24h"], row["buyers_24h"]) == (1, 3, 1)
