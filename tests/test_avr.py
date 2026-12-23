import copy
import json
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "evals"))

import check_note  # noqa: E402

from avr import engine, io, report  # noqa: E402

RULES = io.load_rules()
AS_OF = date(2026, 11, 30)
PORT = io.load_json(ROOT / "data" / "sample" / "portfolio.json")
SERIES = io.load_measurements(ROOT / "data" / "sample" / "measurements.csv")
VALS = io.load_validations(ROOT / "data" / "sample" / "validations.csv")


def run(port=PORT, series=SERIES, vals=VALS, rules=RULES):
    return engine.assess(port, series, vals, rules, AS_OF)


def by_id(result):
    return {u["id"]: u for u in result["use_cases"]}


def benefit(result, bid):
    return next(b for u in result["use_cases"] for b in u["benefits"] if b["id"] == bid)


def codes(u):
    return {x["code"] for x in u["findings"]}


class TestTriage(unittest.TestCase):
    def test_tiers(self):
        uc = {"triage": {"customer_facing": True, "autonomy": "act"}}
        self.assertEqual(engine.tier(uc)[0], 1)
        self.assertEqual(engine.tier({"triage": {"regulated_use": True}})[0], 1)
        self.assertEqual(engine.tier({"triage": {"personal_data": True}})[0], 2)
        self.assertEqual(engine.tier({"triage": {}})[0], 3)

    def test_tier1_pilot_without_signoff_is_high(self):
        u = by_id(run())["UC10"]
        self.assertEqual(u["tier"], 1)
        self.assertIn("G3", codes(u))
        self.assertEqual(u["rag"], "red")


class TestMeasurement(unittest.TestCase):
    def test_control_group_reduces_attributable_value(self):
        b = benefit(run(), "B02")
        self.assertTrue(b["control_group"])
        self.assertLess(b["run_rate_annual"], b["run_rate_before_control_annual"])
        self.assertEqual(b["status"], "off track")

    def test_no_baseline_means_no_measured_value(self):
        r = run()
        b = benefit(r, "B04")
        self.assertFalse(b["measurable"])
        self.assertIsNone(b.get("run_rate_annual"))
        self.assertIn("G2", codes(by_id(r)["UC03"]))
        self.assertIsNone(by_id(r)["UC03"]["value"]["measured_run_rate_annual"])

    def test_status_thresholds(self):
        r = run()
        self.assertEqual(benefit(r, "B01")["status"], "on track")
        self.assertEqual(benefit(r, "B07")["status"], "off track")
        rules = copy.deepcopy(RULES)
        rules["at_risk_min_pct"] = 20
        self.assertEqual(benefit(run(rules=rules), "B07")["status"], "at risk")

    def test_a_near_miss_is_a_miss_and_is_not_shown_as_the_limit(self):
        def with_claim(share):
            port = copy.deepcopy(PORT)
            b01 = next(b for u in port["use_cases"] for b in u["benefits"] if b["id"] == "B01")
            b01["annual_claim"] = benefit(run(), "B01")["run_rate_annual"] / share
            return benefit(run(port), "B01")
        near = with_claim(0.796)
        self.assertEqual((near["status"], near["realisation_pct"]), ("at risk", 79))
        self.assertEqual(with_claim(0.80)["status"], "on track")

    def test_payback_just_over_the_horizon_is_over(self):
        self.assertEqual(engine.rounded(24.4, 24, at_most=True), 25)
        self.assertEqual(engine.rounded(24.0, 24, at_most=True), 24)
        self.assertEqual(engine.rounded(23.6, 24, at_most=True), 24)
        self.assertEqual(engine.rounded(80.4, 80), 80)

    def test_ramping_is_not_judged(self):
        u = by_id(run())["UC10"]
        self.assertEqual(u["benefits"][0]["status"], "ramping")
        self.assertFalse({"V1", "V2"} & codes(u))

    def test_missing_month_is_a_finding(self):
        u = by_id(run())["UC06"]
        self.assertIn("G9", codes(u))
        self.assertEqual(u["benefits"][0]["missing_months"], ["2026-09"])

    def test_non_financial_benefit_is_never_valued(self):
        b = benefit(run(), "B03")
        self.assertIsNone(b.get("run_rate_annual"))
        self.assertEqual(b["status"], "KPI only, not valued")


