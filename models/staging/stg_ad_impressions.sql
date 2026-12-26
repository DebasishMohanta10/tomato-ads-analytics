-- Staging model: stg_ad_impressions
-- Grain: campaign_id x date (30,821 rows)
DROP TABLE IF EXISTS stg_ad_impressions;
CREATE TABLE stg_ad_impressions AS
SELECT
    TRIM(i.campaign_id) AS campaign_id,
    TRIM(i.date) AS date,
    CAST(ROUND(julianday(TRIM(i.date)) - julianday('2026-04-06')) AS INTEGER) / 7 + 1 AS dataset_week,
    CAST(i.impressions AS INTEGER) AS impressions,
    CAST(i.viewable_impressions AS INTEGER) AS viewable_impressions,
    CAST(i.viewable_impressions AS REAL) / NULLIF(CAST(i.impressions AS INTEGER), 0) AS viewability_rate,
    CASE WHEN TRIM(i.date) < c.start_date THEN 1 ELSE 0 END AS is_pre_start
FROM raw_ad_impressions i
LEFT JOIN stg_campaigns c
    ON TRIM(i.campaign_id) = c.campaign_id;
