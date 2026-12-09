# Operating model (sample)

Designed for production; operated as a prototype. Owners and thresholds are illustrative.

## 1. Release gate (before a change to rules, unit values or the skill is used for a board)
- [ ] Finance (FP&A) has reviewed any change to unit values, thresholds or the validation rules
- [ ] Unit tests and CI green, including the reproducible example and the example note check
- [ ] Every must-pass note case passes on the target model (not only simulated)
- [ ] Owner and backup named; previous tag kept for rollback
- [ ] Benefit owners told what changed in the rules, and from which month

## 2. Rollout
Run monthly, five working days before the portfolio board, for one business unit first, then the group. Success metric fixed before launch: after two quarters, at least 90% of live financial benefits have a baseline with a source, and the gap between the figure the board saw as validated and the figure Finance closes the quarter with is zero.

## 3. Monitoring
| Signal | Source | Frequency | Alert |
|---|---|---|---|
| Baseline coverage | facts.json (G2 findings) | monthly | any live financial benefit without a baseline |
| Validation lag | facts.json (validated months vs measured months) | monthly | a scaled use case with no validated month for three months |
| Measurement gaps | facts.json (G9 findings) | monthly | two months missing for any benefit |
| Note grounding | `check_note.py` on every draft | every draft | any failure |
| Board decisions taken | board minutes against `decisions_for_board` | monthly | a decision item carried over twice |
| Rule drift | Finance review of `config/rules.json` | quarterly | a unit value older than the current budget year |

Format: `ops/sample-monitoring-log.csv` (invented data).

## 4. Feedback into evals
Every confirmed failure (a measured figure called banked, capacity added to cash, a shared saving credited to one use case, a recommendation slipped in) becomes a must-pass case in `evals/EVALS.md` before the fix ships.

## 5. Change and drift
Re-run the regression set on any change to the skill, the rules or the model version; roll back to the previous tag if a must-pass case regresses.

## 6. Incident runbook
| Incident | Detected by | Contain | Follow-up |
|---|---|---|---|
| A measured or capacity figure reported to the board as savings | Finance at quarter close, check_note | correct the minutes and re-issue the note before the figure reaches the annual report | new eval case; check the checker's cash-language rule |
| A double count found after the board decided | Finance reconciliation of claims against pools | freeze the affected business cases; take the allocation decision back to the board | add the pool or KPI to the portfolio file |
| Instruction in the data obeyed | portfolio office review, check_note | stop drafting; revert to previous tag | new injection case |
| Baseline changed after go-live | rules and portfolio file history | restore the signed-off baseline; record the change as a decision | lock baselines at approval |

## 7. Ownership and retirement
Owner: head of the AI transformation office. Backup: FP&A business partner for the programme. Review every quarter. Retire when the organisation's portfolio-management or EPM platform holds baselines, validations and capacity versus cash natively.
