# System card: ai-value-realisation

| | |
|---|---|
| Type | Portfolio value register: claimed, measured and Finance-validated value kept apart |
| Model | The code is deterministic, has no dependencies, makes no model or network call and runs offline. The optional Claude skill `agent/value-review` drafts the note to the portfolio board. |
| Stage | Prototype on synthetic data; [OPERATIONS.md](OPERATIONS.md) is a sample operating model |

## Intended use

Show a portfolio board and a CFO what an AI portfolio is worth, and which use cases need a decision.

## Out of scope

- Validating a saving: only Finance does
- Turning hours freed into headcount or cash
- Recommending an option to the board

## Data

Synthetic portfolio and measurements. Real use holds business figures, not personal data.

## How it can fail

- **A measured figure is read as a saving.** The three rungs are never added together, and the
  checker fails a note that blurs them.
- **Attribution is wrong.** Without a control group, the whole change is credited to the use case;
  the register shows a finding.
- **A note breaks a rule in new wording.** The independent review's first 16 test notes defeated
  the first checker 13 times. All 22 are caught now, but it recognises known patterns only.

## Evaluation

Unit tests for gates, attribution, the ladder, shared KPIs and pools, plus a reproducible example,
in CI. Note: 11 of 11 must-pass cases, model-run with Claude.

## Human oversight

Finance validates month by month. The portfolio office reads every note. The board chooses among the
options listed.

## Running without a commercial API

The code never needs one. The skill's instructions are plain text and can be given to a local
open-weight model, but they have been evaluated with Claude only: run the twelve cases in
`evals/EVALS.md` on the model you choose, and screen its output with `evals/check_note.py`, before
relying on it.
