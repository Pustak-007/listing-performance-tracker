"""Unlock schedules, emissions, insider share, sell pressure and risk flags."""
from __future__ import annotations

import calendar
from datetime import date, timedelta
from pathlib import Path

import yaml

SCHEDULE_TYPES = {"tge", "linear", "cliff_linear", "discretionary"}


def load_token(path: str | Path) -> dict:
    token = yaml.safe_load(Path(path).read_text())
    for key in ("name", "data_status"):
        if not token.get(key):
            raise ValueError(f"{path}: '{key}' is required")
    if token["data_status"] not in ("documented", "illustrative"):
        raise ValueError(f"{path}: data_status must be 'documented' or 'illustrative'")
    allocations = token.get("allocations") or []
    for a in allocations:
        if a["schedule"]["type"] not in SCHEDULE_TYPES:
            raise ValueError(f"{path}: unknown schedule type {a['schedule']['type']!r}")
    emissions = token.get("emissions")
    if emissions and emissions.get("kind") not in ("issuance", "cap_scenario"):
        raise ValueError(f"{path}: emissions.kind must be 'issuance' or 'cap_scenario'")
    if allocations and abs(sum(a["pct"] for a in allocations) - 100) > 0.5:
        raise ValueError(f"{path}: allocation percentages must sum to 100")
    return token


def add_months(start: date, months: int) -> date:
    year, month = divmod(start.month - 1 + months, 12)
    year, month = start.year + year, month + 1
    return date(year, month, min(start.day, calendar.monthrange(year, month)[1]))


def months_elapsed(start: date, on: date) -> int:
    months = (on.year - start.year) * 12 + on.month - start.month
    return months - 1 if on < add_months(start, months) else months


def unlocked_fraction(schedule: dict, on: date) -> float:
    """Fraction of one allocation unlocked on a date; unlocks happen monthly.

    cliff_linear: nothing before the cliff, `cliff_pct` at the cliff, then equal
    monthly steps until `months` (total duration) after the start.
    """
    kind = schedule["type"]
    if kind == "discretionary":
        return 0.0
    start = schedule["start"]
    if on < start:
        return 0.0
    if kind == "tge":
        return 1.0
    elapsed, total = months_elapsed(start, on), schedule["months"]
    if kind == "linear":
        return min(elapsed / total, 1.0)
    cliff, at_cliff = schedule["cliff_months"], schedule["cliff_pct"] / 100
    if elapsed < cliff:
        return 0.0
    if elapsed >= total:
        return 1.0
    return at_cliff + (1 - at_cliff) * (elapsed - cliff) / (total - cliff)


def unlocked_tokens(token: dict, on: date, insiders_only: bool = False) -> float:
    total = token["supply"]["total"]
    return sum(total * a["pct"] / 100 * unlocked_fraction(a["schedule"], on)
               for a in token.get("allocations") or [] if a.get("insider") or not insiders_only)


def upcoming_cliffs(token: dict, today: date, horizon_days: int = 90) -> list[dict]:
    found = []
    for a in token.get("allocations") or []:
        s = a["schedule"]
        if s["type"] == "cliff_linear":
            when = add_months(s["start"], s["cliff_months"])
            if today < when <= today + timedelta(days=horizon_days):
                found.append({"name": a["name"], "date": when.isoformat()})
    return found


def emission_rate(emissions: dict, on: date) -> float:
    """Annual rate (%) in force on a date: stepwise decay on each anniversary, with a floor."""
    if on < emissions["start"]:
        return 0.0
    rate, step = emissions["annual_rate_pct"], emissions.get("first_decay")
    decay = emissions.get("decay_pct_per_year", 0)
    years = 0
    while step and decay and add_months(step, 12 * years) <= on:
        rate *= 1 - decay / 100
        years += 1
    return max(rate, emissions.get("floor_pct", 0))


def emitted_tokens(emissions: dict | None, base_supply: float, start: date, end: date) -> float:
    """Tokens issued between two dates, compounding daily on the growing supply."""
    if not emissions:
        return 0.0
    supply = base_supply
    for offset in range((end - start).days):
        supply += supply * emission_rate(emissions, start + timedelta(days=offset)) / 100 / 365
    return supply - base_supply