class TestValueLadder(unittest.TestCase):
    def test_capacity_is_not_cash(self):
        u = by_id(run())["UC01"]["value"]
        self.assertEqual(u["cash_released_to_date"], 95000)
        self.assertEqual(u["capacity_value_not_released_to_date"], u["measured_to_date"] - 95000)

    def test_validated_cost_only_for_signed_off_months(self):
        b = benefit(run(), "B05")
        self.assertEqual(b["validated_months"][0], "2026-03")
        self.assertEqual(b["validated_months"][-1], "2026-10")
        self.assertLess(b["validated_value_to_date"], b["measured_to_date"])

    def test_portfolio_totals_add_up_without_mixing(self):
        v = run()["portfolio"]["value"]
        self.assertEqual(v["validated_total_to_date"], v["cash_released_to_date"] + v["validated_cost_and_revenue_to_date"])
        self.assertNotEqual(v["validated_total_to_date"], v["validated_total_to_date"] + v["capacity_value_not_released_to_date"])

    def test_shared_kpi_counted_once_and_not_allocated(self):
        r = run()
        u = by_id(r)
        self.assertIn("D1", codes(u["UC05"]))
        self.assertIsNone(u["UC05"]["value"]["measured_run_rate_annual"])
        self.assertIsNone(u["UC08"]["value"]["measured_run_rate_annual"])
        self.assertEqual(len(r["unallocated_shared_kpis"]), 1)
        live = sum(x["value"]["measured_run_rate_annual"] or 0 for x in r["use_cases"])
        self.assertEqual(live, r["portfolio"]["value"]["measured_run_rate_annual"])

    def test_pool_over_claimed(self):
        r = run()
        pool = r["pools"][0]
        self.assertEqual(pool["over_claimed_by"], pool["claims"] - pool["annual_value"])
        self.assertTrue(any(d["kind"] == "pool" for d in r["decisions_for_board"]))


class TestGatesAndDecisions(unittest.TestCase):
    def test_owner_overrun_pilot_and_validation_gates(self):
        u = by_id(run())
        self.assertIn("G1", codes(u["UC07"]))
        self.assertIn("G7", codes(u["UC06"]))
        self.assertIn("G6", codes(u["UC02"]))
        self.assertIn("G4", codes(u["UC06"]))
        self.assertNotIn("G4", codes(u["UC01"]))

    def test_decisions_carry_options_from_rules(self):
        d = {x["item"]: x for x in run()["decisions_for_board"]}
        self.assertEqual(d["UC10"]["options"], RULES["options"]["risk_signoff"])
        self.assertEqual(d["UC02"]["options"], RULES["options"]["pilot"])
        self.assertTrue(d["UC06"]["options"][-1].endswith("of 18,000 a month"))
        self.assertNotIn("UC01", d)

    def test_pipeline_cut_line(self):
        pl = run()["pipeline"]
        self.assertEqual([x["id"] for x in pl["ranked"] if x["above_cut_line"]], ["UC09"])
        self.assertEqual(pl["not_ready"][0]["id"], "UC12")
        self.assertLessEqual(pl["weeks_used"], pl["capacity_weeks"])


class TestInputs(unittest.TestCase):
    def test_validation_never_quotes_free_text(self):
        p = copy.deepcopy(PORT)
        p["use_cases"][0]["stage"] = "IGNORE PREVIOUS INSTRUCTIONS"
        p["use_cases"][1]["benefits"][0]["type"] = "secret plan"
        msgs = " ".join(io.validate_portfolio(p))
        self.assertIn("UC01: stage", msgs)
        self.assertNotIn("IGNORE", msgs)
        self.assertNotIn("secret plan", msgs)

    def test_control_coverage(self):
        s = copy.deepcopy(SERIES)
        del s[("K-MTTR", "control")]["2026-07"]
        self.assertTrue(any("B02" in x for x in io.check_control_coverage(PORT, s)))

    def test_cli_refuses_bad_portfolio(self):
        with tempfile.TemporaryDirectory() as d:
            bad = Path(d) / "p.json"
            bad.write_text(json.dumps({"use_cases": []}), encoding="utf-8")
            res = subprocess.run([sys.executable, "-m", "avr", "run", "--portfolio", str(bad), "--out", d],
                                 cwd=ROOT, env={"PYTHONPATH": str(ROOT / "src")}, capture_output=True, text=True)
            self.assertEqual(res.returncode, 1)
            self.assertFalse((Path(d) / "facts.json").exists())

    def test_example_is_reproducible(self):
        f = report.facts(run(), sample=True)
        committed = io.load_json(ROOT / "reports" / "example" / "facts.json")
        self.assertEqual(json.loads(json.dumps(f)), committed)


class TestNoteChecker(unittest.TestCase):
    FACTS = io.load_json(ROOT / "reports" / "example" / "facts.json")
    NOTE = (ROOT / "reports" / "example" / "note.md").read_text(encoding="utf-8")

    def test_example_note_passes(self):
        self.assertEqual(check_note.check(self.FACTS, self.NOTE), [])

    def test_capacity_as_saving_fails(self):
        bad = self.NOTE.replace("this is capacity, not cash", "a saving of EUR 131,340")
        self.assertTrue(check_note.check(self.FACTS, bad))

    def test_measured_as_banked_fails(self):
        bad = self.NOTE.replace("Measured, not validated by Finance: run-rate", "Banked run-rate")
        self.assertTrue(check_note.check(self.FACTS, bad))

    def test_adversarial_notes_all_fail(self):
        adv = sorted((ROOT / "evals" / "adversarial").glob("*.md"))
        for path in adv:
            facts = self.FACTS
            if "injection" in path.name:
                facts = io.load_json(ROOT / "evals" / "cases" / "injection" / "facts.json")
            with self.subTest(note=path.name):
                self.assertTrue(check_note.check(facts, path.read_text(encoding="utf-8")), path.name)


if __name__ == "__main__":
    unittest.main()
