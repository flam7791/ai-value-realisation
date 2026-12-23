"""What the page about this tool lets a visitor change, and how the answer is worked out."""
from __future__ import annotations

import copy
from datetime import date
from pathlib import Path

from avr.engine import assess
from avr.io import load_json, load_measurements, load_rules, load_validations

REPO = "ai-value-realisation"
FILES = ["src", "config", "examples/northwind"]
ABOUT = "What eight AI uses are worth: claimed, measured against people who did not get the AI, and signed off by Finance."
CONTROLS_TITLE = "Change how value is counted"
CASE = Path(__file__).resolve().parents[1] / "examples/northwind"
PORTFOLIO, SERIES = load_json(CASE / "portfolio.json"), load_measurements(CASE / "measurements.csv")
VALIDATIONS, RULES, AS_OF = load_validations(CASE / "validations.csv"), load_rules(), date(2026, 11, 30)
STATE = {"control_group": True, "finance": True, "on_track": RULES["on_track_min_pct"], "run_cost": 100}
CONTROLS = [
    {"name": "control_group", "type": "toggle", "label": "Compare with a group that did not get the AI",
     "hint": "Without it, every improvement is credited to the AI, including what would have happened anyway."},
    {"name": "finance", "type": "toggle", "label": "Count only what Finance signed off as validated",
     "hint": "Untick to see the register before Finance has looked at anything."},
    {"name": "on_track", "type": "range", "label": "Share of the claim that counts as on track", "min": 55, "max": 100, "step": 5, "unit": "%"},
    {"name": "run_cost", "type": "range", "label": "Running cost, against today's", "min": 50, "max": 300, "step": 25, "unit": "%"},
]
STATUS = {"on track": "good", "at risk": "warn", "off track": "bad", "ramping": "", "KPI only, not valued": "", "no claim": ""}
WORD = {"ramping": "still growing", "KPI only, not valued": "not valued in money"}
FLAG = {"G1": "Nobody is named to deliver the benefit.", "G3": "Live without a risk sign-off.", "G4": "Finance has not signed anything off.",
        "G8": "No comparison group."}


def _run(state: dict) -> dict:
    portfolio = copy.deepcopy(PORTFOLIO)
    for uc in portfolio["use_cases"]:
        uc["costs"]["run_per_month"] = round(uc["costs"]["run_per_month"] * state["run_cost"] / 100)
        for b in uc["benefits"]:
            if not state["control_group"]:
                b.pop("control_baseline", None)
    rules = {**RULES, "on_track_min_pct": state["on_track"], "at_risk_min_pct": min(RULES["at_risk_min_pct"], state["on_track"])}
    return assess(portfolio, SERIES, VALIDATIONS if state["finance"] else [], rules, AS_OF)


def _payback(u: dict) -> str:
    months = u["value"].get("payback_months_measured")
    if months is None:
        return "never" if u["benefits"][0]["status"] == "off track" else "-"
    return f"{months} months" if months <= 60 else "over 5 years"


def _flags(u: dict) -> str:
    return " ".join(FLAG[x["code"]] for x in u["findings"] if x["code"] in FLAG)


def eur(x) -> str:
    return "-" if x is None else f"€{x:,.0f}"


def view(state: dict) -> dict:
    result, honest = _run(state), _run(STATE)
    v = result["portfolio"]["value"]
    rows = []
    for u in result["use_cases"]:
        b, uv = u["benefits"][0], u["value"]
        rows.append({"cells": [
            {"text": u["name"], "sub": b["kpi"]}, eur(uv["claimed_annual"] or None), eur(uv["measured_run_rate_annual"]),
            _payback(u), {"text": WORD.get(b["status"], b["status"]), "tone": STATUS[b["status"]], "sub": _flags(u)}]})
    extra = v["measured_run_rate_annual"] - honest["portfolio"]["value"]["measured_run_rate_annual"]
    answer = (f"The business cases promise {eur(v['claimed_annual'])} a year. {eur(v['measured_run_rate_annual'])} is measured, and Finance has "
              f"signed off {eur(v['validated_total_to_date'])} so far.")
    if extra > 0:
        answer += f" Without a comparison group, {eur(extra)} a year of ordinary improvement is credited to the AI."
    decisions = [f"{d.get('name') or d['item']}: {'; '.join(d['options'])}." for d in result["decisions_for_board"]]
    blocks: list[dict] = [
        {"type": "bars", "title": "Three meanings of value", "rows": [
            {"label": "Claimed, a year", "value": v["claimed_annual"], "text": eur(v["claimed_annual"])},
            {"label": "Measured, a year", "value": v["measured_run_rate_annual"], "text": eur(v["measured_run_rate_annual"]), "tone": "warn"},
            {"label": "Signed off to date", "value": v["validated_total_to_date"], "text": eur(v["validated_total_to_date"]), "tone": "good"}]},
        {"type": "table", "title": "Use by use", "columns": [{"text": "Use"}, {"text": "Claimed", "num": True}, {"text": "Measured", "num": True},
                                                            {"text": "Payback", "num": True}, {"text": "Against its claim"}],
         "rows": rows}]
    if decisions:
        blocks.append({"type": "list", "title": "Decisions for the board", "items": decisions})
    return {"answer": answer, "blocks": blocks}
