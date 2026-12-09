# AGENTS.md

Instructions for coding agents working in this repository.

## Commands

```bash
python -m unittest discover -s tests
PYTHONPATH=src python -m avr validate
PYTHONPATH=src python -m avr run --as-of 2026-11-30 --out reports/example --sample
python evals/make_cases.py                      # rebuild eval inputs after a facts.json change
python evals/check_note.py <facts.json> <note.md>
python tools/check_limits.py --platform claude-skill agent/value-review
python tools/scrub_check.py .
```

## Invariants nobody may weaken

1. A figure is "validated" only for months listed in the validations file; nothing measured becomes validated by default.
2. Capacity (hours freed, and their value at the agreed rate) is never added to cash released or to validated cost and revenue, in code or in a report.
3. A KPI series claimed by two live use cases is credited to neither; portfolio totals count it once, as unallocated.
4. A benefit with no baseline has no measured value. Never estimate one to make the example greener.
5. Input validation messages never quote free text from the portfolio.
6. The value-review agent drafts; it never recommends an option, claims a decision or sends anything. Every number, date and ID in a note comes from facts.json.
7. No runtime dependencies and no model calls in the pipeline.
8. A change to the rules or the facts.json format updates `reports/example`, the eval inputs and the CHANGELOG in the same commit, and re-runs the regression set in `evals/EVALS.md`.
