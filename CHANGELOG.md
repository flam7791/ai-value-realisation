# Changelog

## v0.1.1 - 2026-12-22

- **Fixed:** realisation and payback are compared with their limits before rounding. 79.6% of a claim read as "on track" at 80%, and a payback of 24.4 months passed a 24-month horizon.
- A printed figure never rounds onto a limit it did not reach. The example outputs are unchanged.
- System card: intended use, what is out of scope, how it can fail, evaluation and human oversight.
- `aief check --strict` in CI, so the repository is held to the portfolio's engineering standards.

## v0.1.0 - 2026-12-09
- First public version: `avr` (portfolio validation, stage gates G1-G10 (payback horizon included), attributable value against a baseline net of a control group, a value ladder that keeps claimed, measured and Finance-validated value apart and capacity apart from cash, shared-KPI and benefit-pool checks, pipeline ranking against capacity, decisions for the board with options from the rules file, facts.json and value-register.md, a fictional manufacturer as sample).
- `value-review` Claude skill v0.1.0: drafts the portfolio board's value note from facts.json, DRAFT only.
- Unit tests, 12 note eval cases, adversarial notes as negative tests, CI workflow.
