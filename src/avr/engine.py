"""Gate, measure and ladder the value of an AI use-case portfolio; rank the pipeline; list the decisions.

The code proposes and the portfolio board decides. Three rules run through it:
- measured is not validated: a figure is "validated" only for months Finance signed off;
- capacity is not cash: hours freed by an efficiency benefit become cash only where Finance records
  a budget released, and the two are never added together;
- a KPI is counted once: if two use cases claim the same KPI series, neither gets its value and the
  portfolio shows it as unallocated.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date

from .io import FINANCIAL, STAGES


def rounded(value: float, limit: float, digits: int = 0, at_most: bool = False):
    """Round for display without turning a miss into a pass: against a minimum of 80, 79.6 is shown
    as 79, not 80. Set at_most for a limit that must not be exceeded (24.4 against 24 is shown as
    25). Equality within floating-point noise counts as equal."""
    shown = round(value, digits) if digits else round(value)
    if abs(value - limit) < 1e-9:
        return round(limit, digits) if digits else round(limit)
    step = 10 ** -digits if digits else 1
    if not at_most and value < limit <= shown:
        shown -= step
    elif at_most and value > limit >= shown:
        shown += step
    return round(shown, digits) if digits else shown


def ym(d: date) -> str:
    return f"{d.year}-{d.month:02d}"


def month_range(a: str, b: str) -> list[str]:
    y, m = int(a[:4]), int(a[5:])
    y2, m2 = int(b[:4]), int(b[5:])
    out = []
    while (y, m) <= (y2, m2):
        out.append(f"{y}-{m:02d}")
        m += 1
        if m == 13:
            y, m = y + 1, 1
    return out


def months_since(day: str, as_of: date) -> int:
    d = date.fromisoformat(day)
    n = (as_of.year - d.year) * 12 + as_of.month - d.month
    return n - (1 if as_of.day < d.day else 0)


def at_least(stage: str, floor: str) -> bool:
    return STAGES.index(stage) >= STAGES.index(floor)


def live(uc: dict) -> bool:
    return uc["stage"] in ("pilot", "scaled")


def tier(uc: dict) -> tuple[int, str]:
    t = uc.get("triage", {})
    if t.get("regulated_use"):
        return 1, "regulated use"
    if t.get("customer_facing") and t.get("autonomy") == "act":
        return 1, "customer-facing and acts without approval"
    if t.get("personal_data") or t.get("customer_facing") or t.get("autonomy") == "act":
        return 2, "personal data, customers or autonomy"
    return 3, "internal, no personal data, suggests only"


def _change(direction: str, base: float, value: float) -> float:
    return base - value if direction == "down" else value - base


def _monthly_rows(b: dict, months: dict, control: dict | None) -> list[dict]:
    """One row per measured month: the change net of the control group and, for financial benefits, its value."""
    rows = []
    for month in sorted(months):
        value, volume = months[month]
        gross = _change(b["direction"], b["baseline"]["value"], value)
        att = gross - (_change(b["direction"], b["control_baseline"], control[month][0]) if control is not None else 0.0)
        row = {"month": month, "kpi": value, "attributable_change": round(att, 4)}
        if b["type"] in FINANCIAL:
            row["value"] = att * volume * b["unit_value"]
            row["value_before_control"] = gross * volume * b["unit_value"]
        if b["type"] == "efficiency":
            row["hours"] = att * volume * b["minutes_per_unit"] / 60
        rows.append(row)
    return rows


def _target_progress(b: dict, latest: float) -> int | None:
    base = b["baseline"]["value"]
    span = _change(b["direction"], base, b["target"]) if b.get("target") is not None else 0
    return round(100 * _change(b["direction"], base, latest) / span) if span else None


def _realisation(run_rate: float, claim: float, rules: dict) -> int | None:
    """Run rate as a share of the claim, rounded so that it never crosses the threshold nearest to it."""
    if not claim:
        return None
    exact, on_track, at_risk = 100 * run_rate / claim, rules["on_track_min_pct"], rules["at_risk_min_pct"]
    return rounded(exact, on_track if exact > (on_track + at_risk) / 2 else at_risk)


def _status(b: dict, realisation: int | None, end: str, rules: dict) -> str:
    if b.get("full_run_rate_from") and end < b["full_run_rate_from"]:
        return "ramping"
    if realisation is None:
        return "no claim"
    if realisation >= rules["on_track_min_pct"]:
        return "on track"
    return "at risk" if realisation >= rules["at_risk_min_pct"] else "off track"


def measure(b: dict, uc: dict, series: dict, rules: dict, as_of: date) -> dict:
    """Attributable change and value for one benefit. No baseline means no measured value."""
    out: dict = {"months_measured": 0, "missing_months": [], "control_group": "control_baseline" in b}
    out["measurable"] = b.get("baseline") is not None and bool(uc.get("go_live"))
    if not out["measurable"]:
        return out
    end = ym(as_of)
    expected = month_range(uc["go_live"][:7], end)
    treated = {m: v for m, v in series.get((b["kpi_id"], "treated"), {}).items() if m in expected}
    out["missing_months"] = [m for m in expected if m not in treated]
    out["months_measured"] = len(treated)
    monthly = _monthly_rows(b, treated, series.get((b["kpi_id"], "control"), {}) if out["control_group"] else None)
    last = monthly[-rules["run_rate_months"]:]
    if not last:
        out["status"] = "no measurement yet"
        return out
    out["latest_kpi"] = round(sum(r["kpi"] for r in last) / len(last), 2)
    if b["type"] == "non_financial":
        out["target_progress_pct"] = _target_progress(b, out["latest_kpi"])
        out["status"] = "KPI only, not valued"
        return out
    out["run_rate_annual"] = round(12 * sum(r["value"] for r in last) / len(last))
    out["run_rate_before_control_annual"] = round(12 * sum(r["value_before_control"] for r in last) / len(last))
    out["measured_to_date"] = round(sum(r["value"] for r in monthly))
    if b["type"] == "efficiency":
        out["hours_freed_to_date"] = round(sum(r["hours"] for r in monthly))
    out["realisation_pct"] = _realisation(out["run_rate_annual"], b["annual_claim"], rules)
    out["status"] = _status(b, out["realisation_pct"], end, rules)
    out["_monthly"] = monthly
    return out


def validate_value(b: dict, m: dict, validations: list[dict]) -> dict:
    """What Finance recognises. Efficiency: cash only where a budget was released. Cost and revenue: the
    measured value of the months Finance signed off."""
    v: dict = {"validated_months": [], "cash_released_to_date": 0, "validated_value_to_date": 0, "validated_by": None}
    rows = {r["month"]: r for r in m.get("_monthly", [])}
    for val in (x for x in validations if x["benefit"] == b["id"]):
        v["validated_by"] = val["by"]
        for month in month_range(val["from"], val["to"]):
            if month not in rows:
                continue
            v["validated_months"].append(month)
            if b["type"] == "efficiency":
                v["cash_released_to_date"] += val["cash_per_month"] or 0
            else:
                v["validated_value_to_date"] += rows[month]["value"]
    v["cash_released_to_date"] = round(v["cash_released_to_date"])
    v["validated_value_to_date"] = round(v["validated_value_to_date"])
    if b["type"] == "efficiency" and m.get("measured_to_date") is not None:
        v["capacity_value_not_released_to_date"] = max(0, m["measured_to_date"] - v["cash_released_to_date"])
        hourly = b["unit_value"] * 60 / b["minutes_per_unit"]
        v["capacity_hours_not_released_to_date"] = max(0, round(m["hours_freed_to_date"] - v["cash_released_to_date"] / hourly))
    v["validated_months"] = sorted(set(v["validated_months"]))
    return v


def _finding(rules: dict, code: str, detail: str) -> dict:
    g = rules["gates"][code]
    return {"code": code, "severity": g["severity"], "text": f"{g['text']}: {detail}" if detail else g["text"]}


@dataclass
class Context:
    """What every use case is judged against: the inputs, the rules and the claims made across the portfolio."""
    series: dict
    validations: list[dict]
    rules: dict
    as_of: date
    pools: dict
    shared: dict  # KPI series claimed by more than one live use case
    pool_claims: dict
    unallocated: dict = field(default_factory=dict)

    def over_claimed(self, pool: str | None) -> bool:
        return pool in self.pool_claims and self.pool_claims[pool]["claims"] > self.pools[pool]["annual_value"]


def _shared_kpis(ucs: list[dict]) -> dict:
    users = defaultdict(list)
    for uc in filter(live, ucs):
        for b in uc["benefits"]:
            users[b["kpi_id"]].append(uc["id"])
    return {k: v for k, v in users.items() if len(set(v)) > 1}


def _pool_claims(ucs: list[dict]) -> dict:
    """Claims on each benefit pool by use cases that are approved or later."""
    claims: dict = {}
    for uc in ucs:
        for b in uc["benefits"]:
            if b.get("pool") and at_least(uc["stage"], "approved"):
                row = claims.setdefault(b["pool"], {"claims": 0, "use_cases": []})
                row["claims"] += b.get("annual_claim") or 0
                row["use_cases"].append(uc["id"])
    return claims


def _stage_gates(uc: dict, r: dict, rules: dict) -> list[dict]:
    """Ownership, risk sign-off, time in pilot and build overrun."""
    f = []
    if not uc.get("benefit_owner"):
        f.append(_finding(rules, "G1", ""))
    if live(uc) and r["tier"] == 1 and not uc.get("risk_signoff"):
        f.append(_finding(rules, "G3", f"tier 1, {r['tier_reason']}"))
    if uc["stage"] == "pilot" and r["months_in_stage"] > rules["pilot_max_months"]:
        f.append(_finding(rules, "G6", f"{r['months_in_stage']} months, limit {rules['pilot_max_months']}"))
    budget, actual, limit = r["costs"].get("build_budget"), r["costs"].get("build_actual", 0), rules["build_overrun_max_pct"]
    if budget and actual > budget * (1 + limit / 100):
        f.append(_finding(rules, "G7", f"{rounded(100 * (actual - budget) / budget, limit, at_most=True)}% over, limit {limit}%"))
    return f


def _claim_gates(b: dict, ctx: Context) -> list[dict]:
    """Baseline, unit value agreed with Finance, and pool claims."""
    f = []
    financial = b["type"] in FINANCIAL
    if b.get("baseline") is None:
        f.append(_finding(ctx.rules, "G2" if financial else "G2N", b["id"]))
    if financial and not b.get("unit_value_agreed_with_finance"):
        f.append(_finding(ctx.rules, "G5", b["id"]))
    if ctx.over_claimed(b.get("pool")):
        f.append(_finding(ctx.rules, "D2", f"{b['pool']} claims {ctx.pool_claims[b['pool']]['claims']:,}, "
                                           f"pool {ctx.pools[b['pool']]['annual_value']:,}"))
    return f


def _measurement_gates(b: dict, m: dict, rules: dict) -> list[dict]:
    """Missing months, no control group, and value below the claim."""
    f = []
    if m.get("missing_months"):
        f.append(_finding(rules, "G9", f"{b['id']} {', '.join(m['missing_months'])}"))
    if b["type"] in FINANCIAL and not m["control_group"]:
        f.append(_finding(rules, "G8", b["id"]))
    code = {"at risk": "V1", "off track": "V2"}.get(m.get("status", ""))
    if code:
        f.append(_finding(rules, code, f"{b['id']} at {m['realisation_pct']}% of its claim"))
    return f


def _leave_unallocated(uc: dict, b: dict, m: dict, ctx: Context) -> tuple[dict, dict]:
    """Two use cases claim this KPI: neither gets its value. Returns the changes to the row and the finding."""
    users = sorted(set(ctx.shared[b["kpi_id"]]))
    others = [u for u in users if u != uc["id"]]
    ctx.unallocated.setdefault(b["kpi_id"], {
        "kpi_id": b["kpi_id"], "use_cases": users, "run_rate_annual": m.get("run_rate_annual"),
        "hours_freed_to_date": m.get("hours_freed_to_date"), "measured_to_date": m.get("measured_to_date")})
    return ({"shared_with": others, "status": "shared KPI, not allocated", "realisation_pct": None},
            _finding(ctx.rules, "D1", f"{b['id']} with {', '.join(others)}"))


def _assess_benefit(uc: dict, b: dict, ctx: Context) -> tuple[dict, list[dict]]:
    row = {k: b.get(k) for k in ("id", "kpi_id", "kpi", "type", "direction", "target", "annual_claim",
                                 "unit_value", "full_run_rate_from", "pool")}
    row["baseline"] = b["baseline"]["value"] if b.get("baseline") else None
    row["baseline_source"] = b["baseline"]["source"] if b.get("baseline") else None
    f = _claim_gates(b, ctx) if at_least(uc["stage"], "approved") else []
    if not live(uc):
        return {**row, "measurable": b.get("baseline") is not None}, f
    m = measure(b, uc, ctx.series, ctx.rules, ctx.as_of)
    row.update({k: v for k, v in m.items() if not k.startswith("_")})
    if b["type"] in FINANCIAL:
        row.update(validate_value(b, m, ctx.validations))
    if m["measurable"] and b["kpi_id"] in ctx.shared:
        changes, finding = _leave_unallocated(uc, b, m, ctx)
        row.update(changes)
        f.append(finding)
    elif m["measurable"]:
        f += _measurement_gates(b, m, ctx.rules)
    return row, f


def _payback_gate(r: dict, rules: dict) -> list[dict]:
    """Does the measured value, and once scaled the validated value, pay back within the horizon?"""
    judged = [b for b in r["benefits"] if b["type"] in FINANCIAL and b.get("status") in ("on track", "at risk", "off track")]
    if not live(r) or not judged or any(b.get("status") == "ramping" for b in r["benefits"]):
        return []
    horizon = rules["payback_horizon_months"]
    measured, validated = r["value"].get("payback_months_measured"), r["value"].get("payback_months_validated")
    if measured is None:
        return [_finding(rules, "G10", f"measured value does not cover the run cost, horizon {horizon} months")]
    if measured > horizon:
        return [_finding(rules, "G10", f"{measured} months on measured value, horizon {horizon}")]
    if r["stage"] == "scaled" and validated is not None and validated > horizon:
        return [_finding(rules, "G10", f"{validated} months on validated value, horizon {horizon}")]
    return []


def _rag(findings: list[dict]) -> str:
    severities = {x["severity"] for x in findings}
    return "red" if "high" in severities else "amber" if "medium" in severities else "green"


def _assess_use_case(uc: dict, ctx: Context) -> dict:
    t, why = tier(uc)
    committed = at_least(uc["stage"], "approved")
    r = {"id": uc["id"], "name": uc["name"], "sponsor": uc["sponsor"], "benefit_owner": uc.get("benefit_owner"),
         "stage": uc["stage"], "stage_since": uc["stage_since"], "months_in_stage": months_since(uc["stage_since"], ctx.as_of),
         "go_live": uc.get("go_live"), "tier": t, "tier_reason": why, "risk_signoff": uc.get("risk_signoff"),
         "costs": dict(uc.get("costs", {})), "benefits": []}
    f = _stage_gates(uc, r, ctx.rules) if committed else []
    for b in uc["benefits"]:
        row, found = _assess_benefit(uc, b, ctx)
        r["benefits"].append(row)
        f += found
    if uc["stage"] == "scaled" and not any(b.get("validated_months") for b in r["benefits"]):
        f.append(_finding(ctx.rules, "G4", ""))
    _value_summary(r, ctx.rules["payback_horizon_months"])
    r["findings"] = f + _payback_gate(r, ctx.rules)
    r["rag"] = _rag(r["findings"]) if committed else "pipeline"
    return r


def _assess_pools(ctx: Context) -> tuple[list[dict], list[dict]]:
    rows, decisions = [], []
    for pid, p in ctx.pools.items():
        pc = ctx.pool_claims.get(pid, {"claims": 0, "use_cases": []})
        rows.append({"id": pid, "name": p["name"], "annual_value": p["annual_value"], "claims": pc["claims"],
                     "use_cases": pc["use_cases"], "over_claimed_by": max(0, pc["claims"] - p["annual_value"])})
        if ctx.over_claimed(pid):
            decisions.append({"item": pid, "kind": "pool", "use_cases": pc["use_cases"],
                              "reason": f"claims of {pc['claims']:,} on a pool worth {p['annual_value']:,} a year",
                              "options": list(ctx.rules["options"]["pool"])})
    return rows, decisions


def _pipeline_decision(ranking: dict, rules: dict) -> list[dict]:
    if not ranking["ranked"]:
        return []
    return [{"item": "PIPELINE", "kind": "pipeline", "use_cases": [x["id"] for x in ranking["ranked"] if x["above_cut_line"]],
             "reason": f"capacity of {ranking['capacity_weeks']} team-weeks next quarter",
             "options": list(rules["options"]["pipeline"])}]


def assess(portfolio: dict, series: dict, validations: list[dict], rules: dict, as_of: date) -> dict:
    ucs = [u for u in portfolio["use_cases"] if u["stage"] != "retired"]
    ctx = Context(series, validations, rules, as_of, pools={p["id"]: p for p in portfolio.get("pools", [])},
                  shared=_shared_kpis(ucs), pool_claims=_pool_claims(ucs))
    rows = [_assess_use_case(uc, ctx) for uc in ucs]
    pools, pool_decisions = _assess_pools(ctx)
    ranking = rank_pipeline(rows, portfolio, rules)
    decisions = [d for r in rows for d in _decisions(r, rules)] + pool_decisions + _pipeline_decision(ranking, rules)
    return {"organisation": portfolio["organisation"], "currency": portfolio.get("currency", "EUR"),
            "as_of": as_of.isoformat(), "rules_version": rules["version"],
            "thresholds": {k: rules[k] for k in ("on_track_min_pct", "at_risk_min_pct", "run_rate_months",
                                                 "pilot_max_months", "build_overrun_max_pct")},
            "portfolio": _portfolio(rows, ctx.unallocated, decisions, pools),
            "decisions_for_board": decisions, "use_cases": rows, "pools": pools,
            "unallocated_shared_kpis": list(ctx.unallocated.values()), "pipeline": ranking}


def _total(rows: list[dict], key: str) -> float:
    return sum(b.get(key) or 0 for b in rows)


def _payback(build: float, net_per_month: float, horizon: int) -> int | None:
    return rounded(build / net_per_month, horizon, at_most=True) if net_per_month > 0 else None


def _value_summary(r: dict, horizon: int) -> None:
    fin = [b for b in r["benefits"] if b["type"] in FINANCIAL]
    counted = [b for b in fin if not b.get("shared_with")]
    rates = [b["run_rate_annual"] for b in counted if b.get("run_rate_annual") is not None]
    v = r["value"] = {
        "claimed_annual": _total(fin, "annual_claim"),
        "measured_run_rate_annual": sum(rates) if rates else None,
        "measured_to_date": _total(counted, "measured_to_date"),
        "cash_released_to_date": _total(counted, "cash_released_to_date"),
        "validated_value_to_date": _total(counted, "validated_value_to_date"),
        "capacity_hours_freed_to_date": _total([b for b in counted if b["type"] == "efficiency"], "hours_freed_to_date"),
        "capacity_value_not_released_to_date": _total(counted, "capacity_value_not_released_to_date"),
        "capacity_hours_not_released_to_date": _total(counted, "capacity_hours_not_released_to_date"),
    }
    build, run = r["costs"].get("build_actual"), r["costs"].get("run_per_month", 0)
    if not rates or not build:
        return
    net = v["measured_run_rate_annual"] / 12 - run
    v["net_per_month_measured"] = round(net)
    v["payback_months_measured"] = _payback(build, net, horizon)
    months = {m for b in counted for m in b.get("validated_months", [])}
    if months:
        per_month = (v["cash_released_to_date"] + v["validated_value_to_date"]) / len(months)
        v["validated_per_month"] = round(per_month)
        v["payback_months_validated"] = _payback(build, per_month - run, horizon)


def _decisions(r: dict, rules: dict) -> list[dict]:
    if r["rag"] != "red":
        return []
    codes = {x["code"] for x in r["findings"] if x["severity"] == "high"}
    o = rules["options"]
    if "G3" in codes:
        kind = "risk_signoff"
    elif "G1" in codes:
        kind = "owner"
    elif "G2" in codes:
        kind = "baseline"
    elif r["stage"] == "pilot":
        kind = "pilot"
    else:
        kind = "off_track"
    options = list(o[kind])
    if kind == "off_track":
        options[-1] = f"{options[-1]} of {r['costs'].get('run_per_month', 0):,} a month"
    return [{"item": r["id"], "kind": kind, "name": r["name"], "stage": r["stage"], "tier": r["tier"],
             "high_findings": sorted(codes), "options": options}]


def rank_pipeline(ucs: list[dict], portfolio: dict, rules: dict) -> dict:
    src = {u["id"]: u for u in portfolio["use_cases"]}
    ranked, not_ready = [], []
    for r in ucs:
        if r["rag"] != "pipeline":
            continue
        u = src[r["id"]]
        claim = sum(b.get("annual_claim") or 0 for b in u["benefits"] if b["type"] in FINANCIAL)
        missing = [k for k, ok in (("benefit owner", r["benefit_owner"]), ("effort", u.get("effort_weeks")),
                                   ("confidence", u.get("confidence")), ("claim", claim)) if not ok]
        if missing:
            not_ready.append({"id": r["id"], "name": r["name"], "missing": missing})
            continue
        ranked.append({"id": r["id"], "name": r["name"], "claim_annual": claim, "confidence": u["confidence"],
                       "effort_weeks": u["effort_weeks"], "tier": r["tier"],
                       "score": round(claim * u["confidence"] / u["effort_weeks"]),
                       "baseline_ready": all(b.get("baseline") for b in u["benefits"])})
    ranked.sort(key=lambda x: (-x["score"], x["id"]))
    cap, used, open_ = rules["capacity_weeks_next_quarter"], 0, True
    for x in ranked:
        if open_ and used + x["effort_weeks"] <= cap:
            used += x["effort_weeks"]
            x["above_cut_line"] = True
        else:
            open_ = False
            x["above_cut_line"] = False
    return {"capacity_weeks": cap, "weeks_used": used, "ranked": ranked, "not_ready": not_ready}


def _by_type(benefits: list[dict], amount) -> dict:
    out = dict.fromkeys(FINANCIAL, 0)
    for b in benefits:
        if b["type"] in FINANCIAL:
            out[b["type"]] += amount(b)
    return out


def _shortfall(b: dict) -> float:
    """Claimed value a benefit is not delivering, once it is judged at risk or off track."""
    if b.get("status") not in ("at risk", "off track"):
        return 0
    return max(0, (b.get("annual_claim") or 0) - (b.get("run_rate_annual") or 0))


def _portfolio(ucs: list[dict], unallocated: dict, decisions: list[dict], pools: list[dict]) -> dict:
    committed = [u for u in ucs if u["rag"] != "pipeline"]
    live_ucs = [u for u in committed if live(u)]
    benefits = [b for u in live_ucs for b in u["benefits"]]
    findings = [x["severity"] for u in ucs for x in u["findings"]]
    colours = [u["rag"] for u in ucs]
    at_risk = _by_type(benefits, _shortfall)
    over = sum(p["over_claimed_by"] for p in pools)

    def value(key: str, rows: list[dict] = live_ucs) -> float:
        return _total([u["value"] for u in rows], key)

    def cost(key: str, rows: list[dict] = committed) -> float:
        return sum(u["costs"].get(key, 0) for u in rows)

    return {
        "use_cases": len(ucs), "live": len(live_ucs), "approved_not_live": len(committed) - len(live_ucs),
        "by_rag": {k: colours.count(k) for k in ("red", "amber", "green", "pipeline")},
        "findings": {k: findings.count(k) for k in ("high", "medium", "low")}, "decisions": len(decisions),
        "value": {
            "claimed_annual_gross": value("claimed_annual", committed),
            "pool_overclaim_excluded_annual": over,
            "claimed_annual": value("claimed_annual", committed) - over,
            "measured_run_rate_annual": value("measured_run_rate_annual"),
            "measured_run_rate_by_type_annual": _by_type(
                benefits, lambda b: 0 if b.get("shared_with") else b.get("run_rate_annual") or 0),
            "measured_to_date": value("measured_to_date"),
            "cash_released_to_date": value("cash_released_to_date"),
            "validated_cost_and_revenue_to_date": value("validated_value_to_date"),
            "validated_total_to_date": value("cash_released_to_date") + value("validated_value_to_date"),
            "capacity_hours_freed_to_date": value("capacity_hours_freed_to_date"),
            "capacity_hours_not_released_to_date": value("capacity_hours_not_released_to_date"),
            "capacity_value_not_released_to_date": value("capacity_value_not_released_to_date"),
            "unallocated_shared_run_rate_annual": sum(x["run_rate_annual"] or 0 for x in unallocated.values()),
            "value_at_risk_annual": sum(at_risk.values()),
            "value_at_risk_by_type_annual": at_risk,
        },
        "costs": {"build_budget": cost("build_budget"), "build_actual": cost("build_actual"),
                  "run_per_month": cost("run_per_month", live_ucs)},
    }
