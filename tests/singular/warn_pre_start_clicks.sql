-- Observability warning: clicks logged before campaign scheduled start_date (expected: 368 rows)
SELECT click_id, campaign_id, click_date, cost_inr
FROM fct_ad_clicks
WHERE is_pre_start = 1;
