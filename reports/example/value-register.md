# AI portfolio value register, as of 2026-11-30

SAMPLE DATA: Northwind Industrial (fictional equipment manufacturer).

PROPOSALS for the portfolio board; measured figures are not Finance-validated unless marked validated. Rules version 2026-12-09; amounts in EUR.

**Use cases:** 12 (8 live, 1 approved not live, 3 in the pipeline). Status: 5 red, 2 amber, 2 green. Findings: 5 high, 12 medium, 3 low.

## Value ladder

| Rung | Amount | What it means |
|---|---|---|
| Claimed, a year | 4,195,320 | business cases of approved and live use cases, less 126,720 claimed beyond a benefit pool (gross 4,322,040) |
| Measured run-rate, a year | 1,336,286 | last 3 measured months, net of control groups, shared KPIs excluded; not validated. Of which time valued at agreed labour rates 495,346, cost 840,940, revenue 0 |
| Measured to date | 727,325 | since go-live, same rules; not validated |
| Validated to date | 422,000 | signed off by Finance: 95,000 cash released (budget reduced) from efficiency, 327,000 cost and revenue |
| Hours freed to date | 4,492 hours | of which 2,513 hours (131,340 at the agreed rate) with no budget released: capacity, not cash |
| Unallocated shared KPI, a year | 128,640 | measured once, claimed by more than one use case, credited to neither |
| Value at risk, a year | 1,093,664 | claims minus run-rate for benefits at risk or off track; of which time valued at agreed labour rates 281,604 |

Build cost 1,576,000 against budgets of 1,580,000; run cost 52,500 a month.

## Decisions for the board

- **UC02 Field service knowledge assistant** (high findings: V2): scale; extend the pilot once with an exit date; stop.
- **UC03 Sales proposal generator** (high findings: G2): set a baseline before the next stage gate; pause the stage gate until a baseline exists.
- **UC06 Predictive maintenance on assembly lines** (high findings: V2): continue with a recovery plan and a dated review; reduce scope to the benefits that are measured; stop and release the run cost of 18,000 a month.
- **UC07 Contract review assistant** (high findings: G1): name a benefit owner before build starts; return the use case to assessed.
- **UC10 Customer complaint triage agent** (high findings: G3): obtain risk sign-off before the pilot continues; pause the pilot until sign-off.
- **PL01** (claims of 1,163,520 on a pool worth 1,036,800 a year): allocate the pool between the use cases and restate their business cases; measure each use case on its own KPI before any further claim.
- **PIPELINE** (capacity of 16 team-weeks next quarter): approve the use cases above the cut line; change the capacity for next quarter; re-rank with different weights.

## Use cases

