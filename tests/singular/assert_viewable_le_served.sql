-- Invariant test: viewable_impressions must never exceed served impressions
SELECT campaign_id, date, impressions, viewable_impressions
FROM fct_campaign_daily
WHERE viewable_impressions > impressions
   OR impressions < 0
   OR viewable_impressions < 0;
