-- 00 Data checks. Every row should show bad_rows = 0; anything else is explained in FINDINGS.md.
SET search_path = revops;
SELECT 'won or lost deal closing after the as-of date' AS check_name, count(*) AS bad_rows
  FROM deals WHERE status <> 'open' AND close_date > DATE '2026-10-28'
UNION ALL SELECT 'deal closed before it was created', count(*) FROM deals WHERE status <> 'open' AND close_date < created_date
UNION ALL SELECT 'status does not match stage', count(*) FROM deals
  WHERE (status='won') <> (stage_id='S5') OR (status='lost') <> (stage_id='S6')
UNION ALL SELECT 'amount does not equal list x (1 - discount)', count(*) FROM deals
  WHERE abs(amount_usd - list_price_usd*(1-discount_pct)) > 1
UNION ALL SELECT 'lost deal without a reason, or reason on another deal', count(*) FROM deals
  WHERE (status='lost') <> (lost_reason IS NOT NULL)
UNION ALL SELECT 'last history stage differs from the deal stage', count(*) FROM deals d
  JOIN (SELECT DISTINCT ON (deal_id) deal_id, stage_id FROM deal_stage_history ORDER BY deal_id, stage_seq DESC) h USING (deal_id)
  WHERE h.stage_id <> d.stage_id
UNION ALL SELECT 'deal without any stage history', count(*) FROM deals d
  WHERE NOT EXISTS (SELECT 1 FROM deal_stage_history h WHERE h.deal_id=d.deal_id)
UNION ALL SELECT 'deal segment differs from account segment', count(*) FROM deals d JOIN accounts a USING (account_id) WHERE a.segment<>d.segment
UNION ALL SELECT 'converted lead without a deal, or deal on another lead', count(*) FROM leads l LEFT JOIN deals d USING (lead_id)
  WHERE (l.status='converted') <> (d.deal_id IS NOT NULL)
UNION ALL SELECT 'lead answered before it arrived', count(*) FROM leads WHERE first_response_at < created_at
UNION ALL SELECT 'win credited to a seller after they left', count(*) FROM deals d JOIN sellers s USING (seller_id)
  WHERE d.status='won' AND d.close_date > s.end_date
UNION ALL SELECT 'renewal value grows on a churned row', count(*) FROM renewals WHERE (outcome='churned') <> (arr_after_usd=0);
