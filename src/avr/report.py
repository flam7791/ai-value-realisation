"""facts.json for the value-review agent and value-register.md for people."""
from __future__ import annotations

import json
from pathlib import Path

from . import __version__

STATUS = "PROPOSALS for the portfolio board; measured figures are not Finance-validated unless marked validated"


def facts(result: dict, sample: bool) -> dict:
    return {"meta": {"tool": "avr", "version": __version__, "sample_data": sample, "status": STATUS}, **result}


def eur(x) -> str:
    return "-" if x is None else f"{x:,.0f}"


def _header(f: dict) -> list[str]:
    p = f["portfolio"]
    out = [f"# AI portfolio value register, as of {f['as_of']}", ""]
    if f["meta"]["sample_data"]:
        out += [f"SAMPLE DATA: {f['organisation']}.", ""]
    return out + [
        f"{f['meta']['status']}. Rules version {f['rules_version']}; amounts in {f['currency']}.", "",
        f"**Use cases:** {p['use_cases']} ({p['live']} live, {p['approved_not_live']} approved not live, "
        f"{p['by_rag']['pipeline']} in the pipeline). Status: {p['by_rag']['red']} red, {p['by_rag']['amber']} amber, "
        f"{p['by_rag']['green']} green. Findings: {p['findings']['high']} high, {p['findings']['medium']} medium, "
        f"{p['findings']['low']} low.", ""]


def _ladder(f: dict) -> list[str]:
    v, c = f["portfolio"]["value"], f["portfolio"]["costs"]
    rate = v["measured_run_rate_by_type_annual"]
    rungs = [
        ("Claimed, a year", eur(v["claimed_annual"]),
         f"business cases of approved and live use cases, less {eur(v['pool_overclaim_excluded_annual'])} claimed beyond a "
         f"benefit pool (gross {eur(v['claimed_annual_gross'])})"),
        ("Measured run-rate, a year", eur(v["measured_run_rate_annual"]),
         f"last {f['thresholds']['run_rate_months']} measured months, net of control groups, shared KPIs excluded; not validated. "
         f"Of which time valued at agreed labour rates {eur(rate['efficiency'])}, cost {eur(rate['cost'])}, "
         f"revenue {eur(rate['revenue'])}"),
        ("Measured to date", eur(v["measured_to_date"]), "since go-live, same rules; not validated"),
        ("Validated to date", eur(v["validated_total_to_date"]),
         f"signed off by Finance: {eur(v['cash_released_to_date'])} cash released (budget reduced) from efficiency, "
         f"{eur(v['validated_cost_and_revenue_to_date'])} cost and revenue"),
        ("Hours freed to date", f"{eur(v['capacity_hours_freed_to_date'])} hours",
         f"of which {eur(v['capacity_hours_not_released_to_date'])} hours ({eur(v['capacity_value_not_released_to_date'])} "
         "at the agreed rate) with no budget released: capacity, not cash"),
        ("Unallocated shared KPI, a year", eur(v["unallocated_shared_run_rate_annual"]),
         "measured once, claimed by more than one use case, credited to neither"),
        ("Value at risk, a year", eur(v["value_at_risk_annual"]),
         "claims minus run-rate for benefits at risk or off track; of which time valued at agreed labour rates "
         f"{eur(v['value_at_risk_by_type_annual']['efficiency'])}"),
    ]
    return ["## Value ladder", "", "| Rung | Amount | What it means |", "|---|---|---|",
            *(f"| {name} | {amount} | {meaning} |" for name, amount, meaning in rungs),
            "", f"Build cost {eur(c['build_actual'])} against budgets of {eur(c['build_budget'])}; "
                f"run cost {eur(c['run_per_month'])} a month.", ""]


def _decisions(f: dict) -> list[str]:
    out = ["## Decisions for the board", ""]
    for d in f["decisions_for_board"]:
        label = d["item"] + (f" {d['name']}" if d.get("name") else "")
        why = f"high findings: {', '.join(d['high_findings'])}" if d.get("high_findings") else d["reason"]
        out.append(f"- **{label}** ({why}): " + "; ".join(d["options"]) + ".")
    return out


def _use_case_row(u: dict) -> str:
    v = u["value"]
    pct = [str(b["realisation_pct"]) for b in u["benefits"] if b.get("realisation_pct") is not None]
    findings = "; ".join(f"{x['code']} {x['severity']}: {x['text']}" for x in u["findings"]) or "-"
    return (f"| {u['id']} {u['name']} | {u['stage']} ({u['months_in_stage']} mo) | {u['tier']} | {eur(v['claimed_annual'])} | "
            f"{eur(v['measured_run_rate_annual'])} | {', '.join(pct) or '-'} | "
            f"{eur(v['cash_released_to_date'] + v['validated_value_to_date'])} | "
            f"{v.get('payback_months_measured') or '-'} / {v.get('payback_months_validated') or '-'} | {u['rag']} | {findings} |")


def _benefit_row(u: dict, b: dict) -> str:
    return (f"| {b['id']} | {u['id']} | {b['type']} | {b['kpi']} | {'none' if b['baseline'] is None else b['baseline']} | "
            f"{b.get('latest_kpi', '-')} | {'yes' if b.get('control_group') else 'no'} | {b.get('status', 'not live')} |")


def _pools(f: dict) -> list[str]:
    if not f["pools"]:
        return []
    return ["", "## Benefit pools", "", "| Pool | Worth a year | Claimed | Over-claimed by | Use cases |", "|---|---|---|---|---|",
            *(f"| {x['id']} {x['name']} | {eur(x['annual_value'])} | {eur(x['claims'])} | {eur(x['over_claimed_by'])} | "
              f"{', '.join(x['use_cases'])} |" for x in f["pools"])]


def _pipeline(f: dict) -> list[str]:
    pl = f["pipeline"]
    return ["", f"## Pipeline (capacity {pl['capacity_weeks']} team-weeks, {pl['weeks_used']} used above the cut line)", "",
            "| Rank | Use case | Claim | Confidence | Effort (weeks) | Score | Tier | Cut line |", "|---|---|---|---|---|---|---|---|",
            *(f"| {i} | {x['id']} {x['name']} | {eur(x['claim_annual'])} | {x['confidence']} | {x['effort_weeks']} | "
              f"{eur(x['score'])} | {x['tier']} | {'above' if x['above_cut_line'] else 'below'} |"
              for i, x in enumerate(pl["ranked"], 1)),
            *(f"| - | {x['id']} {x['name']} | not ready to rank: {', '.join(x['missing'])} | | | | | |" for x in pl["not_ready"])]


def markdown(f: dict) -> str:
    committed = [u for u in f["use_cases"] if u["rag"] != "pipeline"]
    return "\n".join([
        *_header(f), *_ladder(f), *_decisions(f),
        "", "## Use cases", "",
        "| Use case | Stage | Tier | Claimed | Run-rate | % | Validated | Payback (measured / validated, months) | Status | Findings |",
        "|---|---|---|---|---|---|---|---|---|---|", *map(_use_case_row, committed),
        "", "## Benefits", "",
        "| Benefit | Use case | Type | KPI | Baseline | Latest | Control group | Status |", "|---|---|---|---|---|---|---|---|",
        *(_benefit_row(u, b) for u in committed for b in u["benefits"]),
        *_pools(f), *_pipeline(f), ""])


def write_all(f: dict, out) -> None:
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "facts.json").write_text(json.dumps(f, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (out / "value-register.md").write_text(markdown(f), encoding="utf-8")