| Use case | Stage | Tier | Claimed | Run-rate | % | Validated | Payback (measured / validated, months) | Status | Findings |
|---|---|---|---|---|---|---|---|---|---|
| UC01 Accounts-payable invoice copilot | scaled (5 mo) | 3 | 345,600 | 328,208 | 95 | 95,000 | 5 / 7 | green | G8 low: no control group: the whole change is attributed to the use case: B01 |
| UC02 Field service knowledge assistant | pilot (7 mo) | 3 | 401,760 | 120,156 | 30 | 0 | 44 / - | red | G6 medium: pilot running longer than the limit without a decision: 7 months, limit 6; V2 high: off track: measured run-rate below the at-risk threshold: B02 at 30% of its claim; G10 medium: no payback within the horizon on measured value: 44 months on measured value, horizon 24 |
| UC03 Sales proposal generator | pilot (3 mo) | 2 | 600,000 | - | - | 0 | - / - | red | G2 high: no baseline with a source for a financial benefit: B04; G5 medium: unit value not agreed with Finance: B04 |
| UC04 Demand forecasting for finished goods | scaled (8 mo) | 3 | 540,000 | 627,000 | 116 | 327,000 | 6 / 8 | green | G8 low: no control group: the whole change is attributed to the use case: B05 |
| UC05 Employee helpdesk assistant | scaled (4 mo) | 2 | 414,720 | - | - | 0 | - / - | amber | D2 medium: claims on a benefit pool exceed the pool: PL01 claims 1,163,520, pool 1,036,800; D1 medium: KPI shared with another use case: measured value not allocated: B06 with UC08; G4 medium: scaled with no financial benefit validated by Finance |
| UC06 Predictive maintenance on assembly lines | scaled (5 mo) | 3 | 1,026,000 | 213,940 | 21 | 0 | - / - | red | G7 medium: build cost over budget beyond the limit: 36% over, limit 20%; G9 medium: months without a measurement since go-live: B07 2026-09; V2 high: off track: measured run-rate below the at-risk threshold: B07 at 21% of its claim; G4 medium: scaled with no financial benefit validated by Finance; G10 medium: no payback within the horizon on measured value: measured value does not cover the run cost, horizon 24 months |
| UC07 Contract review assistant | approved (1 mo) | 2 | 153,000 | - | - | 0 | - / - | red | G1 high: no benefit owner named |
| UC08 IT service desk agent | pilot (3 mo) | 2 | 748,800 | - | - | 0 | - / - | amber | D2 medium: claims on a benefit pool exceed the pool: PL01 claims 1,163,520, pool 1,036,800; D1 medium: KPI shared with another use case: measured value not allocated: B08 with UC05 |
| UC10 Customer complaint triage agent | pilot (1 mo) | 1 | 92,160 | 46,982 | 51 | 0 | - / - | red | G3 high: tier 1 use case live without risk sign-off: tier 1, customer-facing and acts without approval; G8 low: no control group: the whole change is attributed to the use case: B11 |

## Benefits

| Benefit | Use case | Type | KPI | Baseline | Latest | Control group | Status |
|---|---|---|---|---|---|---|---|
| B01 | UC01 | efficiency | handling minutes per invoice | 14.0 | 8.33 | no | on track |
| B02 | UC02 | efficiency | hours to repair per job (pilot region) | 3.6 | 3.29 | yes | off track |
| B03 | UC02 | non_financial | first-time-fix rate, % (pilot region) | 71.0 | 75.47 | no | KPI only, not valued |
| B04 | UC03 | revenue | proposal win rate, % | none | - | no | not live |
| B05 | UC04 | cost | average finished-goods inventory, EUR thousand | 42000 | 38516.67 | no | on track |
| B06 | UC05 | efficiency | shared-services tickets handled by people per month | 9000 | 7883.33 | no | shared KPI, not allocated |
| B07 | UC06 | cost | unplanned downtime minutes per month (lines with sensors) | 2400 | 2163.33 | yes | off track |
| B09 | UC07 | efficiency | lawyer hours per supplier contract | 6.5 | - | no | not live |
| B08 | UC08 | efficiency | shared-services tickets handled by people per month | 9000 | 7883.33 | no | shared KPI, not allocated |
| B11 | UC10 | efficiency | handling minutes per complaint | 25.0 | 20.95 | no | ramping |

## Benefit pools

| Pool | Worth a year | Claimed | Over-claimed by | Use cases |
|---|---|---|---|---|
| PL01 Shared-services tickets handled by people | 1,036,800 | 1,163,520 | 126,720 | UC05, UC08 |

## Pipeline (capacity 16 team-weeks, 14 used above the cut line)

| Rank | Use case | Claim | Confidence | Effort (weeks) | Score | Tier | Cut line |
|---|---|---|---|---|---|---|---|
| 1 | UC09 Visual quality inspection | 480,000 | 0.6 | 14 | 20,571 | 3 | above |
| 2 | UC11 Supplier risk summariser | 150,000 | 0.5 | 6 | 12,500 | 3 | below |
| - | UC12 Marketing content generator | not ready to rank: benefit owner | | | | | |
