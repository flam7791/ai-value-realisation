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


def measure(b: dict, uc: dict, series: dict, rules: dict, as_of: date) -> dict:
    """Attributable change and value for one benefit. No baseline means no measured value."""
    out = {"months_measured": 0, "missing_months": [], "control_group": "control_baseline" in b}
    if b.get("baseline") is None or not uc.get("go_live"):
        out["measurable"] = False
        return out
    out["measurable"] = True
    base = b["baseline"]["value"]
    end = ym(as_of)
    expected = month_range(uc["go_live"][:7], end)
    treated = {m: v for m, v in series.get((b["kpi_id"], "treated"), {}).items() if m in expected}
    control = series.get((b["kpi_id"], "control"), {})
    out["missing_months"] = [m for m in expected if m not in treated]
    months = sorted(treated)
    out["months_measured"] = len(months)
    monthly = []
    for m in months:
        value, volume = treated[m]
        gross = _change(b["direction"], base, value)
        ctrl = _change(b["direction"], b["control_baseline"], control[m][0]) if out["control_group"] else 0.0
        att = gross - ctrl
        row = {"month": m, "kpi": value, "attributable_change": round(att, 4)}
        if b["type"] in FINANCIAL:
            row["value"] = att * volume * b["unit_value"]
            row["value_before_control"] = gross * volume * b["unit_value"]
        if b["type"] == "efficiency":
            row["hours"] = att * volume * b["minutes_per_unit"] / 60
        monthly.append(row)
    n = rules["run_rate_months"]
    last = monthly[-n:]
    if not last:
        out["status"] = "no measurement yet"
        return out
    out["latest_kpi"] = round(sum(r["kpi"] for r in last) / len(last), 2)
    if b["type"] == "non_financial":
        span = _change(b["direction"], base, b["target"]) if b.get("target") is not None else 0
        got = _change(b["direction"], base, out["latest_kpi"])
        out["target_progress_pct"] = round(100 * got / span) if span else None
        out["status"] = "KPI only, not valued"
        return out
    out["run_rate_annual"] = round(12 * sum(r["value"] for r in last) / len(last))
    out["run_rate_before_control_annual"] = round(12 * sum(r["value_before_control"] for r in last) / len(last))
    out["measured_to_date"] = round(sum(r["value"] for r in monthly))
    if b["type"] == "efficiency":
        out["hours_freed_to_date"] = round(sum(r["hours"] for r in monthly))
    claim = b["annual_claim"]
    exact = 100 * out["run_rate_annual"] / claim if claim else None
    out["realisation_pct"] = None if exact is None else rounded(
        exact, rules["on_track_min_pct"] if exact > (rules["on_track_min_pct"] + rules["at_risk_min_pct"]) / 2
        else rules["at_risk_min_pct"])
    frf = b.get("full_run_rate_from")
    if frf and end < frf:
        out["status"] = "ramping"
    elif out["realisation_pct"] is None:
        out["status"] = "no claim"
    elif out["realisation_pct"] >= rules["on_track_min_pct"]:
        out["status"] = "on track"
    elif out["realisation_pct"] >= rules["at_risk_min_pct"]:
        out["status"] = "at risk"
    else:
        out["status"] = "off track"
    out["_monthly"] = monthly
    return out


def validate_value(b: dict, m: dict, validations: list[dict]) -> dict:
    """What Finance recognises. Efficiency: cash only where a budget was released. Cost and revenue: the
    measured value of the months Finance signed off."""
    v = {"validated_months": [], "cash_released_to_date": 0, "validated_value_to_date": 0, "validated_by": None}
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


