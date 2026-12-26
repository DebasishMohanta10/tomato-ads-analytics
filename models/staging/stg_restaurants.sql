-- Staging model: stg_restaurants
-- Grain: one row per restaurant (1,080 rows)
DROP TABLE IF EXISTS stg_restaurants;
CREATE TABLE stg_restaurants AS
SELECT
    TRIM(restaurant_id) AS restaurant_id,
    TRIM(name) AS name,
    TRIM(city) AS city,
    TRIM(cuisine) AS cuisine,
    CAST(rating AS REAL) AS rating,
    CASE
        WHEN CAST(rating AS REAL) < 3.8 THEN '[3.0, 3.8)'
        WHEN CAST(rating AS REAL) < 4.2 THEN '[3.8, 4.2)'
        ELSE '[4.2, 5.0]'
    END AS rating_tier,
    CAST(avg_item_price AS REAL) AS avg_item_price,
    TRIM(onboarded_at) AS onboarded_at,
    CASE
        WHEN TRIM(city) IN ('Bengaluru', 'Hyderabad', 'Pune', 'Chennai') THEN 1
        ELSE 2
    END AS rollout_wave,
    CASE
        WHEN TRIM(city) IN ('Bengaluru', 'Hyderabad', 'Pune', 'Chennai') THEN '2026-06-01'
        ELSE '2026-07-27'
    END AS city_launch_date
FROM raw_restaurants;
