-- 09 Seller hiring, from application to first closed deal.
SET search_path = analysis, revops;
CREATE OR REPLACE VIEW v_recruit AS
SELECT a.*, t.segment, s.seller_id, s.end_date AS left_date,
       -- first win credited to them after they started
       (SELECT min(close_date) FROM deals d WHERE d.seller_id=s.seller_id AND d.status='won' AND d.close_date>=s.hire_date) AS first_win_date
FROM applicants a JOIN teams t USING (team_id) LEFT JOIN sellers s USING (applicant_id);
CREATE OR REPLACE VIEW v_recruit_funnel AS
SELECT source, segment, count(*) AS applied, count(screened_date) AS screened, count(interviewed_date) AS interviewed,
       count(offered_date) AS offered, count(accepted_date) AS accepted, count(start_date) AS started, count(first_win_date) AS first_win
FROM v_recruit GROUP BY GROUPING SETS ((1),(2),());
SELECT * FROM v_recruit_funnel ORDER BY source NULLS LAST, segment NULLS LAST;
SELECT final_status, count(*) FROM applicants GROUP BY 1 ORDER BY 2 DESC;
CREATE OR REPLACE VIEW v_recruit_days AS
SELECT step, count(days) AS n, percentile_cont(0.5) WITHIN GROUP (ORDER BY days) AS median_days, max(days) AS max_days
FROM v_recruit CROSS JOIN LATERAL (VALUES ('1 apply to screen',screened_date-applied_date),('2 screen to interview',interviewed_date-screened_date),
  ('3 interview to offer',offered_date-interviewed_date),('4 offer to accept',accepted_date-offered_date),('5 accept to start',start_date-accepted_date),
  ('6 start to first win',first_win_date-start_date),('7 apply to first win',first_win_date-applied_date)) x(step,days) GROUP BY 1;
SELECT * FROM v_recruit_days ORDER BY 1;
SELECT applicant_id, source, segment, applied_date, start_date, first_win_date, left_date FROM v_recruit WHERE seller_id IS NOT NULL ORDER BY start_date;
