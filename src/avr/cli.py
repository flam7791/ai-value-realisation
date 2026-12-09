"""avr command line: validate, run."""
from __future__ import annotations

import argparse
import sys
from datetime import date

from . import engine, io, report


def _load(args):
    try:
        p = io.load_json(args.portfolio)
    except (OSError, ValueError):
        return None, ["portfolio file missing or not valid JSON"]
    return p, io.validate_portfolio(p)


def cmd_validate(args) -> int:
    _, problems = _load(args)
    for p in problems:
        print(f"error: {p}")
    print("portfolio ok" if not problems else f"{len(problems)} problem(s)")
    return 1 if problems else 0


def cmd_run(args) -> int:
    p, problems = _load(args)
    if not problems:
        try:
            series = io.load_measurements(args.measurements)
            validations = io.load_validations(args.validations)
        except (OSError, io.InputError) as exc:
            problems = [str(exc)]
        else:
            problems = io.check_control_coverage(p, series)
    if problems:
        for x in problems:
            print(f"error: {x}")
        print("Fix the inputs first: nothing was assessed.")
        return 1
    result = engine.assess(p, series, validations, io.load_rules(args.rules), date.fromisoformat(args.as_of))
    f = report.facts(result, sample=args.sample)
    report.write_all(f, args.out)
    pf, v = f["portfolio"], f["portfolio"]["value"]
    print(f"{pf['use_cases']} use cases: {pf['by_rag']['red']} red, {pf['by_rag']['amber']} amber, {pf['by_rag']['green']} green, "
          f"{pf['by_rag']['pipeline']} pipeline. Claimed {v['claimed_annual']:,} a year, measured run-rate "
          f"{v['measured_run_rate_annual']:,}, validated to date {v['validated_total_to_date']:,}. "
          f"{pf['decisions']} decision(s) for the board. Reports in {args.out}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="avr", description=__doc__)
    ap.add_argument("--rules", default=str(io.CONFIG))
    sp = ap.add_subparsers(dest="cmd", required=True)
    for name, fn in (("validate", cmd_validate), ("run", cmd_run)):
        p = sp.add_parser(name)
        p.add_argument("--portfolio", default="data/sample/portfolio.json")
        p.set_defaults(fn=fn)
        if name == "run":
            p.add_argument("--measurements", default="data/sample/measurements.csv")
            p.add_argument("--validations", default="data/sample/validations.csv")
            p.add_argument("--as-of", default=date.today().isoformat())
            p.add_argument("--out", default="reports/latest")
            p.add_argument("--sample", action="store_true")
    args = ap.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
