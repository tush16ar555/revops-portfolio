-- 10 Why 2026Q3 missed target. Each block tests one candidate cause and sizes it in Q3 bookings.
-- Cut dates (Jan, Apr, Jul 2026) were chosen after looking at the monthly series, so treat p-values as descriptive.
SET search_path = analysis, revops;

-- A. When does new pipeline pay? Share of each quarter's created pipeline won inside the same quarter, and the Enterprise share.
CREATE OR REPLACE VIEW v_pipeline_timing AS
SELECT q.quarter_id, sum(d.amount_usd) AS created_usd,
       coalesce(sum(d.amount_usd) FILTER (WHERE d.status='won' AND d.close_date<=q.end_date),0) AS won_same_quarter_usd,
       sum(d.amount_usd) FILTER (WHERE d.segment='Enterprise') AS enterprise_usd,
       sum(d.amount_usd) FILTER (WHERE d.source='Events') AS events_usd
FROM quarters q JOIN deals d ON d.created_date BETWEEN q.start_date AND q.end_date GROUP BY 1;
SELECT quarter_id, created_usd, won_same_quarter_usd, round(won_same_quarter_usd/created_usd,3) AS same_q_share,
       round(enterprise_usd/created_usd,3) AS ent_share, round(events_usd/created_usd,3) AS events_share FROM v_pipeline_timing ORDER BY 1;

-- B. Events: deals created since April 2026 against earlier Events deals and other sources over the same months.
-- Carried-over deals are left out.
CREATE OR REPLACE VIEW v_events_test AS
SELECT CASE WHEN source='Events' THEN 'Events' ELSE 'Other sources' END AS grp,
       CASE WHEN created_date>='2026-04-01' THEN 'Created since Apr 2026' ELSE 'Created Oct 2024 to Mar 2026' END AS period,
       count(*) AS created, count(*) FILTER (WHERE status='won') AS won, count(*) FILTER (WHERE status<>'open') AS closed,
       sum(amount_usd) FILTER (WHERE status='won') AS won_usd,
       count(*) FILTER (WHERE status<>'open' AND close_date BETWEEN '2026-07-01' AND '2026-09-30') AS closed_q3,
       count(*) FILTER (WHERE status='won' AND close_date BETWEEN '2026-07-01' AND '2026-09-30') AS won_q3
FROM deals WHERE created_date>='2024-10-01' GROUP BY 1,2;
SELECT *, round(won::numeric/closed,3) AS win_rate FROM v_events_test ORDER BY 1,2;

-- C. SMB lead response. Months with less than 45 days to convert are left out.
CREATE OR REPLACE VIEW v_smb_response AS
SELECT date_trunc('month',l.created_at)::date AS month, CASE WHEN l.segment='SMB' THEN 'SMB' ELSE 'Mid-Market and Enterprise' END AS grp,
       count(*) AS leads, count(*) FILTER (WHERE d.created_date<=l.created_at::date+45) AS deals_45d,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY extract(epoch FROM first_response_at-created_at)/3600) AS median_hours,
       bool_and(l.created_at::date+45<=DATE '2026-10-28') AS mature
FROM leads l LEFT JOIN deals d USING (lead_id) WHERE l.created_at>='2024-10-01' GROUP BY 1,2;
SELECT grp, month>='2026-01-01' AS since_jan_2026, sum(leads) AS leads, sum(deals_45d) AS deals, round(sum(deals_45d)/sum(leads),4) AS conv
FROM v_smb_response WHERE mature GROUP BY 1,2 ORDER BY 1,2;

-- D. Stage time by the quarter a deal ENTERED the stage. Grouping by exit date hides a slowdown, because stuck deals have not exited.
-- "Long" = more than 50 / 25 / 13 days for Enterprise / Mid-Market / SMB. Only entries old enough to have passed the mark count.
CREATE OR REPLACE VIEW v_stage_stall AS
SELECT d.segment, h.stage_id, q.quarter_id, count(*) AS entered,
       count(*) FILTER (WHERE coalesce(h.exited_date,DATE '2026-10-28')-h.entered_date>lim.days) AS stayed_long
FROM deal_stage_history h JOIN deals d USING (deal_id)
JOIN (VALUES ('Enterprise',50),('Mid-Market',25),('SMB',13)) lim(segment,days) ON lim.segment=d.segment
JOIN quarters q ON h.entered_date BETWEEN q.start_date AND q.end_date
WHERE h.stage_id IN ('S1','S2','S3','S4') AND h.entered_date<=DATE '2026-10-28'-lim.days GROUP BY 1,2,3;
SELECT quarter_id, entered, stayed_long, round(stayed_long::numeric/entered,2) AS share FROM v_stage_stall
WHERE segment='Enterprise' AND stage_id='S2' ORDER BY 1;

-- E. Discount by the quarter a deal was priced (entered Proposal), won, lost and open together.
CREATE OR REPLACE VIEW v_discount_priced AS
SELECT q.quarter_id, d.segment, count(*) AS deals, avg(d.discount_pct) AS avg_discount, sum(d.discount_pct) AS sum_discount,
       count(*) FILTER (WHERE d.discount_pct>=0.2) AS deep
FROM deal_stage_history h JOIN deals d USING (deal_id) JOIN quarters q ON h.entered_date BETWEEN q.start_date AND q.end_date
WHERE h.stage_id='S3' GROUP BY 1,2;
SELECT quarter_id, sum(deals) AS deals, round(sum(sum_discount)/sum(deals),4) AS avg_discount, sum(deep) AS deep FROM v_discount_priced GROUP BY 1 ORDER BY 1;
