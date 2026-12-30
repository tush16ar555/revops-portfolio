# Data is ready (v1, final)

Built 2026-12-30. Loaded into PostgreSQL 16 with no key or constraint errors. All 20 checks in `reconcile.sql` pass; the output is in `reconciliation_result.txt`.

Load it: `createdb revops && cd data && psql -d revops -f load.sql && psql -d revops -f reconcile.sql`

## Control totals

Your bookings and pipeline-created figures should match these to the dollar.

| Quarter | Target | Won deals | Bookings | Attainment | Pipeline created |
|---|---|---|---|---|---|
| 2024Q4 | 2,320,000 | 88 | 2,073,845.00 | 89.4% | 8,169,655.00 |
| 2025Q1 | 2,410,000 | 78 | 2,314,955.00 | 96.1% | 9,892,072.00 |
| 2025Q2 | 2,510,000 | 88 | 2,672,574.50 | 106.5% | 9,836,864.00 |
| 2025Q3 | 2,600,000 | 94 | 2,735,924.00 | 105.2% | 10,456,504.50 |
| 2025Q4 | 2,700,000 | 102 | 2,522,158.00 | 93.4% | 11,674,956.50 |
| 2026Q1 | 2,790,000 | 93 | 2,579,657.50 | 92.5% | 9,884,991.00 |
| 2026Q2 | 2,890,000 | 85 | 2,723,543.50 | 94.2% | 12,230,426.00 |
| 2026Q3 | 2,980,000 | 98 | 2,555,377.50 | 85.8% | 14,157,604.50 |
| 2026Q4 (to 28 Oct) | 3,070,000 | 35 | 673,141.50 | 21.9% | 4,350,668.50 |

## Things to know before you query

- **Carried-over deals.** 156 deals were created before 2024-10-01 and appear only because they were still open that day. Keep them in bookings. Leave them out of created-date cohorts, because the ones that closed earlier are missing. Their leads are included too.
- **Discount is 0 before Proposal.** Pricing is set at S3, so compare discounts only among deals that reached Proposal. The amount before S3 is the seller's estimate.
- **Recent cohorts are unfinished.** Enterprise wins take a median of about 140 days, so 2026Q3 cohorts still have many open deals.
- **Few hires.** The recruitment funnel ends in very few hires. Report counts, not hire-rate comparisons.
- **2026Q4 campaign costs** cover spend to 28 October.

## Files

| File | Rows | MD5 (first 10) |
|---|---|---|
| quarters.csv | 9 | `d77598f3bd` |
| teams.csv | 3 | `0de8dd8f00` |
| products.csv | 3 | `1e0228afe9` |
| applicants.csv | 600 | `6627a8aa72` |
| sellers.csv | 13 | `e2d3abba8b` |
| quotas.csv | 108 | `d14edf529e` |
| campaigns.csv | 108 | `7aaecfc9a6` |
| accounts.csv | 2,311 | `dbfd8a959e` |
| contacts.csv | 4,367 | `3b2d8331eb` |
| leads.csv | 8,069 | `b5b0850f54` |
| deals.csv | 2,809 | `460b14a6be` |
| deal_stage_history.csv | 9,983 | `18322fffc7` |
| pipeline_snapshots.csv | 22,815 | `beae65d208` |
| activities.csv | 35,884 | `92e435ab77` |
| renewals.csv | 880 | `51f7be5d9a` |
| crm_import_messy.csv | 300 | `28a0fb9eb0` |
