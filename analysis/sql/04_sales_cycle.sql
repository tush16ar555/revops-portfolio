-- 04 Sales cycle (KPI 8) and slippage.
SET search_path = analysis, revops;
CREATE OR REPLACE VIEW v_cycle AS
SELECT q.quarter_id, d.segment, d.status, count(*) AS deals,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY d.close_date-d.created_date) AS median_days,
       percentile_cont(0.9) WITHIN GROUP (ORDER BY d.close_date-d.created_date) AS p90_days
FROM deals d JOIN quarters q ON d.close_date BETWEEN q.start_date AND q.end_date
WHERE d.status<>'open' GROUP BY GROUPING SETS ((1,2,3),(1,3));
SELECT quarter_id, coalesce(segment,'All') AS segment, deals, median_days, p90_days FROM v_cycle WHERE status='won' ORDER BY 2,1;

-- What became of the pipeline that was due in the quarter at the week-4 snapshot, by quarter end?
CREATE OR REPLACE VIEW v_wk4_outcome AS
SELECT p.quarter_id, d.segment, p.stage_id, d.source,
  CASE WHEN d.status='won' AND d.close_date<=q.end_date THEN 'won'
       WHEN d.status='lost' AND d.close_date<=q.end_date THEN 'lost' ELSE 'slipped' END AS result,
  count(*) AS deals, sum(p.amount_usd) AS usd
FROM pipeline_snapshots p JOIN quarters q USING (quarter_id) JOIN deals d USING (deal_id)
WHERE p.week_of_quarter=4 AND q.status='closed' AND p.expected_close_date<=q.end_date GROUP BY 1,2,3,4,5;
SELECT quarter_id, sum(usd) AS due_usd, round(sum(usd) FILTER (WHERE result='won')/sum(usd),3) AS won_share,
       round(sum(usd) FILTER (WHERE result='lost')/sum(usd),3) AS lost_share,
       round(sum(usd) FILTER (WHERE result='slipped')/sum(usd),3) AS slipped_share
FROM v_wk4_outcome GROUP BY 1 ORDER BY 1;
