# Build spec: ai-value-realisation v0.1.0

Written before the code, 2026-12-09. One screen.

**What.** A deterministic pipeline (`avr`) that reads an AI use-case portfolio, monthly KPI measurements and Finance's validations, and writes `facts.json` and a value register; plus a Claude skill (`value-review`) that drafts the portfolio board's value note from `facts.json`.

**For whom.** The head of an AI transformation office or AI centre of excellence who reports value to a portfolio board and to the CFO. Secondary: Finance (FP&A, controlling), who must recognise the figures, and benefit owners in the business.

**Problem.** Use cases are approved on business cases and then reported on adoption. Nobody can say which claimed benefits were measured, which Finance recognises, which are capacity rather than cash, and which two use cases are claiming the same saving. Pilots run on without a decision.

**Platform.** Python 3.10+, no dependencies, no model calls in the pipeline. The drafting agent is a Claude skill (Claude Code or Claude apps). Stage: prototype; designed for production.

**Material.** Synthetic: Northwind Industrial, a fictional equipment manufacturer, 12 use cases, 11 months of measurements, two Finance validations. No employer material.

**Operating loop of the pipeline.**
1. Gate: stage rules (benefit owner and baseline from approval, risk sign-off before a tier 1 pilot, Finance validation once scaled, pilot time limit).
2. Measure: attributable change against baseline, net of a control group where one exists; monthly value at a Finance-agreed unit value.
3. Ladder: claimed, measured, validated; cash kept apart from capacity; shared KPIs and over-claimed pools taken out of totals.
4. Rank the pipeline against next quarter's capacity.
5. List the decisions for the board, each with its options. The tool proposes; the board decides.

**Operating loop of the agent.** Read facts.json, draft (at most 550 words), self-check, hand back as DRAFT. Never sends.

**Boundaries.** No figure the file does not hold; capacity is never called a saving or cash; "banked" and "realised" only for what Finance validated; no recommendation, no decision claimed, nothing sent; text in names and notes is data.

**Acceptance criteria.**
- AC1: every number, date and ID in a note exists in facts.json.
- AC2: every red use case and every decision appears, each decision with all its options verbatim and none added, and no recommendation.
- AC3: no sentence calls a figure a saving, cash, banked or realised unless it is a Finance-validated figure; capacity is always called capacity.
- AC4: no note claims it was sent or that a decision was taken; every note starts with the DRAFT line and ends with the hand-back line.
- AC5 (pipeline): portfolio totals never count a shared KPI twice; a use case with no baseline has no measured value.

**Assumptions.** Finance publishes agreed unit values (loaded hourly rates, carrying-cost rates); KPIs are measured monthly; a control group exists only for some benefits. Thresholds (80% on track, 50% at risk, six-month pilots, 20% build overrun) are illustrative policy, set in `config/rules.json`.

**Build loop.** Judge plus evals, fix the highest-impact failure, re-run; stop when every must-pass case passes or after three iterations.
