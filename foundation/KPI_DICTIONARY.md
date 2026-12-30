# KPI dictionary

Twelve KPIs. Table and column names follow [SCHEMA.md](SCHEMA.md). "Period" is a quarter unless stated.

| # | KPI | Formula | Source | Owner | Reviewed |
|---|---|---|---|---|---|
| 1 | Bookings | Sum of `amount_usd` for deals with `status='won'` and `close_date` in the period | deals | VP Sales | Weekly |
| 2 | Target attainment | Bookings / `company_target_usd` | deals, quarters | VP Sales | Weekly |
| 3 | Quota attainment | Seller's bookings / seller's `quota_usd` | deals, quotas | Team managers | Monthly |
| 4 | Pipeline created | Sum of `amount_usd` for deals with `created_date` in the period | deals | Marketing and Sales | Weekly |
| 5 | Pipeline coverage | Snapshot pipeline due in the quarter / (target - bookings so far) | pipeline_snapshots, deals, quarters | Sales Operations | Weekly |
| 6 | Win rate (count) | Won / (won + lost), by `close_date` | deals | Team managers | Monthly |
| 7 | Stage conversion | Deals that entered the next stage / deals that entered this stage, by created-date cohort | deal_stage_history | Sales Operations | Monthly |
| 8 | Sales cycle | Median days from `created_date` to `close_date`, won deals | deals | Sales Operations | Monthly |
| 9 | Average deal size | Bookings / won deals. Show average discount beside it | deals | Finance | Monthly |
| 10 | Lead response time | Median hours from `created_at` to `first_response_at`, plus % never contacted | leads | Marketing Operations | Weekly |
| 11 | Forecast error | (Forecast - actual) / actual, from the week-4 forecast. Average the absolute values for accuracy and the signed values for bias | forecast output, deals | Sales Operations | Quarterly |
| 12 | Gross revenue retention | Sum of min(`arr_after_usd`, `arr_before_usd`) / sum of `arr_before_usd`, by `due_date` | renewals | Customer Success | Quarterly |

## Pipeline hygiene rate

This supports KPI 5 and is the CRM build's pass mark. It is the share of open deals that fail at least one rule. Target: below 2%.

- No owner, or an owner who has left
- No amount, or an amount of zero
- Expected close date missing or in the past
- No activity in the last 30 days
- Stage missing or not in the pipeline
- Duplicate of another open deal

## Common traps

- **Cohorts need time.** Recent created-date cohorts still have open deals. Compare only cohorts old enough to have closed, or cap every cohort at the same age.
- **Lost deals close at different speeds from won deals**, so win rate by `close_date` can move when the mix changes.
- **Averages of rates mislead.** Add up the numerators and denominators first.
- **`deals.amount_usd` is the latest value.** Use snapshots for anything "as it looked then".
- **Ramp.** Compare new sellers on `quota_usd`, which already includes ramp.
