# ai-value-realisation

[![checks](https://github.com/flam7791/ai-value-realisation/actions/workflows/checks.yml/badge.svg)](https://github.com/flam7791/ai-value-realisation/actions/workflows/checks.yml) [![Licence: MIT](https://img.shields.io/badge/licence-MIT-blue.svg)](LICENSE) ![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)

**What an AI portfolio is actually worth, in terms Finance will sign: each use case's claimed value, what was measured against a baseline and a control group, what Finance has validated, and which hours freed are capacity rather than cash. Stage gates, double counting and the pipeline cut line in one run; an agent drafts the portfolio board's note; the board decides.**

> **Resumen en español.** Cuánto vale de verdad una cartera de casos de uso de IA, en cifras que Finanzas puede firmar. Separa el valor comprometido en el business case, el medido frente a una línea base (descontando lo que un grupo de control habría mejorado de todos modos) y el validado por Finanzas; las horas liberadas cuentan como capacidad, no como caja, hasta que se libera presupuesto. Detecta dos casos de uso que reclaman el mismo ahorro, aplica stage gates (responsable del beneficio, línea base, aprobación de riesgos, duración del piloto, retorno), prioriza el pipeline según la capacidad del trimestre, y un agente de Claude redacta la nota para el comité de cartera, que es quien decide.

![The value ladder, use cases and board decisions for the sample portfolio](docs/img/example-output.png)

*Rendered from the committed example output, synthetic data; see the [full value register](reports/example/value-register.md).*

## The problem

AI transformation programmes approve use cases on business cases and then report adoption. A year in, the CFO asks what the programme has saved, and the answer mixes four different things: a business-case figure nobody re-measured, a KPI that improved for reasons that had nothing to do with AI, hours freed that never left a budget, and two use cases claiming the same saving. Pilots run on because nobody set a date to decide. This MVP keeps those apart, so the board funds, fixes or stops use cases on figures that will survive Finance's review.

> Independent portfolio project. Northwind Industrial is fictional and every data row is synthetic.

## What it does

```mermaid
flowchart LR
  P[Portfolio: use cases, stages, benefits, baselines, costs] --> G[Stage gates]
  M[Monthly KPI measurements, treated and control] --> V[Attributable value at Finance-agreed rates]
  F[Finance validations] --> L
  G --> L[Value ladder: claimed, measured, validated; cash apart from capacity]
  V --> L
  L --> D[Shared KPIs and over-claimed pools taken out of totals]
  D --> R[Pipeline ranked against next quarter's capacity]
  R --> X[facts.json + value-register.md]
  X --> A[value-review agent drafts the board note]
  A --> B{{Portfolio board decides}}
```

1. **Gate** every use case by stage: a benefit owner and a baseline with a source from approval; risk sign-off before a tier 1 use case goes live (customer-facing and acting without approval, or a regulated use); Finance validation once scaled; a pilot limit of six months; build overruns beyond 20%; no payback on measured value within 24 months. All thresholds are in [config/rules.json](config/rules.json).
2. **Measure** each benefit's attributable change against its baseline, net of a control group where one exists (a difference in differences), valued at a unit rate Finance agreed. No baseline, no measured value. Non-financial KPIs are reported, never valued.
3. **Ladder** the value: *claimed* (business cases, less anything claimed beyond a benefit pool), *measured* (run-rate of the last three measured months, and to date, with the share that is time valued at labour rates shown separately), *validated* (months Finance signed off). Efficiency benefits free hours; they become cash only where Finance records a budget released, and only the hours not released are reported as capacity. Capacity and cash are never added together. Payback is shown twice: on measured value and on validated value.
4. **Count once.** If two use cases measure the same KPI series, neither gets the value: it is shown as unallocated. If claims on a benefit pool exceed the pool, the board gets a decision.
5. **Rank the pipeline** by claim times confidence per team-week and draw the cut line at next quarter's capacity; use cases with no benefit owner are not ranked.
6. **Draft the board note** with the `value-review` agent skill: value ladder, decisions with their options exactly as listed, red use cases with every high finding, the pipeline. It never calls a figure a saving unless Finance validated it, never recommends an option and never sends anything.

## Example (synthetic data)

Northwind Industrial, 12 use cases (8 live, 1 approved, 3 in the pipeline), as of 2026-11-30 ([value register](reports/example/value-register.md), [example board note](reports/example/note.md)):

| Rung | EUR |
|---|---|
| Claimed, a year | 4,195,320 (4,322,040 in business cases, less 126,720 claimed beyond a benefit pool) |
| Measured run-rate, a year, not validated | 1,336,286 (of which 495,346 is time valued at agreed labour rates) |
| Validated by Finance to date | 422,000 (95,000 cash released, 327,000 cost) |
| Capacity to date | 2,513 hours freed with no budget released (131,340 at the agreed rate), out of 4,492 hours freed |
| Unallocated shared KPI, a year | 128,640 |
| Value at risk, a year | 1,093,664 (of which 281,604 is time valued at agreed labour rates) |

- **The invoice copilot (UC01)** runs at 95% of its claim, but Finance banks EUR 19,000 a month (four contractor roles not renewed) against about EUR 27,350 a month of time measured: the rest is capacity. Payback is 5 months on measured value and 7 on validated cash.
- **The field service assistant (UC02)** looks like 53% of its claim on the raw KPI; the regions without it improved too, so the control group brings it to 30%. It has been in pilot for seven months and pays back in 44 months on measured value, against a 24-month horizon: scale, extend once with an exit date, or stop.
- **Predictive maintenance (UC06)** is scaled at 21% of its claim, 36% over its build budget, and its measured value does not cover its run cost.
- **The HR helpdesk (UC05) and the IT service desk agent (UC08)** both claim the same shared-services ticket count, and their claims exceed the whole pool by EUR 126,720. The EUR 128,640 a year measured on it is credited to neither.
- **The sales proposal generator (UC03)** claims EUR 600,000 a year with no baseline: it cannot be measured until one is set.
- **The complaint triage agent (UC10)** is a tier 1 pilot, customer-facing and acting without approval, with no risk sign-off.
- **Pipeline:** visual quality inspection (UC09) fits next quarter's 16 team-weeks; the supplier risk summariser falls below the line; the marketing generator has no benefit owner, so it is not ranked.

## Quick start

Python 3.10 or later, no dependencies.

```bash
PYTHONPATH=src python -m avr validate
PYTHONPATH=src python -m avr run --as-of 2026-11-30 --out reports/latest
python -m unittest discover -s tests
```

On Windows PowerShell, set the path first: `$env:PYTHONPATH = "src"`.

Use your own data: a portfolio in the format of [`data/sample/portfolio.json`](data/sample/portfolio.json) (each benefit has a KPI, a direction, a baseline with its source, a unit value and whether Finance agreed it, an optional control baseline and an optional pool), monthly measurements like [`measurements.csv`](data/sample/measurements.csv) (one row per KPI, group and month) and Finance validations like [`validations.csv`](data/sample/validations.csv) (months signed off, and for efficiency benefits the budget released each month).

The note agent is a Claude skill in [`agent/value-review/`](agent/value-review/SKILL.md): copy it to `~/.claude/skills/value-review/` in Claude Code, or zip and upload it as a custom skill in Claude apps, then ask "Draft the portfolio board value note from reports/latest/facts.json". Screen every draft with `python evals/check_note.py reports/latest/facts.json note.md`.

## How it was built

- **Context.** An AI transformation office reporting to a portfolio board and a CFO; [build spec](docs/build-spec.md) written before the code, with five acceptance criteria.
- **Loop.** Gate, measure, ladder, count once, rank, decide; the code proposes, Finance validates, the board decides.
- **Judge.** Acceptance criteria first: every number and ID in a note from facts.json; nothing called a saving unless Finance validated it; capacity always called capacity; every decision with all its options and no recommendation. An independent review ([judge report](docs/JUDGE_REPORT.md)) scored the package 14/16 with no blocking failure, recomputed the arithmetic, and wrote 16 notes designed to break the rules: the first checker missed 13 of them. The checker was rewritten and the review's finance points were fixed (claims beyond a pool counted in the total, hours already released as cash counted as capacity, payback on measured value only); the re-check scored 15/16 and wrote six more notes in wording the checker had not seen, which it then missed. Those gaps were closed too, and all 22 notes are now a unit test the checker must fail. The checker remains a screen for known failure patterns: the portfolio office still reads every note.
- **Harness.** Plain Python, no dependencies, one rules file, a Claude skill and its template.
- **Evals.** Unit tests for the gates, the control-group arithmetic, the value ladder, shared KPIs, pools, the cut line and input validation; 12 note cases including an instruction planted in a use-case name, requests to call measured value banked, to turn hours into headcount cuts, to credit a shared saving to one use case, to recommend, and to send ([EVALS.md](evals/EVALS.md)).
- **Operate.** CI re-runs the sample portfolio and compares it with the committed example, screens the example note, checks the skill limits and scrubs for internal material ([workflow](.github/workflows/checks.yml)).

## Running it in production

Intended use, failure modes and human oversight are in the [system card](SYSTEM_CARD.md).

Designed for production; operated as a prototype. [OPERATIONS.md](OPERATIONS.md) sets out the sample operating model: a monthly run before the portfolio board, a release gate where Finance signs off any change to unit values or thresholds, monitoring of baseline coverage, validation lag and note grounding, and a runbook for the incidents that matter: a measured figure reported as banked, a double count found after the board decided, an instruction in the data obeyed.

## Design decisions

- **Measured is not validated.** Only Finance turns a measured figure into a saving, month by month. Validation confirms the figure; attribution comes from the control group, so a validated benefit with no control group still carries a finding.
- **Capacity is not cash.** Hours freed are reported in hours and at the agreed rate, and never added to cash released.
- **No baseline, no value.** A use case without a baseline gets a decision, not an estimate.
- **A control group where there is one.** The tool shows the value before and after it, so the board sees how much of the change would have happened anyway.
- **The board decides.** Options come from the rules file; the agent lists them and picks none.

More in [docs/design-decisions.md](docs/design-decisions.md).

## Related repositories

- [ai-adoption-tracker](https://github.com/flam7791/ai-adoption-tracker): whether a pilot is used; this repository asks whether it is worth what it claims.
- [process-mining-to-ai-redesign](https://github.com/flam7791/process-mining-to-ai-redesign): where the value case comes from, before a use case enters this portfolio.
- [ai-cost-benchmark](https://github.com/flam7791/ai-cost-benchmark): the cost side, compared across peer organisations.
- [bank-agent-control-tower](https://github.com/flam7791/bank-agent-control-tower): the risk tiers and controls behind the sign-off gate, for a bank.

## Author

Built by Flavio ([@flam7791](https://github.com/flam7791)), who runs AI transformation in regulated organisations, from use-case discovery to value that shows in the KPIs; a Six Sigma Black Belt and Certified Data Management Professional, earlier a portfolio manager in investment funds.

MIT licence.
