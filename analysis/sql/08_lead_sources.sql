-- 08 Lead sources ranked by revenue won, then by retention at the first renewal.
-- Retention = KPI 12 on each customer's FIRST renewal in the data. Customers won before 2024-10-01 (deal_id NULL)
-- may be on a later renewal, so they are shown apart from customers won inside the window.
SET search_path = analysis, revops;
CREATE OR REPLACE VIEW v_source_rank AS
WITH w AS (
  SELECT source, count(*) FILTER (WHERE status='won') AS won, count(*) AS closed, sum(amount_usd) FILTER (WHERE status='won') AS revenue_usd,
         sum(cost_usd) FILTER (WHERE status='won') AS cost_usd,
         count(*) FILTER (WHERE status='won' AND quarter_id='2026Q3') AS won_last_q,
         sum(amount_usd) FILTER (WHERE status='won' AND quarter_id='2026Q3') AS revenue_last_q
  FROM v_closed GROUP BY 1),
l AS (SELECT source, count(*) AS leads FROM leads GROUP BY 1),
c AS (SELECT source, sum(cost_usd) AS campaign_usd FROM campaigns GROUP BY 1),
r AS (
  SELECT original_source AS source, count(*) AS renewals, sum(arr_before_usd) AS due_usd,
         sum(least(arr_after_usd,arr_before_usd)) AS kept_usd, sum(arr_after_usd) AS net_usd,
         count(*) FILTER (WHERE outcome='churned') AS churned,
         count(*) FILTER (WHERE deal_id IS NOT NULL) AS renewals_new,
         sum(arr_before_usd) FILTER (WHERE deal_id IS NOT NULL) AS due_new_usd,
         sum(least(arr_after_usd,arr_before_usd)) FILTER (WHERE deal_id IS NOT NULL) AS kept_new_usd
  FROM renewals GROUP BY 1)
SELECT w.source, rank() OVER (ORDER BY w.revenue_usd DESC) AS revenue_rank, w.revenue_usd, w.won, w.closed,
       w.won::numeric/w.closed AS win_rate, l.leads, w.revenue_usd/l.leads AS revenue_per_lead, c.campaign_usd,
       w.revenue_usd/nullif(c.campaign_usd,0) AS revenue_per_campaign_usd,
       rank() OVER (ORDER BY r.kept_usd/r.due_usd DESC) AS retention_rank, r.kept_usd/r.due_usd AS gross_retention,
       r.net_usd/r.due_usd AS net_retention, r.renewals, r.churned, r.renewals_new, r.kept_new_usd/nullif(r.due_new_usd,0) AS gross_retention_new,
       w.revenue_usd*r.kept_usd/r.due_usd AS revenue_after_first_renewal
FROM w LEFT JOIN l USING (source) LEFT JOIN c USING (source) LEFT JOIN r USING (source);
SELECT source, revenue_rank, round(revenue_usd) AS revenue, won, round(win_rate,3) AS win_rate, leads, round(revenue_per_lead) AS per_lead,
       round(revenue_per_campaign_usd,1) AS per_campaign_usd, retention_rank, round(gross_retention,3) AS grr, renewals,
       round(gross_retention_new,3) AS grr_new, renewals_new, round(revenue_after_first_renewal) AS after_renewal
FROM v_source_rank ORDER BY revenue_rank;
-- Mix over time
CREATE OR REPLACE VIEW v_source_quarter AS
SELECT q.quarter_id, l.source, l.segment, count(*) AS leads, count(d.deal_id) AS deals, coalesce(sum(d.amount_usd),0) AS pipeline_usd
FROM leads l LEFT JOIN deals d USING (lead_id) JOIN quarters q ON l.created_at::date BETWEEN q.start_date AND q.end_date GROUP BY 1,2,3;
SELECT quarter_id, source, sum(leads) AS leads, sum(deals) AS deals FROM v_source_quarter GROUP BY 1,2 ORDER BY 2,1;
