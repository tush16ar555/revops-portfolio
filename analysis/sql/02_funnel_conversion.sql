-- 02 Stage funnel. KPI 7, by created-date cohort.
-- A cohort is judged at the same age as every other one (90 days), so recent cohorts are not penalised
-- for having had less time. Cohorts younger than 90 days at the as-of date are left out.
SET search_path = analysis, revops;
CREATE OR REPLACE VIEW v_funnel_cohort AS
WITH d AS (
  SELECT d.deal_id, d.segment, d.source, d.created_date,
         to_char(d.created_date,'YYYY"Q"Q') AS cohort_quarter,
         max(CASE h.stage_id WHEN 'S1' THEN 1 WHEN 'S2' THEN 2 WHEN 'S3' THEN 3 WHEN 'S4' THEN 4 WHEN 'S5' THEN 5 END)
           FILTER (WHERE h.entered_date<=d.created_date+90) AS reached
  FROM deals d JOIN deal_stage_history h USING (deal_id)
  WHERE d.created_date BETWEEN DATE '2024-10-01' AND DATE '2026-10-28'-90   -- carried-over deals are incomplete cohorts
  GROUP BY 1,2,3,4)
SELECT cohort_quarter, segment, source, count(*) AS s1,
       count(*) FILTER (WHERE reached>=2) AS s2, count(*) FILTER (WHERE reached>=3) AS s3,
       count(*) FILTER (WHERE reached>=4) AS s4, count(*) FILTER (WHERE reached>=5) AS won
FROM d GROUP BY 1,2,3;
SELECT cohort_quarter, sum(s1) AS created, round(sum(s2)/sum(s1),3) AS s1_s2, round(sum(s3)/sum(s2),3) AS s2_s3,
       round(sum(s4)/sum(s3),3) AS s3_s4, round(sum(won)/sum(s4),3) AS s4_won, round(sum(won)/sum(s1),3) AS created_to_won
FROM v_funnel_cohort GROUP BY 1 ORDER BY 1;

-- The same steps by when the decision was made: of deals leaving a stage in the quarter, the share that advanced.
-- This uses every quarter in full, including the last one.
CREATE OR REPLACE VIEW v_stage_exits AS
SELECT q.quarter_id, d.segment, d.source, h.stage_id, count(*) AS exits,
       count(*) FILTER (WHERE n.stage_id<>'S6') AS advanced,
       sum(h.exited_date-h.entered_date) AS days_in_stage
FROM deal_stage_history h JOIN deals d USING (deal_id)
JOIN deal_stage_history n ON n.deal_id=h.deal_id AND n.stage_seq=h.stage_seq+1
JOIN quarters q ON h.exited_date BETWEEN q.start_date AND q.end_date
GROUP BY 1,2,3,4;
SELECT quarter_id, stage_id, sum(exits) AS exits, round(sum(advanced)/sum(exits),3) AS advance_rate,
       round(sum(days_in_stage)/sum(exits),1) AS avg_days
FROM v_stage_exits GROUP BY 1,2 ORDER BY 2,1;
