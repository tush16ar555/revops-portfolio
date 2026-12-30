# Tallowmere Systems: data schema (v1, fixed)

Tallowmere Systems is a fictional B2B company selling field-service scheduling software. All data is generated.
Column types, keys and constraints: [`../data/schema.sql`](../data/schema.sql). One CSV per table: `data/<table>.csv`, UTF-8, header row, empty = NULL, dates `YYYY-MM-DD`, timestamps `YYYY-MM-DD HH:MM:SS`, money in USD, percentages as fractions (0.15 = 15%).

**Do not open `foundation/sealed/`** (generator, planted-problem settings, live-quarter outcomes) until your analysis is final.
**Do not report numbers until `data/READY.md` exists.**

## Dates and quarters

- Calendar quarters. IDs look like `2026Q3`.
- 8 closed quarters: 2024Q4 (from 2024-10-01) to 2026Q3 (to 2026-09-30).
- **Live quarter: 2026Q4** (2026-10-01 to 2026-12-31).
- **Data as-of date: 2026-10-28**, end of day = week 4 of the live quarter. Nothing later is recorded, except future `close_date` / `expected_close_date` on open deals. Renewals appear only once due.
- "Last quarter" in the leadership question = **2026Q3**.
- Snapshot for week w (1–13) is taken at end of day `start_date + 7*w - 1`, capped at the quarter end. The week-4 snapshot is what a week-4 forecast may use. 108 snapshots: 8 x 13 closed + 4 live.
- Later live-quarter weeks (5, 6, and the final result) are released to `data/live_releases/` when the forecast has been submitted.

## Stages (`stage_id`)

| stage_id | Name | Forecast category | Exit criterion |
|---|---|---|---|
| S1 | Discovery | Pipeline | Need, budget range and contact confirmed |
| S2 | Solution Fit | Pipeline | Demo done, fit confirmed by the buyer |
| S3 | Proposal | Best case | Written proposal reviewed with the decision maker |
| S4 | Negotiation | Commit | Terms agreed, contract out |
| S5 | Closed Won | Closed won | Signed |
| S6 | Closed Lost | Not forecasted | Lost, with `lost_reason` |

Stages run in order with no skips or backward moves. A deal can go to S6 from any of S1–S4.

## Tables

| Table | One row per | Rows | Key |
|---|---|---|---|
| quarters | quarter | 9 | quarter_id |
| teams | team (one per segment) | 3 | team_id |
| products | product | 3 | product_id |
| sellers | seller, including leavers | 13 (12 active) | seller_id |
| quotas | seller x quarter employed | 108 | seller_id, quarter_id |
| campaigns | paid or planned campaign x quarter | 108 | campaign_id |
| leads | lead | 8,069 | lead_id |
| accounts | company | 2,311 | account_id |
| contacts | person | 4,367 | contact_id |
| deals | new-business deal | 2,809 | deal_id |
| deal_stage_history | deal x stage visited, incl. S5/S6 | 9,983 | deal_id, stage_seq |
| pipeline_snapshots | open deal x snapshot | 22,815 | snapshot_date, deal_id |
| activities | logged activity | 35,884 | activity_id |
| renewals | annual renewal that came due | 880 | renewal_id |
| applicants | seller-role applicant | 600 | applicant_id |

## Column notes

**Values**
- `segment`: `SMB`, `Mid-Market`, `Enterprise`. Each team covers one segment.
- `source` (leads, deals, campaigns, `renewals.original_source`): `Organic Search`, `Paid Search`, `Paid Social`, `Webinar`, `Content Syndication`, `Partner Referral`, `Events`, `Outbound`.
- `region`: `North America`, `EMEA`, `APAC`.
- `leads.status`: `new`, `working`, `disqualified`, `converted`. Converted = a deal exists with that `lead_id`.
- `activity_type`: `call`, `email`, `meeting`.
- `renewals.outcome`: `renewed`, `expanded`, `contracted`, `churned` (churned = `arr_after_usd` 0).
- `applicants.source`: `Job Board`, `Referral`, `Recruiter`, `Careers Page`. `final_status`: `rejected_screen`, `rejected_interview`, `offer_declined`, `hired`, `in_process`.
- `deals.lost_reason`: `No decision`, `Price`, `Competitor`, `Poor fit`, `Timing`; NULL unless lost.

**deals**
- `amount_usd` = first-year contract value = `list_price_usd * (1 - discount_pct)`. `cost_usd` = product cost rate x list price. `gross_margin_pct = (amount_usd - cost_usd) / amount_usd`, so margin falls as discount rises and differs by product.
- `close_date` = actual date when won or lost; the seller's current expected date when open (it can be in the past if nobody updated it).
- `seller_id` = current or final owner. Bookings credit goes to the final owner on `close_date`.
- `lead_id` is NULL for deals sellers sourced themselves (`source` = `Outbound`).
- `segment` equals the account's segment.

**pipeline_snapshots**: open deals only, showing stage, amount, owner and expected close as believed that day. For any deal, `amount_usd` changes when it reaches Proposal, so do not use `deals.amount_usd` as a predictor in a backtest: use the snapshot.

**deal_stage_history**: `exited_date` is NULL for the current stage and for S5/S6. `entered_date` of S5/S6 = `close_date`.

**sellers**: `end_date` NULL = active. `target_variable_usd` = annual on-target commission. `applicant_id` is set only for sellers hired inside the data window.

**quotas**: bookings quota for the quarter after ramp. `ramp_factor` is below 1 in a new seller's first quarters. `quota_usd = full quota x ramp_factor x share of quarter employed`.

**quarters.company_target_usd**: leadership's bookings target, separate from the sum of quotas.

**leads**: `first_response_at` NULL = never contacted. MQL = marketing qualified, SQL = accepted by sales.

**activities**: exactly one of `lead_id` / `deal_id` is set.

**renewals**: `deal_id` is NULL for customers won before 2024-10-01.

## Extra file for the CRM thread

`data/crm_import_messy.csv`: open deals as a flat, deliberately dirty import (company, contact, deal and owner on each row), with a `source_row` number. The error key stays in `sealed/` until your audit is done. Clean reference = `deals`, `accounts`, `contacts`.

## Standard definitions

- Bookings for a quarter = sum of `amount_usd` where `status='won'` and `close_date` in the quarter.
- Pipeline for a quarter at a snapshot = sum of snapshot `amount_usd` where `expected_close_date` <= quarter end.
- Pipeline created = sum of `amount_usd` by `created_date`.
- Win rate = won / (won + lost), by `close_date`. State if you use created-date cohorts instead.

Loading: `psql -d <db> -f data/load.sql` from the `data/` folder (arrives with the CSVs).

See also "Things to know before you query" in `data/READY.md`.
