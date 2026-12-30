# Tableau view specifications

These rebuild the web dashboard in Tableau Public. The CSVs in this folder are ready to connect. Tableau Public makes anything you publish visible to everyone. The data is generated, so nothing private is exposed, but keep the words "simulated company" in the title.

**Setup.** Connect each CSV as its own data source, without joining them, because they hold different levels of detail. Create a parameter `Quarter` (text, values from `kpi_quarter.quarter_id`, default `2026Q3`). In each source marked "uses Quarter", add a calculated field `[quarter_id] = [Quarter]` and filter to True. Add up numerators and denominators before dividing; never average a rate column.

Colors: SMB `#2a78d6`, Mid-Market `#1baf7a`, Enterprise `#eda100`. Grey for comparison bars.

## 1. Pipeline health

| Sheet | Source | Build |
|---|---|---|
| Pipeline created | pipeline_created | Columns `quarter_id`, rows `SUM(pipeline_usd)`, stacked bar, color `segment` |
| Stuck in Solution Fit | stage_stall | Filter `segment` = Enterprise and `stage_id` = S2. Columns `quarter_id`, rows `SUM([stayed_long])/SUM([entered])` |
| Weekly open pipeline | pipeline_weekly, uses Quarter | Columns `week_of_quarter`, rows `SUM(open_usd)`, stacked bar, color `stage_name` |

## 2. Conversion

| Sheet | Source | Build |
|---|---|---|
| Events win rate | events_test | Rows `grp`, `period`; columns `SUM([won])/SUM([closed])`; label with `SUM(closed)` |
| Win rate | closed_deals | Columns `quarter_id`, rows `SUM([won])/SUM([closed])`, line, color `segment`. Exclude 2026Q4 |
| First reply time | lead_response | Columns `month`, rows `median_hours`, line, color `grp` |
| Leads becoming deals | lead_response | Same, rows `SUM([deals_45d])/SUM([leads])`. Filter `mature` = t |
| Stage conversion | stage_conversion, uses Quarter | Rows `stage_id`, columns `SUM([advanced])/SUM([exits])` |

## 3. Seller productivity

| Sheet | Source | Build |
|---|---|---|
| Seller table | seller_quarter, uses Quarter | Rows `segment`, `seller_name`; measures bookings, won, closed, `SUM([won])/SUM([closed])`, discount, activities per week, open deals |
| Discount when priced | discount_priced | Columns `quarter_id`, rows `SUM([sum_discount])/SUM([deals])`, line, color `segment` |
| Activity | seller_quarter | Columns `quarter_id`, rows `SUM([activities])/SUM([weeks_worked])`, line, color `segment` |

## 4. Quota attainment

| Sheet | Source | Build |
|---|---|---|
| Bookings and target | kpi_quarter | Columns `quarter_id`, rows `SUM(bookings_usd)` as bars. Add `target_usd` to Detail and a reference line per cell |
| Team attainment | seller_quarter | Columns `quarter_id`, rows `SUM([bookings_usd])/SUM([quota_usd])`, line, color `segment`, constant line at 100% |
| Seller attainment | seller_quarter, uses Quarter | Rows `seller_name`, columns `SUM([bookings_usd])/SUM([quota_usd])`, sorted, constant line at 100% |

## Extra: lead sources

`lead_sources`: rows `source` sorted by `revenue_rank`; one bar sheet for `revenue_usd`, one for `gross_retention` labelled with `renewals`.

## Totals to check after building

| Figure | Value |
|---|---|
| Q3 2026 bookings, in kpi_quarter, closed_deals and seller_quarter | $2,555,377.50 |
| Q3 2026 pipeline created | $14,157,604.50 |
| Q3 2026 deals won / closed | 98 / 344 |
