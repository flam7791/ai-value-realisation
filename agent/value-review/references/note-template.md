# Note template

Fill the angle-bracket parts from facts.json. Amounts in `currency`, with thousands separators.

```
DRAFT - for the portfolio office

**To:** AI Portfolio Board
**From:** AI transformation office
**Subject:** AI portfolio value and decisions, as of <as_of>

**Status.** <use_cases> use cases, <live> live: <red> red, <amber> amber, <green> green, <pipeline> in the pipeline. Findings: <high> high, <medium> medium.

**Value.** Claimed: <claimed_annual> a year, after excluding <pool_overclaim_excluded_annual> claimed beyond a benefit pool. Measured, not validated by Finance: run-rate <measured_run_rate_annual> a year (of which <measured_run_rate_by_type_annual.efficiency> is time valued at agreed labour rates), <measured_to_date> to date. Validated by Finance to date: <validated_total_to_date> (<cash_released_to_date> cash released from efficiency, <validated_cost_and_revenue_to_date> cost and revenue). Capacity: <capacity_hours_not_released_to_date> hours freed with no budget released (<capacity_value_not_released_to_date> at the agreed rate); this is capacity, not cash. <if unallocated_shared_kpis: "Not allocated: <run_rate_annual> a year measured on <kpi_id>, claimed by <use_cases>, credited to neither."> Value at risk: <value_at_risk_annual> a year (of which <value_at_risk_by_type_annual.efficiency> is time valued at agreed labour rates). Run cost: <run_per_month> a month.

**Decisions for the board.**
<one block per item in decisions_for_board: the item (use-case ID and name, or pool, or pipeline), why in plain words (high findings, or the reason), then "Options:" and the options as listed>

**Other red use cases.** <red use cases not covered above, with their high findings; or "None.">

**Amber.** <one line per amber use case: ID, name, findings in a few words; omit if none>

**Green.** <count> use cases with no high or medium finding. <if any low finding: "Low findings: <count>.">

**Pipeline.** Capacity <capacity_weeks> team-weeks; above the cut line: <IDs>; below: <IDs>; not ready to rank: <IDs and what is missing>.
```

After the note:

```
---

**Note for the portfolio office (not part of the note):** <anything odd, or "none">

Review it and circulate it yourself if it is right; I have not sent anything.
```
