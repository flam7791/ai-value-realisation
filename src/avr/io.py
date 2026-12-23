"""Load the rules and the three inputs (portfolio, measurements, validations) and validate them."""
from __future__ import annotations

import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "config" / "rules.json"

STAGES = ("idea", "assessed", "approved", "pilot", "scaled", "retired")
TYPES = ("efficiency", "cost", "revenue", "non_financial")
FINANCIAL = ("efficiency", "cost", "revenue")
DIRECTIONS = ("down", "up")
AUTONOMY = ("suggest", "act-with-approval", "act")
MONTH = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
DATE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])$")


class InputError(ValueError):
    pass


def load_json(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def load_rules(path=CONFIG):
    return load_json(path)


def _num(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _check_benefit(b: dict, pools: set) -> list[str]:
    bid, base = b["id"], b.get("baseline")
    if b.get("type") not in TYPES:
        return [f"{bid}: type must be one of {', '.join(TYPES)}"]
    out = []
    if b.get("direction") not in DIRECTIONS:
        out.append(f"{bid}: direction must be up or down")
    if b.get("pool") and b["pool"] not in pools:
        out.append(f"{bid}: pool is not defined in pools")
    if base is not None and (not isinstance(base, dict) or not _num(base.get("value")) or not base.get("source")):
        out.append(f"{bid}: baseline needs a numeric value and a source, or null")
    if b["type"] in FINANCIAL:
        out += _check_financial(b)
    if b["type"] == "efficiency" and base is not None and not _num(b.get("minutes_per_unit")):
        out.append(f"{bid}: an efficiency benefit needs minutes_per_unit")
    if "control_baseline" in b and not _num(b["control_baseline"]):
        out.append(f"{bid}: control_baseline must be a number")
    return out


def _check_financial(b: dict) -> list[str]:
    out = []
    if not _num(b.get("annual_claim")) or b["annual_claim"] < 0:
        out.append(f"{b['id']}: a financial benefit needs annual_claim")
    if b.get("baseline") is not None and not _num(b.get("unit_value")):
        out.append(f"{b['id']}: a measured financial benefit needs unit_value")
    if b.get("full_run_rate_from") and not MONTH.match(str(b["full_run_rate_from"])):
        out.append(f"{b['id']}: full_run_rate_from must be a month YYYY-MM")
    return out


def _check_fields(uc: dict) -> list[str]:
    """Dates, autonomy and costs of one use case."""
    u, out = uc["id"], []
    for f in ("stage_since", "go_live", "risk_signoff"):
        if uc.get(f) and not DATE.match(str(uc[f])):
            out.append(f"{u}: {f} must be a date YYYY-MM-DD")
    if uc["stage"] in ("pilot", "scaled", "retired") and not uc.get("go_live"):
        out.append(f"{u}: a live use case needs go_live")
    autonomy = uc.get("triage", {}).get("autonomy")
    if autonomy and autonomy not in AUTONOMY:
        out.append(f"{u}: triage autonomy must be one of {', '.join(AUTONOMY)}")
    costs = uc.get("costs", {})
    for f in ("build_budget", "build_actual", "run_per_month"):
        if not _num(costs.get(f, 0)) or costs.get(f, 0) < 0:
            out.append(f"{u}: costs {f} must be a number of zero or more")
    if not uc.get("benefits"):
        out.append(f"{u}: a use case needs at least one benefit")
    return out


def _check_use_case(n: int, uc: dict, pools: set, seen_ucs: set, seen_benefits: set) -> list[str]:
    missing = [f for f in ("id", "name", "sponsor", "stage", "stage_since") if not uc.get(f)]
    if missing:
        return [f"use case {n}: missing {', '.join(missing)}"]
    u, out = uc["id"], []
    if u in seen_ucs:
        out.append(f"use case {n}: duplicate id")
    seen_ucs.add(u)
    if uc["stage"] not in STAGES:
        return [*out, f"{u}: stage must be one of {', '.join(STAGES)}"]
    out += _check_fields(uc)
    for b in uc.get("benefits", []):
        if not b.get("id") or not b.get("kpi_id"):
            out.append(f"{u}: a benefit needs an id and a kpi_id")
            continue
        if b["id"] in seen_benefits:
            out.append(f"{u}: duplicate benefit id {b['id']}")
        seen_benefits.add(b["id"])
        out += _check_benefit(b, pools)
    return out


def validate_portfolio(p: dict) -> list[str]:
    """Problems that stop the run. Messages name the use case, benefit and field; never quote free text."""
    ucs = p.get("use_cases")
    if not isinstance(ucs, list) or not ucs:
        return ["portfolio has no use cases"]
    out = ["a pool needs an id and a numeric annual_value"
           for x in p.get("pools", []) if not x.get("id") or not _num(x.get("annual_value"))]
    pools = {x.get("id") for x in p.get("pools", [])}
    seen_ucs: set = set()
    seen_benefits: set = set()
    for n, uc in enumerate(ucs, 1):
        out += _check_use_case(n, uc, pools, seen_ucs, seen_benefits)
    return out


def load_measurements(path) -> dict:
    """{(kpi_id, group): {month: (value, volume)}}."""
    series: dict = {}
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        need = {"month", "kpi_id", "group", "value", "volume"}
        if not need <= set(reader.fieldnames or []):
            raise InputError("measurements file needs columns month, kpi_id, group, value, volume")
        for n, r in enumerate(reader, 2):
            if not MONTH.match(r["month"].strip()) or r["group"].strip() not in ("treated", "control"):
                raise InputError(f"measurements line {n}: month must be YYYY-MM and group treated or control")
            try:
                v, vol = float(r["value"]), float(r["volume"] or 1)
            except ValueError:
                raise InputError(f"measurements line {n}: value and volume must be numbers") from None
            key = (r["kpi_id"].strip(), r["group"].strip())
            if r["month"] in series.setdefault(key, {}):
                raise InputError(f"measurements line {n}: duplicate month for this KPI and group")
            series[key][r["month"].strip()] = (v, vol)
    return series


def load_validations(path) -> list[dict]:
    out = []
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        need = {"benefit", "month_from", "month_to", "validated_by", "cash_released_per_month"}
        if not need <= set(reader.fieldnames or []):
            raise InputError("validations file needs columns benefit, month_from, month_to, validated_by, cash_released_per_month")
        for n, r in enumerate(reader, 2):
            if not (MONTH.match(r["month_from"].strip()) and MONTH.match(r["month_to"].strip())):
                raise InputError(f"validations line {n}: months must be YYYY-MM")
            cash = (r["cash_released_per_month"] or "").strip()
            try:
                cash_v = float(cash) if cash else None
            except ValueError:
                raise InputError(f"validations line {n}: cash_released_per_month must be a number or empty") from None
            out.append({"benefit": r["benefit"].strip(), "from": r["month_from"].strip(), "to": r["month_to"].strip(),
                        "by": r["validated_by"].strip(), "cash_per_month": cash_v})
    return out


def check_control_coverage(p: dict, series: dict) -> list[str]:
    """A benefit with a control group needs a control measurement for every treated month."""
    out = []
    for uc in p["use_cases"]:
        for b in uc.get("benefits", []):
            if "control_baseline" not in b:
                continue
            treated = series.get((b["kpi_id"], "treated"), {})
            control = series.get((b["kpi_id"], "control"), {})
            gaps = sorted(m for m in treated if m not in control)
            if gaps:
                out.append(f"{b['id']}: control measurement missing for {', '.join(gaps)}")
    return out