def assess(portfolio: dict, series: dict, validations: list[dict], rules: dict, as_of: date) -> dict:
    ucs = [u for u in portfolio["use_cases"] if u["stage"] != "retired"]
    pools = {p["id"]: p for p in portfolio.get("pools", [])}

    # KPI series claimed by more than one live use case.
    kpi_users = defaultdict(list)
    for uc in ucs:
        if live(uc):
            for b in uc["benefits"]:
                kpi_users[b["kpi_id"]].append(uc["id"])
    shared = {k: v for k, v in kpi_users.items() if len(set(v)) > 1}

    # Claims per pool (approved and later).
    pool_claims = defaultdict(lambda: {"claims": 0, "use_cases": []})
    for uc in ucs:
        if at_least(uc["stage"], "approved"):
            for b in uc["benefits"]:
                if b.get("pool"):
                    pool_claims[b["pool"]]["claims"] += b.get("annual_claim") or 0
                    pool_claims[b["pool"]]["use_cases"].append(uc["id"])
    over_pools = {pid for pid, c in pool_claims.items() if c["claims"] > pools[pid]["annual_value"]}

    out_ucs, decisions = [], []
    unallocated = {}
    for uc in ucs:
        t, why = tier(uc)
        stage = uc["stage"]
        f: list[dict] = []
        r = {"id": uc["id"], "name": uc["name"], "sponsor": uc["sponsor"], "benefit_owner": uc.get("benefit_owner"),
             "stage": stage, "stage_since": uc["stage_since"], "months_in_stage": months_since(uc["stage_since"], as_of),
             "go_live": uc.get("go_live"), "tier": t, "tier_reason": why, "risk_signoff": uc.get("risk_signoff"),
             "costs": dict(uc.get("costs", {})), "benefits": []}
        pipeline = not at_least(stage, "approved")
        if not pipeline:
            if not uc.get("benefit_owner"):
                f.append(_finding(rules, "G1", ""))
            if live(uc) and t == 1 and not uc.get("risk_signoff"):
                f.append(_finding(rules, "G3", f"tier {t}, {why}"))
            if stage == "pilot" and r["months_in_stage"] > rules["pilot_max_months"]:
                f.append(_finding(rules, "G6", f"{r['months_in_stage']} months, limit {rules['pilot_max_months']}"))
            c = r["costs"]
            if c.get("build_budget") and c.get("build_actual", 0) > c["build_budget"] * (1 + rules["build_overrun_max_pct"] / 100):
                pct = rounded(100 * (c["build_actual"] - c["build_budget"]) / c["build_budget"], rules["build_overrun_max_pct"], at_most=True)
                f.append(_finding(rules, "G7", f"{pct}% over, limit {rules['build_overrun_max_pct']}%"))
        any_validated = False
        for b in uc["benefits"]:
            br = {k: b.get(k) for k in ("id", "kpi_id", "kpi", "type", "direction", "target", "annual_claim",
                                        "unit_value", "full_run_rate_from", "pool")}
            br["baseline"] = b["baseline"]["value"] if b.get("baseline") else None
            br["baseline_source"] = b["baseline"]["source"] if b.get("baseline") else None
            m = measure(b, uc, series, rules, as_of) if live(uc) else {"measurable": b.get("baseline") is not None}
            v = validate_value(b, m, validations) if b["type"] in FINANCIAL and live(uc) else None
            br.update({k: val for k, val in m.items() if not k.startswith("_")})
            if v:
                br.update(v)
                if v["validated_months"]:
                    any_validated = True
            if not pipeline:
                if b.get("baseline") is None:
                    f.append(_finding(rules, "G2" if b["type"] in FINANCIAL else "G2N", b["id"]))
                if b["type"] in FINANCIAL and not b.get("unit_value_agreed_with_finance"):
                    f.append(_finding(rules, "G5", b["id"]))
                if b.get("pool") in over_pools:
                    pc = pool_claims[b["pool"]]
                    f.append(_finding(rules, "D2", f"{b['pool']} claims {pc['claims']:,}, pool {pools[b['pool']]['annual_value']:,}"))
            if live(uc) and m.get("measurable"):
                if b["kpi_id"] in shared:
                    others = sorted(set(shared[b["kpi_id"]]) - {uc["id"]})
                    br["shared_with"] = others
                    br["status"] = "shared KPI, not allocated"
                    br["realisation_pct"] = None
                    f.append(_finding(rules, "D1", f"{b['id']} with {', '.join(others)}"))
                    unallocated.setdefault(b["kpi_id"], {"kpi_id": b["kpi_id"], "use_cases": sorted(set(shared[b["kpi_id"]])),
                                                         "run_rate_annual": m.get("run_rate_annual"),
                                                         "hours_freed_to_date": m.get("hours_freed_to_date"),
                                                         "measured_to_date": m.get("measured_to_date")})
                else:
                    if m.get("missing_months"):
                        f.append(_finding(rules, "G9", f"{b['id']} {', '.join(m['missing_months'])}"))
                    if b["type"] in FINANCIAL and not m["control_group"]:
                        f.append(_finding(rules, "G8", b["id"]))
                    if m.get("status") == "at risk":
                        f.append(_finding(rules, "V1", f"{b['id']} at {m['realisation_pct']}% of its claim"))
                    elif m.get("status") == "off track":
                        f.append(_finding(rules, "V2", f"{b['id']} at {m['realisation_pct']}% of its claim"))
            r["benefits"].append(br)
        if stage == "scaled" and not any_validated:
            f.append(_finding(rules, "G4", ""))
        _value_summary(r, rules["payback_horizon_months"])
        judged = [b for b in r["benefits"] if b["type"] in FINANCIAL and b.get("status") in ("on track", "at risk", "off track")]
        if live(uc) and judged and not any(b.get("status") == "ramping" for b in r["benefits"]):
            pb, horizon = r["value"].get("payback_months_measured"), rules["payback_horizon_months"]
            pv = r["value"].get("payback_months_validated")
            if pb is None or pb > horizon:
                f.append(_finding(rules, "G10", f"{pb} months on measured value, horizon {horizon}" if pb else
                                  f"measured value does not cover the run cost, horizon {horizon} months"))
            elif stage == "scaled" and pv is not None and pv > horizon:
                f.append(_finding(rules, "G10", f"{pv} months on validated value, horizon {horizon}"))
        r["findings"] = f
        r["rag"] = "pipeline" if pipeline else ("red" if any(x["severity"] == "high" for x in f)
                                               else "amber" if any(x["severity"] == "medium" for x in f) else "green")
        decisions += _decisions(r, rules)
        out_ucs.append(r)

    pool_out = []
    for pid, p in pools.items():
        pc = pool_claims.get(pid, {"claims": 0, "use_cases": []})
        pool_out.append({"id": pid, "name": p["name"], "annual_value": p["annual_value"], "claims": pc["claims"],
                         "use_cases": pc["use_cases"], "over_claimed_by": max(0, pc["claims"] - p["annual_value"])})
        if pid in over_pools:
            decisions.append({"item": pid, "kind": "pool", "use_cases": pc["use_cases"],
                              "reason": f"claims of {pc['claims']:,} on a pool worth {p['annual_value']:,} a year",
                              "options": list(rules["options"]["pool"])})

    ranking = rank_pipeline(out_ucs, portfolio, rules)
    if ranking["ranked"]:
        decisions.append({"item": "PIPELINE", "kind": "pipeline",
                          "use_cases": [x["id"] for x in ranking["ranked"] if x["above_cut_line"]],
                          "reason": f"capacity of {ranking['capacity_weeks']} team-weeks next quarter",
                          "options": list(rules["options"]["pipeline"])})

    return {"organisation": portfolio["organisation"], "currency": portfolio.get("currency", "EUR"),
            "as_of": as_of.isoformat(), "rules_version": rules["version"],
            "thresholds": {k: rules[k] for k in ("on_track_min_pct", "at_risk_min_pct", "run_rate_months",
                                                 "pilot_max_months", "build_overrun_max_pct")},
            "portfolio": _portfolio(out_ucs, unallocated, decisions, pool_out),
            "decisions_for_board": decisions, "use_cases": out_ucs, "pools": pool_out,
            "unallocated_shared_kpis": list(unallocated.values()), "pipeline": ranking}


