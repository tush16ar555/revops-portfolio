-- 06 Seller productivity, one row per seller and quarter employed.
SET search_path = analysis, revops;
CREATE OR REPLACE VIEW v_seller_quarter AS
WITH base AS (
  SELECT k.quarter_id, q.start_date, q.end_date, s.seller_id, s.seller_name, t.segment, k.quota_usd, k.ramp_factor,
         s.hire_date, s.end_date AS left_date,
         -- working share of the quarter, cut at the as-of date for the live quarter
         (least(q.end_date, coalesce(s.end_date,q.end_date), DATE '2026-10-28')-greatest(q.start_date,s.hire_date)+1)/7.0 AS weeks_worked
  FROM quotas k JOIN quarters q USING (quarter_id) JOIN sellers s USING (seller_id) JOIN teams t USING (team_id)),
act AS (
  SELECT b.quarter_id, b.seller_id, count(*) AS activities, count(*) FILTER (WHERE a.activity_type='meeting') AS meetings,
         count(*) FILTER (WHERE a.lead_id IS NOT NULL) AS lead_activities
  FROM base b JOIN activities a ON a.seller_id=b.seller_id AND a.activity_at>=b.start_date AND a.activity_at<b.end_date+1 GROUP BY 1,2),
cl AS (
  SELECT quarter_id, seller_id, count(*) FILTER (WHERE status='won') AS won, count(*) AS closed,
         sum(amount_usd) FILTER (WHERE status='won') AS bookings_usd, sum(list_price_usd) FILTER (WHERE status='won') AS list_usd
  FROM v_closed GROUP BY 1,2),
op AS (   -- open deals carried at the last snapshot of the quarter
  SELECT quarter_id, seller_id, count(*) AS open_deals, sum(amount_usd) AS open_usd FROM pipeline_snapshots p
  WHERE snapshot_date=(SELECT max(snapshot_date) FROM pipeline_snapshots x WHERE x.quarter_id=p.quarter_id) GROUP BY 1,2)
SELECT b.quarter_id, b.seller_id, b.seller_name, b.segment, b.hire_date, b.left_date, b.quota_usd, b.ramp_factor, b.weeks_worked,
       coalesce(c.bookings_usd,0) AS bookings_usd, coalesce(c.bookings_usd,0)/nullif(b.quota_usd,0) AS attainment,
       coalesce(c.won,0) AS won, coalesce(c.closed,0) AS closed, 1-c.bookings_usd/nullif(c.list_usd,0) AS discount_rate,
       coalesce(a.activities,0) AS activities, coalesce(a.meetings,0) AS meetings, coalesce(a.lead_activities,0) AS lead_activities,
       a.activities/nullif(b.weeks_worked,0) AS activities_per_week, coalesce(o.open_deals,0) AS open_deals, coalesce(o.open_usd,0) AS open_usd
FROM base b LEFT JOIN cl c USING (quarter_id,seller_id) LEFT JOIN act a USING (quarter_id,seller_id) LEFT JOIN op o USING (quarter_id,seller_id);
SELECT quarter_id, seller_name, segment, round(ramp_factor,2) AS ramp, round(quota_usd) AS quota, round(bookings_usd) AS booked,
       round(attainment,2) AS att, won, closed, round(activities_per_week,1) AS act_wk, open_deals
FROM v_seller_quarter ORDER BY quarter_id, segment, seller_name;
