-- Q7: Which city has the highest CTR?
SELECT
    city,
    rollout_wave,
    SUM(clicks) AS clicks,
    SUM(impressions) AS impressions,
    SUM(viewable_impressions) AS viewable_impressions,
    ROUND(SUM(clicks) * 100.0 / SUM(impressions), 4) AS ctr_served_pct,
    ROUND(SUM(clicks) * 100.0 / SUM(viewable_impressions), 4) AS ctr_viewable_pct
FROM fct_campaign_daily
GROUP BY city, rollout_wave
ORDER BY ctr_served_pct DESC;