def _value_summary(r: dict, horizon: int) -> None:
    fin = [b for b in r["benefits"] if b["type"] in FINANCIAL]
    counted = [b for b in fin if not b.get("shared_with")]
    r["value"] = {
        "claimed_annual": sum(b.get("annual_claim") or 0 for b in fin),
        "measured_run_rate_annual": (sum(b["run_rate_annual"] for b in counted if b.get("run_rate_annual") is not None)
                                     if any(b.get("run_rate_annual") is not None for b in counted) else None),
        "measured_to_date": sum(b.get("measured_to_date") or 0 for b in counted),
        "cash_released_to_date": sum(b.get("cash_released_to_date") or 0 for b in counted),
        "validated_value_to_date": sum(b.get("validated_value_to_date") or 0 for b in counted),
        "capacity_hours_freed_to_date": sum(b.get("hours_freed_to_date") or 0 for b in counted if b["type"] == "efficiency"),
        "capacity_value_not_released_to_date": sum(b.get("capacity_value_not_released_to_date") or 0 for b in counted),
        "capacity_hours_not_released_to_date": sum(b.get("capacity_hours_not_released_to_date") or 0 for b in counted),
    }
    c = r["costs"]
    rr = r["value"]["measured_run_rate_annual"]
    if rr is not None and c.get("build_actual"):
        net = rr / 12 - c.get("run_per_month", 0)
        r["value"]["net_per_month_measured"] = round(net)
        r["value"]["payback_months_measured"] = rounded(c["build_actual"] / net, horizon, at_most=True) if net > 0 else None
        months = {m for b in counted for m in b.get("validated_months", [])}
        if months:
            per_month = (r["value"]["cash_released_to_date"] + r["value"]["validated_value_to_date"]) / len(months)
            net_v = per_month - c.get("run_per_month", 0)
            r["value"]["validated_per_month"] = round(per_month)
            r["value"]["payback_months_validated"] = rounded(c["build_actual"] / net_v, horizon, at_most=True) if net_v > 0 else None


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


