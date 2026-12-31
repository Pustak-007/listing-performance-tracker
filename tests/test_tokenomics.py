from datetime import date
from pathlib import Path

import pytest

from listing_tracker import tokenomics as t

ROOT = Path(__file__).resolve().parent.parent
CLIFF = {"type": "cliff_linear", "start": date(2023, 3, 16), "cliff_months": 12, "cliff_pct": 25, "months": 48}


def test_cliff_then_monthly():
    assert t.unlocked_fraction(CLIFF, date(2024, 3, 15)) == 0
    assert t.unlocked_fraction(CLIFF, date(2024, 3, 16)) == 0.25
    assert t.unlocked_fraction(CLIFF, date(2024, 4, 16)) == pytest.approx(0.25 + 0.75 / 36)
    assert t.unlocked_fraction(CLIFF, date(2027, 3, 16)) == 1


def test_month_end_clamp():
    assert t.months_elapsed(date(2025, 1, 31), date(2025, 2, 28)) == 1
    assert t.months_elapsed(date(2025, 1, 31), date(2025, 2, 27)) == 0


def test_shipped_token_files_load():
    for name in ("arbitrum", "example_synthetic"):
        t.load_token(ROOT / "tokens" / f"{name}.yaml")


def test_synthetic_cliff_is_flagged_high():
    token = t.load_token(ROOT / "tokens" / "example_synthetic.yaml")
    result = t.analyse(token, token["market"], date(2026, 12, 31))
    flags = t.risk_flags(result)
    assert result["insider_pct"] == 38
    assert any("cliff" in f["text"] for f in flags) and t.profile(flags) == "HIGH RISK"


def test_missing_market_values_stay_missing():
    token = t.load_token(ROOT / "tokens" / "arbitrum.yaml")
    result = t.analyse(token, {}, date(2026, 12, 31))
    assert result["fdv_to_mcap"] is None and result["unlocks"]["90d"]["value_usd"] is None
