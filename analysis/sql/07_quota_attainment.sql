-- 07 Quota attainment (KPI 3) by team, and how evenly it is spread.
SET search_path = analysis, revops;
CREATE OR REPLACE VIEW v_team_quarter AS
SELECT quarter_id, segment, count(*) AS sellers, sum(quota_usd) AS quota_usd, sum(bookings_usd) AS bookings_usd,
       count(*) FILTER (WHERE attainment>=1) AS sellers_at_quota, count(*) FILTER (WHERE ramp_factor<1) AS ramping,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY attainment) AS median_attainment
FROM v_seller_quarter GROUP BY 1,2;
SELECT quarter_id, segment, sellers, ramping, round(quota_usd) AS quota, round(bookings_usd) AS booked,
       round(bookings_usd/quota_usd,2) AS attainment, sellers_at_quota FROM v_team_quarter ORDER BY 2,1;
SELECT v.quarter_id, round(sum(v.quota_usd)) AS total_quota, max(q.company_target_usd) AS company_target,
       round(sum(v.quota_usd)/max(q.company_target_usd),2) AS quota_over_target
FROM v_team_quarter v JOIN quarters q USING (quarter_id) GROUP BY 1 ORDER BY 1;
