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


def validate_portfolio(p: dict) -> list[str]:
    """Problems that stop the run. Messages name the use case, benefit and field; never quote free text."""
    out: list[str] = []
    ucs = p.get("use_cases")
    if not isinstance(ucs, list) or not ucs:
        return ["portfolio has no use cases"]
    pools = {x.get("id") for x in p.get("pools", [])}
    for x in p.get("pools", []):
        if not x.get("id") or not _num(x.get("annual_value")):
            out.append("a pool needs an id and a numeric annual_value")
    seen_uc, seen_b = set(), set()
    for i, uc in enumerate(ucs, 1):
        missing = [f for f in ("id", "name", "sponsor", "stage", "stage_since") if not uc.get(f)]
        if missing:
            out.append(f"use case {i}: missing {', '.join(missing)}")
            continue
        u = uc["id"]
        if u in seen_uc:
            out.append(f"use case {i}: duplicate id")
        seen_uc.add(u)
        if uc["stage"] not in STAGES:
            out.append(f"{u}: stage must be one of {', '.join(STAGES)}")
            continue
        for f in ("stage_since", "go_live", "risk_signoff"):
            if uc.get(f) and not DATE.match(str(uc[f])):
                out.append(f"{u}: {f} must be a date YYYY-MM-DD")
        if STAGES.index(uc["stage"]) >= STAGES.index("pilot") and not uc.get("go_live"):
            out.append(f"{u}: a live use case needs go_live")
        t = uc.get("triage", {})
        if t.get("autonomy") and t["autonomy"] not in AUTONOMY:
            out.append(f"{u}: triage autonomy must be one of {', '.join(AUTONOMY)}")
        c = uc.get("costs", {})
        for f in ("build_budget", "build_actual", "run_per_month"):
            if not _num(c.get(f, 0)) or c.get(f, 0) < 0:
                out.append(f"{u}: costs {f} must be a number of zero or more")
        if not uc.get("benefits"):
            out.append(f"{u}: a use case needs at least one benefit")
        for b in uc.get("benefits", []):
            bid = b.get("id")
            if not bid or not b.get("kpi_id"):
                out.append(f"{u}: a benefit needs an id and a kpi_id")
                continue
            if bid in seen_b:
                out.append(f"{u}: duplicate benefit id {bid}")
            seen_b.add(bid)
            if b.get("type") not in TYPES:
                out.append(f"{bid}: type must be one of {', '.join(TYPES)}")
                continue
            if b.get("direction") not in DIRECTIONS:
                out.append(f"{bid}: direction must be up or down")
            if b.get("pool") and b["pool"] not in pools:
                out.append(f"{bid}: pool is not defined in pools")
            base = b.get("baseline")
            if base is not None and (not isinstance(base, dict) or not _num(base.get("value")) or not base.get("source")):
                out.append(f"{bid}: baseline needs a numeric value and a source, or null")
            if b["type"] in FINANCIAL:
                if not _num(b.get("annual_claim")) or b["annual_claim"] < 0:
                    out.append(f"{bid}: a financial benefit needs annual_claim")
                if base is not None and not _num(b.get("unit_value")):
                    out.append(f"{bid}: a measured financial benefit needs unit_value")
                if b.get("full_run_rate_from") and not MONTH.match(str(b["full_run_rate_from"])):
                    out.append(f"{bid}: full_run_rate_from must be a month YYYY-MM")
            if b["type"] == "efficiency" and base is not None and not _num(b.get("minutes_per_unit")):
                out.append(f"{bid}: an efficiency benefit needs minutes_per_unit")
            if "control_baseline" in b and not _num(b["control_baseline"]):
                out.append(f"{bid}: control_baseline must be a number")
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
