# Forecast test: method, fixed before the data arrived

Tallowmere Systems is a fictional company and all its data is generated.
This file was written on 2026-12-30, after the schema was published and before any CSV existed. Later changes are listed at the bottom.

**What is forecast.** Total new-business bookings for a quarter: `amount_usd` of won deals with `close_date` in the quarter.

**When.** At the end of week 4 of 2025Q4, 2026Q1, 2026Q2 and 2026Q3. Each forecast uses that day's snapshot, activities up to that day, deals won up to that day, and learns only from quarters that had already closed.

| Method | Forecast |
|---|---|
| Stage-weighted pipeline (baseline 1) | Booked so far, plus each open deal expected to close by quarter end times the past win rate of its stage. Past win rate = won / all finished deals that had reached that stage, for deals finished before the quarter began. |
| Historical run rate (baseline 2) | Mean bookings of the previous four closed quarters. |
| Logistic regression | Booked so far, plus each open deal times its modelled chance of being won by quarter end, plus the past average booked from deals created after week 4 and won in the same quarter. |

**Logistic regression.** One row per open deal in the week-4 snapshot of each earlier quarter. Outcome: won by that quarter's end. Inputs are the five in the plan: deal age, stage, source, size (log of snapshot amount) and recent activity (log of activities in the last 28 days). Standard L2 penalty, C = 1, no tuning.

**Measures.** Percentage error = (forecast - actual) / actual. Accuracy is the mean absolute percentage error (MAPE) over the four quarters. Direction is the mean signed error.

**Decision rule.** Recommend the model only if its MAPE is lower than both baselines and it is closer than the better baseline in at least three of the four quarters. Otherwise recommend the better baseline.

**Known limit.** Four quarters is a small test. A small difference in MAPE is not evidence that one method is better.

## Changes after the data arrived

- The method, inputs and decision rule did not change.
- Five alternative versions were added after the results were seen. The notebook labels them, and they do not count towards the decision.
- The live-quarter range (90% prediction interval from the last four quarters) was chosen after the backtest and before the outcome was released.
