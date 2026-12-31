"""All inputs here are synthetic."""
from listing_tracker import market


def test_depth_bands_and_completeness():
    book = {"bids": [["99.9", "10"], ["99", "10"], ["90", "1"]],
            "asks": [["100.1", "5"], ["101", "5"]]}
    out = market.depth_metrics(book)
    assert round(out["spread_bps"], 6) == 20
    assert out["bands"]["0.5%"]["bid_usdt"] == 999
    assert out["bands"]["2.0%"]["ask_usdt"] == 1005.5
    assert out["bands"]["2.0%"]["complete"] is False  # asks end at +1%


def test_taker_side_from_is_buyer_maker():
    trades = [{"quoteQty": "30", "isBuyerMaker": False, "time": 0},
              {"quoteQty": "10", "isBuyerMaker": True, "time": 5000}]
    out = market.flow_metrics(trades)
    assert out["taker_buy_share"] == 0.75 and out["window_seconds"] == 5


class FakeHttp:
    def get_json(self, url, params=None, headers=None):
        day = params["startTime"] // market.DAY_MS
        volume = {0: "100", 6: "50", 29: "10"}[day]
        return [[params["startTime"], "1", "1", "1", "1", "1", 0, volume]]


def test_retention_and_unfinished_window():
    out = market.retention(FakeHttp(), "X", 0, now_ms=10 * market.DAY_MS)
    assert out["retention_vs_d1"] == {"D1": 1.0, "D7": 0.5, "D30": None}
