-- Mart fact: fct_campaign_daily
-- Grain: (campaign_id, date) — 30,821 rows
-- Combines impressions with aggregated daily clicks, spend, and budget pacing metrics.
DROP TABLE IF EXISTS fct_campaign_daily;
CREATE TABLE fct_campaign_daily AS
WITH daily_clicks AS (
    SELECT
        campaign_id,
        click_date AS date,
        COUNT(*) AS clicks,
        ROUND(SUM(cost_inr), 2) AS spend_inr,
        SUM(is_offhours_click) AS offhours_clicks
    FROM fct_ad_clicks
    GROUP BY campaign_id, click_date
),
keys AS (
    SELECT campaign_id, date FROM stg_ad_impressions
    UNION
    SELECT campaign_id, date FROM daily_clicks
)
SELECT
    k.campaign_id,
    k.date,
    c.restaurant_id,
    c.city,
    c.cuisine,
    c.rollout_wave,
    c.objective,
    CAST(ROUND(julianday(k.date) - julianday('2026-04-06')) AS INTEGER) / 7 + 1 AS dataset_week,
    COALESCE(i.impressions, 0) AS impressions,
    COALESCE(i.viewable_impressions, 0) AS viewable_impressions,
    COALESCE(dc.clicks, 0) AS clicks,
    COALESCE(dc.offhours_clicks, 0) AS offhours_clicks,
    COALESCE(dc.spend_inr, 0.0) AS spend_inr,
    c.daily_budget_inr,
    COALESCE(dc.spend_inr, 0.0) / NULLIF(c.daily_budget_inr, 0) AS budget_utilization_ratio,
    CASE
        WHEN COALESCE(dc.spend_inr, 0.0) > c.daily_budget_inr
        THEN ROUND(COALESCE(dc.spend_inr, 0.0) - c.daily_budget_inr, 2)
        ELSE 0.0
    END AS excess_spend_inr,
    CASE WHEN COALESCE(dc.spend_inr, 0.0) > c.daily_budget_inr THEN 1 ELSE 0 END AS is_overspend_gt100,
    CASE WHEN COALESCE(dc.spend_inr, 0.0) > c.daily_budget_inr * 1.05 THEN 1 ELSE 0 END AS is_overspend_gt105,
    CASE WHEN k.date < c.start_date THEN 1 ELSE 0 END AS is_pre_start
FROM keys k
JOIN dim_campaign c
    ON k.campaign_id = c.campaign_id
LEFT JOIN stg_ad_impressions i
    ON k.campaign_id = i.campaign_id AND k.date = i.date
LEFT JOIN daily_clicks dc
    ON k.campaign_id = dc.campaign_id AND k.date = dc.date;
