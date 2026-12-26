-- Observability warning: clicks logged between 00:00 and 07:59 IST when zero orders exist (expected: 17,518 rows)
SELECT click_id, campaign_id, click_ts, cost_inr
FROM fct_ad_clicks
WHERE is_offhours_click = 1;