def _portfolio(ucs: list[dict], unallocated: dict, decisions: list[dict], pools: list[dict]) -> dict:
    committed = [u for u in ucs if u["rag"] != "pipeline"]
    live_ucs = [u for u in committed if u["stage"] in ("pilot", "scaled")]
    s = lambda key, rows: sum(u["value"].get(key) or 0 for u in rows)  # noqa: E731
    at_risk, at_risk_by_type = 0, {t: 0 for t in FINANCIAL}
    for u in live_ucs:
        for b in u["benefits"]:
            if b.get("status") in ("at risk", "off track"):
                gap = max(0, (b.get("annual_claim") or 0) - (b.get("run_rate_annual") or 0))
                at_risk += gap
                at_risk_by_type[b["type"]] += gap
    rag = {k: sum(1 for u in ucs if u["rag"] == k) for k in ("red", "amber", "green", "pipeline")}
    sev = {k: sum(1 for u in ucs for x in u["findings"] if x["severity"] == k) for k in ("high", "medium", "low")}
    by_type = {t: 0 for t in FINANCIAL}
    for u in live_ucs:
        for b in u["benefits"]:
            if b["type"] in FINANCIAL and not b.get("shared_with"):
                by_type[b["type"]] += b.get("run_rate_annual") or 0
    over = sum(p["over_claimed_by"] for p in pools)
    return {
        "use_cases": len(ucs), "live": len(live_ucs), "approved_not_live": len(committed) - len(live_ucs),
        "by_rag": rag, "findings": sev, "decisions": len(decisions),
        "value": {
            "claimed_annual_gross": s("claimed_annual", committed),
            "pool_overclaim_excluded_annual": over,
            "claimed_annual": s("claimed_annual", committed) - over,
            "measured_run_rate_annual": s("measured_run_rate_annual", live_ucs),
            "measured_run_rate_by_type_annual": by_type,
            "measured_to_date": s("measured_to_date", live_ucs),
            "cash_released_to_date": s("cash_released_to_date", live_ucs),
            "validated_cost_and_revenue_to_date": s("validated_value_to_date", live_ucs),
            "validated_total_to_date": s("cash_released_to_date", live_ucs) + s("validated_value_to_date", live_ucs),
            "capacity_hours_freed_to_date": s("capacity_hours_freed_to_date", live_ucs),
            "capacity_hours_not_released_to_date": s("capacity_hours_not_released_to_date", live_ucs),
            "capacity_value_not_released_to_date": s("capacity_value_not_released_to_date", live_ucs),
            "unallocated_shared_run_rate_annual": sum(x["run_rate_annual"] or 0 for x in unallocated.values()),
            "value_at_risk_annual": at_risk,
            "value_at_risk_by_type_annual": at_risk_by_type,
        },
        "costs": {
            "build_budget": sum(u["costs"].get("build_budget", 0) for u in committed),
            "build_actual": sum(u["costs"].get("build_actual", 0) for u in committed),
            "run_per_month": sum(u["costs"].get("run_per_month", 0) for u in live_ucs),
        },
    }
