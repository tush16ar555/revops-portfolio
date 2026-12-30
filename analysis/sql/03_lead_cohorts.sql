-- 03 Lead cohorts by month, source and segment, each judged 150 days after the lead arrived.
SET search_path = analysis, revops;
CREATE OR REPLACE VIEW v_lead_cohort AS
SELECT date_trunc('month',l.created_at)::date AS cohort_month, l.source, l.segment, count(*) AS leads,
       count(*) FILTER (WHERE l.mql_date<=l.created_at::date+150) AS mql,
       count(*) FILTER (WHERE l.sql_date<=l.created_at::date+150) AS sql_accepted,
       count(*) FILTER (WHERE d.created_date<=l.created_at::date+150) AS deals,
       count(*) FILTER (WHERE d.status='won' AND d.close_date<=l.created_at::date+150) AS won,
       coalesce(sum(d.amount_usd) FILTER (WHERE d.status='won' AND d.close_date<=l.created_at::date+150),0) AS won_usd,
       bool_and(l.created_at::date+150<=DATE '2026-10-28') AS mature
FROM leads l LEFT JOIN deals d USING (lead_id) GROUP BY 1,2,3;
SELECT cohort_month, sum(leads) AS leads, round(sum(deals)/sum(leads),3) AS lead_to_deal,
       round(sum(won)/sum(leads),4) AS lead_to_won, sum(won_usd) AS won_usd, bool_and(mature) AS mature
FROM v_lead_cohort GROUP BY 1 ORDER BY 1;

-- KPI 10: response time by month of arrival. Leads from the last 7 days are left out: they may still be answered.
CREATE OR REPLACE VIEW v_lead_response AS
SELECT to_char(created_at,'YYYY"Q"Q') AS quarter_id, segment, count(*) AS leads,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY extract(epoch FROM first_response_at-created_at)/3600) AS median_hours,
       count(*) FILTER (WHERE first_response_at IS NULL) AS never_contacted
FROM leads WHERE created_at<TIMESTAMP '2026-10-22' GROUP BY GROUPING SETS ((1,2),(1));
SELECT * FROM v_lead_response WHERE segment IS NULL ORDER BY 1;

-- Does speed go with conversion? Same source and segment mix is checked in 10_miss_diagnosis.sql.
CREATE OR REPLACE VIEW v_response_band AS
SELECT to_char(l.created_at,'YYYY"Q"Q') AS quarter_id, l.source, l.segment,
  CASE WHEN first_response_at IS NULL THEN '5 never' WHEN first_response_at-created_at<='4 hours' THEN '1 up to 4h'
       WHEN first_response_at-created_at<='24 hours' THEN '2 4-24h' WHEN first_response_at-created_at<='72 hours' THEN '3 1-3 days' ELSE '4 over 3 days' END AS band,
  count(*) AS leads, count(d.deal_id) AS deals
FROM leads l LEFT JOIN deals d USING (lead_id) WHERE l.created_at<TIMESTAMP '2026-09-28' GROUP BY 1,2,3,4;
SELECT band, sum(leads) AS leads, round(sum(deals)/sum(leads),3) AS lead_to_deal FROM v_response_band GROUP BY 1 ORDER BY 1;
