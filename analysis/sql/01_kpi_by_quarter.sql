-- 01 Headline KPIs, one row per quarter. KPI numbers refer to foundation/KPI_DICTIONARY.md.
CREATE SCHEMA IF NOT EXISTS analysis;
SET search_path = analysis, revops;
CREATE OR REPLACE VIEW v_kpi_quarter AS
WITH closed AS (          -- KPIs 1, 6, 8, 9: deals grouped by the quarter they closed in
  SELECT q.quarter_id,
         count(*) FILTER (WHERE d.status='won')  AS won,
         count(*) FILTER (WHERE d.status='lost') AS lost,
         coalesce(sum(d.amount_usd) FILTER (WHERE d.status='won'),0) AS bookings_usd,
         sum(d.list_price_usd) FILTER (WHERE d.status='won') AS won_list_usd,
         sum(d.cost_usd)       FILTER (WHERE d.status='won') AS won_cost_usd,
         percentile_cont(0.5) WITHIN GROUP (ORDER BY d.close_date-d.created_date) FILTER (WHERE d.status='won') AS median_cycle_days
  FROM quarters q LEFT JOIN deals d ON d.status<>'open' AND d.close_date BETWEEN q.start_date AND q.end_date
  GROUP BY 1),
created AS (              -- KPI 4: latest deal value by the quarter the deal was created in
  SELECT q.quarter_id, count(d.*) AS deals_created, sum(d.amount_usd) AS pipeline_created_usd
  FROM quarters q LEFT JOIN deals d ON d.created_date BETWEEN q.start_date AND q.end_date GROUP BY 1),
snap AS (                 -- open pipeline as it looked on the snapshot days
  SELECT p.quarter_id, p.week_of_quarter AS w,
         sum(p.amount_usd) AS open_usd,
         sum(p.amount_usd) FILTER (WHERE p.expected_close_date<=q.end_date) AS due_usd
  FROM pipeline_snapshots p JOIN quarters q USING (quarter_id) GROUP BY 1,2),
won4 AS (                 -- bookings already in by the week-4 snapshot
  SELECT q.quarter_id, coalesce(sum(d.amount_usd),0) AS usd
  FROM quarters q LEFT JOIN deals d ON d.status='won' AND d.close_date BETWEEN q.start_date AND q.start_date+27 GROUP BY 1)
SELECT q.quarter_id, q.status, q.company_target_usd AS target_usd, c.bookings_usd,
       c.bookings_usd/q.company_target_usd AS attainment,
       c.bookings_usd-q.company_target_usd AS gap_usd,
       c.won, c.lost, c.won::numeric/nullif(c.won+c.lost,0) AS win_rate,
       c.bookings_usd/nullif(c.won,0) AS avg_deal_usd,
       c.won_list_usd/nullif(c.won,0) AS avg_list_usd,
       1-c.bookings_usd/nullif(c.won_list_usd,0) AS discount_rate,
       1-c.won_cost_usd/nullif(c.bookings_usd,0) AS gross_margin,
       c.median_cycle_days, r.deals_created, r.pipeline_created_usd,
       s1.open_usd AS open_wk1_usd, s4.open_usd AS open_wk4_usd, s4.due_usd AS due_wk4_usd,
       (SELECT max(open_usd) FROM snap s WHERE s.quarter_id=q.quarter_id) AS peak_open_usd,
       s4.due_usd/nullif(q.company_target_usd-w.usd,0) AS coverage_wk4   -- KPI 5
FROM quarters q JOIN closed c USING (quarter_id) JOIN created r USING (quarter_id) JOIN won4 w USING (quarter_id)
LEFT JOIN snap s1 ON s1.quarter_id=q.quarter_id AND s1.w=1
LEFT JOIN snap s4 ON s4.quarter_id=q.quarter_id AND s4.w=4;
SELECT * FROM v_kpi_quarter ORDER BY quarter_id;
