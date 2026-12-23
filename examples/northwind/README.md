# Northwind, chapter 3 of 6: is it worth it?

Northwind Group (fictional bank and insurer) runs eight AI use cases. Six tools look at the same eight, each using
what the others produced, as of 2026-11-30. Synthetic data.

- **Takes:** task volumes from the usage log and run costs from the gateway's bill.
- **Finds:** business cases claim EUR 489,000 a year; EUR 444,286 is measured, and Finance has signed off EUR 52,254 so far.
- **Gives:** value measured against a control group, to chapter 6 and the board page.

Try it in the browser: [Is it worth it?](https://flam7791.github.io/ai-value-realisation/)

| Chapter | Question | Repository |
|---|---|---|
| 1 | What do the models cost, and what leaves the building? | [governed-llm-gateway](https://github.com/flam7791/governed-llm-gateway) |
| 2 | Do people use it? | [ai-adoption-tracker](https://github.com/flam7791/ai-adoption-tracker) |
| 3 | Is it worth it? | this one |
| 4 | Is it allowed? | [ai-act-readiness](https://github.com/flam7791/ai-act-readiness) |
| 5 | Is it under control? | [bank-agent-control-tower](https://github.com/flam7791/bank-agent-control-tower) |
| 6 | Do our own rules work? | [policy-controls-lifecycle](https://github.com/flam7791/policy-controls-lifecycle) |

The board reads all six on [one page](https://flam7791.github.io/governed-ai-platform/). These files are
written by [run_case.py](https://github.com/flam7791/governed-ai-platform/blob/main/northwind/run_case.py), and
its CI fails if two tools contradict each other. Do not edit them by hand.