def analyse(token: dict, market: dict, today: date) -> dict:
    """Combine the token's schedule with live market figures."""
    mc, fdv = market.get("market_cap_usd"), market.get("fdv_usd")
    price, volume = market.get("price_usd"), market.get("avg_daily_volume_30d_usd")
    supply = token.get("supply") or {}
    total = supply.get("total")
    circulating = market.get("circulating_supply")
    emissions = token.get("emissions")
    scenario = bool(emissions) and emissions["kind"] == "cap_scenario"
    base = market.get("total_supply") or total
    out = {"fdv_to_mcap": fdv / mc if mc and fdv else None,
           "emissions": None, "insider_pct": None, "unlocks": {},
           "cliffs_next_90d": [], "unlock_series": []}
    if emissions and base:
        out["emissions"] = {"kind": emissions["kind"], "note": emissions.get("note"),
                            "current_annual_rate_pct": emission_rate(emissions, today),
                            "base_supply": base}
    allocations = token.get("allocations") or []
    if not allocations or not total:
        return out

    out["insider_pct"] = sum(a["pct"] for a in allocations if a.get("insider"))
    out["cliffs_next_90d"] = upcoming_cliffs(token, today)
    for days in (30, 90, 365):
        later = today + timedelta(days=days)
        unlock = unlocked_tokens(token, later) - unlocked_tokens(token, today)
        emitted = emitted_tokens(emissions, base, today, later) if base else 0.0
        issued = 0.0 if scenario else emitted  # a governance cap is not real issuance
        added = unlock + issued
        value = lambda tokens: tokens * price if price else None
        pct = lambda tokens: 100 * tokens / circulating if circulating else None
        out["unlocks"][f"{days}d"] = {
            "unlock_tokens": unlock,
            "insider_tokens": unlocked_tokens(token, later, True) - unlocked_tokens(token, today, True),
            "emission_tokens": issued,
            "scenario_emission_tokens": emitted if scenario else 0.0,
            "total_tokens": added,
            "unlock_pct_of_circulating": pct(unlock),
            "emission_pct_of_circulating": pct(issued),
            "pct_of_circulating": pct(added),
            "projected_circulating": circulating + added if circulating else None,
            "unlock_value_usd": value(unlock),
            "emission_value_usd": value(issued),
            "value_usd": value(added),
            "days_of_volume": value(added) / volume if price and volume else None,
        }

    starts = [a["schedule"]["start"] for a in allocations if "start" in a["schedule"]]
    month = 0
    while starts and month <= 60:
        on = add_months(min(starts), month)
        row = {"date": on.isoformat(), "insiders": unlocked_tokens(token, on, True),
               "others": unlocked_tokens(token, on) - unlocked_tokens(token, on, True),
               "emissions": None}
        if emissions and base and on >= today:  # projected forward only
            row["emissions"] = emitted_tokens(emissions, base, today, on)
        out["unlock_series"].append(row)
        month += 1
    return out


def risk_flags(analysis: dict, retention: dict | None = None, depth: dict | None = None) -> list[dict]:
    """Thresholds are this project's own screening judgement."""
    flags: list[dict] = []

    def check(value, medium, high, text):
        if value is None:
            return
        if high is not None and value >= high:
            flags.append({"severity": "high", "text": text.format(value)})
        elif value >= medium:
            flags.append({"severity": "medium", "text": text.format(value)})

    check(analysis.get("fdv_to_mcap"), 3, 5, "FDV is {:.1f}x circulating market cap")
    check(analysis.get("insider_pct"), 30, 50, "insiders hold {:.1f}% of the allocation")
    emissions = analysis.get("emissions") or {}
    if emissions.get("kind") == "issuance":
        check(emissions.get("current_annual_rate_pct"), 5, 15, "emissions run at {:.1f}% a year")
    quarter = (analysis.get("unlocks") or {}).get("90d") or {}
    check(quarter.get("pct_of_circulating"), 3, 10, "next 90 days of unlocks and emissions add {:.1f}% to circulating supply")
    check(quarter.get("days_of_volume"), 1, 5, "next 90 days of new supply equals {:.1f} days of average volume")
    for cliff in analysis.get("cliffs_next_90d") or []:
        flags.append({"severity": "high", "text": f"cliff for {cliff['name']} on {cliff['date']}"})
    d30 = ((retention or {}).get("retention_vs_d1") or {}).get("D30")
    if d30 is not None and d30 < 0.2:
        flags.append({"severity": "medium", "text": f"D30 volume is only {d30:.0%} of D1"})
    band = ((depth or {}).get("bands") or {}).get("2.0%")
    if band and band["complete"] and min(band["bid_usdt"], band["ask_usdt"]) < 50_000:
        flags.append({"severity": "medium", "text": "less than $50k resting within 2% of mid on one side"})
    return flags


def profile(flags: list[dict]) -> str:
    if any(f["severity"] == "high" for f in flags):
        return "HIGH RISK"
    return "ELEVATED" if len(flags) >= 2 else "NO MAJOR FLAGS" if not flags else "MINOR FLAGS"
