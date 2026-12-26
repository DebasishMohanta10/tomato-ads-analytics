-- Mart fact: fct_ad_clicks
-- Grain: one row per click_id (804,876 rows)
DROP TABLE IF EXISTS fct_ad_clicks;
CREATE TABLE fct_ad_clicks AS
SELECT
    click_id,
    campaign_id,
    restaurant_id,
    customer_id,
    city,
    click_ts,
    click_date,
    click_epoch,
    dataset_week,
    cost_inr,
    platform,
    is_pre_start,
    is_offhours_click
FROM stg_ad_clicks;
