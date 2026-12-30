# Why did Tallowmere miss target with a record pipeline?

**Tallowmere Systems is a simulated company, and all of its data is generated.** Nothing here describes real revenue or a real client. The project shows how I would run sales operations and answer a hard question from leadership.

> "We had record pipeline last quarter and still missed target. Why, and what should we change?"

**Answer:** in a simulated company, Q3 2026 missed by $425K. Only 3.9% of the pipeline created that quarter was won in it, which is normal, and four problems cut what did close. The first fix is to answer small-business leads the same day.

## Start here

1. **[Leadership memo](story/leadership_memo.pdf)** (two pages)
2. **[Dashboard](https://claude.ai/artifact/CoWWGLTUJ5vd7rexQVxMvt)**: pipeline, conversion, seller productivity and quota
3. **Walkthrough video** (five minutes): *link to come* <!-- UPDATE: add the recording link -->
4. **[Slides](https://claude.ai/artifact/SeW6x5kE5Lzb4CwofFdBWY)** (five)

## What I found

| Problem | What changed | Estimated effect on Q3 bookings (90% range) |
|---|---|---|
| Slow replies to SMB leads | From 5 to 29 hours in January 2026 | $157K ($34K to $274K) |
| Enterprise deals stuck in Solution Fit | From 38 to 72 days since April | $172K (-$279K to $589K) |
| Weak Events deals | Win rate from 31% to 14% since April | $206K ($98K to $319K) |
| Higher discounts | From 9.5% to 11.7% since July | $61K (-$5K to $152K) |

The estimates overlap, so they can't be added up. They show what changed at the same time, not proof of cause.

**Forecast.** A simple average of the last four quarters beat a logistic regression model (2.6% average error against 17%), so I recommended the average. It forecast $2.60M for Q4 2026. The simulated quarter closed at $2.46M, so the forecast was 5.5% too high and inside its range.

## Did I find the right problems?

The data was generated with problems planted at random sizes. The settings stayed sealed until the memo was final.

**Partly.** Six problems were active. The memo found two, got two partly right and missed two. It also correctly ruled out a seventh, which had been set to zero.

| Planted problem | Result | Memo estimate for Q3 | True average effect |
|---|---|---|---|
| Slow replies to SMB leads | Found | $157K | $140K |
| Weak Events deals | Found | $206K | $165K |
| Enterprise trouble | Partly found: the delay was right, but a drop in win rate was missed | $172K | **$352K** |
| Higher discounts | Partly found: planted in Enterprise only, but the memo said all segments | $61K | $46K |
| Higher churn among Events customers | **Missed** | None | $0 |
| Two sellers who update close dates late | **Missed** | None | $0 |

- **Enterprise was the largest cause, and the memo ranked it second.** It put SMB first because that evidence was firmer, and it understated what Enterprise was worth.
- **The two misses did not affect Q3 bookings.** They would matter for renewals and for trust in close dates.
- **The puzzle was chosen.** The generator drew random companies until one had record pipeline and a missed target. This was the 270th.

True effects are averages over 1,000 reruns of the generator, accurate to about $40K either way. They overlap, so they don't add up. The memo was [locked before the settings were opened](story/MEMO_FINAL.md) and has not been changed since. The [full comparison](story/PLANTED_VS_FOUND.md) has the details, and the generator and settings are in [foundation/sealed](foundation/sealed/).

## The work

| Skill | What to look at |
|---|---|
| Business question, KPIs and data model | [Brief](foundation/BRIEF.md), [KPI dictionary](foundation/KPI_DICTIONARY.md), [schema](foundation/SCHEMA.md) |
| SQL | [Twelve query files](analysis/sql/) and [findings](analysis/FINDINGS.md) |
| Forecasting | [Notebook](forecast/sales_forecast.ipynb) and [method](forecast/METHOD.md) |
| Pipeline reviews | Weeks [4](forecast/weekly_review_week4.md), [5](forecast/weekly_review_week5.md) and [6](forecast/weekly_review_week6.md), [monthly forecast](forecast/monthly_forecast_october.md), [quarterly close](forecast/quarterly_close_2026Q4.md) |
| Spreadsheet modeling and incentives | [Commission model](commission/commission_model.xlsx) and [findings](commission/FINDINGS.md) |
| Recruitment funnel | [Hiring note](analysis/RECRUITMENT_NOTE.md) |
| CRM | [CRM build](crm/README.md). See its status below |
| Decisions and assumptions | [Decision log](story/decision_log.md) |

<!-- UPDATE: CRM status. Keep this in step with crm/README.md. -->
### CRM status

The CRM is **live in a HubSpot test account**: the deal pipeline and fields, 276 cleaned deals, five workflows, three stage rules, required fields for each stage and a hygiene dashboard with three reports. The [CRM build](crm/README.md) has screenshots.

- **Import cleanup:** I imported 300 raw deals and cleaned them to 276. Every field was read back from HubSpot and matched. Deals failing a hygiene rule fell from 35.7% to 4.3%. That misses the 2% target, because the last 12 deals need answers from sellers.
- **Workflows:** all 23 test scenarios pass in HubSpot, one of them after a time zone fix. The tests used 4-minute waits, so the real waits of 1 to 90 days have not run to the end. The workflows act only on new records, not the imported ones.
- **Designed but not set up:** permissions, goals and forecast categories.
<!-- END UPDATE: CRM status -->

## Run it

You need PostgreSQL 14 or later and Python 3 with pandas, scipy, psycopg2, scikit-learn, matplotlib, openpyxl and Jupyter. From this folder:

```
# 1. Load the data and check it (all 20 checks should say PASS)
createdb revops
cd data
psql -d revops -f load.sql
psql -d revops -f reconcile.sql

# 2. Run the analysis, then write the dashboard files
cd ../analysis/sql
for f in 0*.sql 10_*.sql; do psql -d revops -f "$f"; done
cd ../tableau
psql -d revops -f ../sql/11_extracts.sql

# 3. Size the causes (expects a local "postgres" user)
cd ../..
python3 analysis/python/size_causes.py analysis/causes.json

# 4. Check the commission workbook against the data
python3 commission/verify.py data commission/commission_model.xlsx
```

The forecast is in `forecast/sales_forecast.ipynb`.

A test run on a new database, from a copy of this folder, passed all 20 data checks. It gave exactly the same 12 dashboard files and cause estimates. The forecast notebook ran without errors, and every commission total matched.

## Limits

- The data is simulated, so no result shows that a change would work in a real company.
- Costs in the memo are assumptions. The [decision log](story/decision_log.md) shows how each was calculated.
- The forecast was tested on four quarters, which is a small test.

## How this was made

I built this project with Claude, an AI assistant, which wrote much of the code, analysis and text. <!-- UPDATE: Tushardas, say here what you decided, checked and changed yourself. -->
