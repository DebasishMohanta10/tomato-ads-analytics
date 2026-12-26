-- Q3: What is the overall CTR of Boost?
-- Primary: served impressions (clicks / impressions). Sensitivity: viewable CTR & excl. pre-start.
SELECT
    SUM(clicks) AS total_clicks,
    SUM(impressions) AS total_impressions,
    SUM(viewable_impressions) AS total_viewable_impressions,
    ROUND(SUM(clicks) * 100.0 / SUM(impressions), 4) AS ctr_served_pct,
    ROUND(SUM(clicks) * 100.0 / SUM(viewable_impressions), 4) AS ctr_viewable_pct,
    ROUND(SUM(CASE WHEN is_pre_start = 0 THEN clicks ELSE 0 END) * 100.0 /
          SUM(CASE WHEN is_pre_start = 0 THEN impressions ELSE 0 END), 4) AS ctr_excl_prestart_served_pct
FROM fct_campaign_daily;
