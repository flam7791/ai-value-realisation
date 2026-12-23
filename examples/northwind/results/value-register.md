# AI portfolio value register, as of 2026-11-30

SAMPLE DATA: Northwind Group (fictional bank and insurer).

PROPOSALS for the portfolio board; measured figures are not Finance-validated unless marked validated. Rules version 2026-12-09; amounts in EUR.

**Use cases:** 8 (8 live, 0 approved not live, 0 in the pipeline). Status: 2 red, 2 amber, 4 green. Findings: 3 high, 4 medium, 0 low.

## Value ladder

| Rung | Amount | What it means |
|---|---|---|
| Claimed, a year | 489,000 | business cases of approved and live use cases, less 0 claimed beyond a benefit pool (gross 489,000) |
| Measured run-rate, a year | 444,286 | last 3 measured months, net of control groups, shared KPIs excluded; not validated. Of which time valued at agreed labour rates 395,268, cost 49,018, revenue 0 |
| Measured to date | 220,071 | since go-live, same rules; not validated |
| Validated to date | 52,254 | signed off by Finance: 40,000 cash released (budget reduced) from efficiency, 12,254 cost and revenue |
| Hours freed to date | 3,730 hours | of which 3,005 hours (163,279 at the agreed rate) with no budget released: capacity, not cash |
| Unallocated shared KPI, a year | 0 | measured once, claimed by more than one use case, credited to neither |
| Value at risk, a year | 45,826 | claims minus run-rate for benefits at risk or off track; of which time valued at agreed labour rates 45,826 |

Build cost 311,500 against budgets of 313,000; run cost 12,167 a month.

## Decisions for the board

- **UC05 CV screening** (high findings: G3, V2): obtain risk sign-off before the pilot continues; pause the pilot until sign-off.
- **UC08 Briefing assistant** (high findings: G1): name a benefit owner before build starts; return the use case to assessed.

## Use cases

| Use case | Stage | Tier | Claimed | Run-rate | % | Validated | Payback (measured / validated, months) | Status | Findings |
|---|---|---|---|---|---|---|---|---|---|
| UC01 Customer email drafting | pilot (3 mo) | 2 | 55,000 | 48,244 | 88 | 0 | 14 / - | green | - |
| UC02 Claims file summariser | pilot (3 mo) | 2 | 24,000 | 13,843 | 58 | 0 | 765 / - | amber | V1 medium: at risk: measured run-rate below the on-track threshold: B02 at 58% of its claim; G10 medium: no payback within the horizon on measured value: 765 months on measured value, horizon 24 |
| UC03 Contact-centre voice coaching | pilot (4 mo) | 2 | 50,000 | 49,018 | 98 | 12,254 | 8 / 8 | green | - |
| UC04 Service-desk assistant | scaled (4 mo) | 3 | 75,000 | 76,284 | 102 | 14,000 | 11 / 29 | amber | G10 medium: no payback within the horizon on measured value: 29 months on validated value, horizon 24 |
| UC05 CV screening | pilot (5 mo) | 1 | 45,000 | 9,331 | 21 | 0 | - / - | red | G3 high: tier 1 use case live without risk sign-off: tier 1, regulated use; V2 high: off track: measured run-rate below the at-risk threshold: B05 at 21% of its claim; G10 medium: no payback within the horizon on measured value: measured value does not cover the run cost, horizon 24 months |
| UC06 Payments investigation agent | pilot (2 mo) | 2 | 80,000 | 56,586 | 71 | 0 | 16 / - | green | - |
| UC07 Life underwriting score | scaled (5 mo) | 1 | 160,000 | 190,980 | 119 | 26,000 | 5 / 24 | green | - |
| UC08 Briefing assistant | pilot (2 mo) | 3 | 0 | - | - | 0 | - / - | red | G1 high: no benefit owner named |

## Benefits

| Benefit | Use case | Type | KPI | Baseline | Latest | Control group | Status |
|---|---|---|---|---|---|---|---|
| B01 | UC01 | efficiency | handling minutes per customer email | 14.0 | 9.23 | yes | on track |
| B02 | UC02 | efficiency | reading minutes per claim file | 24.0 | 18.77 | yes | at risk |
| B03 | UC03 | cost | cost per call, EUR | 6.4 | 4.65 | yes | on track |
| B04 | UC04 | efficiency | minutes to resolve a ticket | 22.0 | 15.63 | yes | on track |
| B05 | UC05 | efficiency | hours to a shortlist | 6.0 | 5.43 | yes | off track |
| B06 | UC06 | efficiency | minutes per disputed payment | 46.0 | 33.83 | yes | ramping |
| B07 | UC07 | efficiency | underwriter minutes per application | 55.0 | 36.23 | yes | on track |
| B08 | UC08 | non_financial | hours to prepare a briefing | 5.0 | 3.37 | yes | KPI only, not valued |

## Pipeline (capacity 16 team-weeks, 0 used above the cut line)

| Rank | Use case | Claim | Confidence | Effort (weeks) | Score | Tier | Cut line |
|---|---|---|---|---|---|---|---|
