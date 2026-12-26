-- Mart dimension: dim_campaign
-- Grain: one row per Boost campaign (411 rows)
DROP TABLE IF EXISTS dim_campaign;
CREATE TABLE dim_campaign AS
SELECT
    c.campaign_id,
    c.restaurant_id,
    r.name AS restaurant_name,
    r.city,
    r.cuisine,
    r.rating,
    r.rating_tier,
    r.rollout_wave,
    r.city_launch_date,
    c.start_date,
    c.end_date,
    c.start_week,
    c.end_week,
    c.cpc_bid_inr,
    c.daily_budget_inr,
    c.objective,
    c.ended_early
FROM stg_campaigns c
JOIN stg_restaurants r
    ON c.restaurant_id = r.restaurant_id;
