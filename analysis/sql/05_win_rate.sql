-- 05 Win rate (KPI 6) by any cut, plus loss reasons. Always read the counts: under 30 closed deals is noise.
SET search_path = analysis, revops;
CREATE OR REPLACE VIEW v_closed AS   -- one row per closed deal with the attributes used for cuts
SELECT q.quarter_id, d.deal_id, d.seller_id, d.segment, d.source, p.product_name AS product, d.status, d.lost_reason,
       d.amount_usd, d.list_price_usd, d.discount_pct, d.cost_usd, d.created_date, d.close_date,
       CASE WHEN d.discount_pct<0.05 THEN '0-5%' WHEN d.discount_pct<0.10 THEN '05-10%' WHEN d.discount_pct<0.15 THEN '10-15%'
            WHEN d.discount_pct<0.20 THEN '15-20%' ELSE '20%+' END AS discount_band,
       (SELECT max(stage_id) FROM deal_stage_history h WHERE h.deal_id=d.deal_id AND h.stage_id<'S5') AS furthest_stage
FROM deals d JOIN products p USING (product_id) JOIN quarters q ON d.close_date BETWEEN q.start_date AND q.end_date
WHERE d.status<>'open';
CREATE OR REPLACE VIEW v_win_rate AS
SELECT quarter_id, dim, val, count(*) FILTER (WHERE status='won') AS won, count(*) AS closed,
       sum(amount_usd) FILTER (WHERE status='won') AS bookings_usd
FROM v_closed CROSS JOIN LATERAL (VALUES ('segment',segment),('source',source),('product',product)) x(dim,val)
GROUP BY 1,2,3;
SELECT dim, val, quarter_id, won, closed, round(won::numeric/closed,3) AS win_rate FROM v_win_rate ORDER BY 1,2,3;
CREATE OR REPLACE VIEW v_loss_reason AS
SELECT quarter_id, segment, lost_reason, furthest_stage, count(*) AS deals, sum(amount_usd) AS usd
FROM v_closed WHERE status='lost' GROUP BY 1,2,3,4;
SELECT quarter_id, lost_reason, sum(deals) AS deals, round(sum(deals)/sum(sum(deals)) OVER (PARTITION BY quarter_id),3) AS share
FROM v_loss_reason GROUP BY 1,2 ORDER BY 2,1;
