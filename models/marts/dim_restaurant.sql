-- Mart dimension: dim_restaurant
-- Grain: one row per restaurant (1,080 rows)
DROP TABLE IF EXISTS dim_restaurant;
CREATE TABLE dim_restaurant AS
SELECT
    r.restaurant_id,
    r.name,
    r.city,
    r.cuisine,
    r.rating,
    r.rating_tier,
    r.avg_item_price,
    r.onboarded_at,
    r.rollout_wave,
    r.city_launch_date,
    CASE WHEN c.campaign_id IS NOT NULL THEN 1 ELSE 0 END AS ever_ran_boost,
    c.campaign_id,
    c.start_date AS campaign_start_date,
    c.end_date AS campaign_end_date,
    c.start_week AS campaign_start_week,
    c.end_week AS campaign_end_week,
    c.objective,
    c.daily_budget_inr,
    c.cpc_bid_inr,
    COALESCE(c.ended_early, 0) AS campaign_ended_early
FROM stg_restaurants r
LEFT JOIN stg_campaigns c
    ON r.restaurant_id = c.restaurant_id;
