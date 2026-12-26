-- Staging model: stg_ad_clicks
-- Grain: one row per click_id (804,876 rows)
-- Flags pre-campaign-start clicks (368 rows) and off-hours 00:00-07:59 IST clicks (17,518 rows).
DROP TABLE IF EXISTS stg_ad_clicks;
CREATE TABLE stg_ad_clicks AS
SELECT
    TRIM(k.click_id) AS click_id,
    TRIM(k.campaign_id) AS campaign_id,
    TRIM(k.restaurant_id) AS restaurant_id,
    TRIM(k.customer_id) AS customer_id,
    r.city,
    TRIM(k.click_ts) AS click_ts,
    SUBSTR(TRIM(k.click_ts), 1, 10) AS click_date,
    CAST(strftime('%s', TRIM(k.click_ts)) AS INTEGER) AS click_epoch,
    CAST(ROUND(julianday(SUBSTR(TRIM(k.click_ts), 1, 10)) - julianday('2026-04-06')) AS INTEGER) / 7 + 1 AS dataset_week,
    CAST(k.cost_inr AS REAL) AS cost_inr,
    TRIM(k.platform) AS platform,
    CASE WHEN SUBSTR(TRIM(k.click_ts), 1, 10) < c.start_date THEN 1 ELSE 0 END AS is_pre_start,
    CASE WHEN CAST(strftime('%H', TRIM(k.click_ts)) AS INTEGER) < 8 THEN 1 ELSE 0 END AS is_offhours_click
FROM raw_ad_clicks k
LEFT JOIN stg_campaigns c
    ON TRIM(k.campaign_id) = c.campaign_id
LEFT JOIN stg_restaurants r
    ON TRIM(k.restaurant_id) = r.restaurant_id;
