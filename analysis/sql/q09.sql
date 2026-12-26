-- Q9: After launch, is the average order value different at restaurants that ran Boost?
-- Returns post-city-launch overall comparison PLUS Wave 1 & Wave 2 pre/post slices exposing Simpson's paradox.
WITH base AS (
    SELECT
        o.items_value_inr,
        r.rollout_wave,
        r.ever_ran_boost,
        d.is_post_city_launch,
        CASE WHEN o.order_date >= '2026-06-01' THEN 1 ELSE 0 END AS is_post_june1
    FROM fct_orders o
    JOIN dim_restaurant r ON r.restaurant_id = o.restaurant_id
    JOIN dim_date_city d ON d.date = o.order_date AND d.city = o.city
    WHERE o.is_delivered = 1
)
SELECT
    'post_city_launch_all' AS slice,
    ROUND(AVG(CASE WHEN ever_ran_boost = 1 THEN items_value_inr END), 2) AS boost_aov_inr,
    COUNT(CASE WHEN ever_ran_boost = 1 THEN 1 END) AS boost_orders,
    ROUND(AVG(CASE WHEN ever_ran_boost = 0 THEN items_value_inr END), 2) AS non_boost_aov_inr,
    COUNT(CASE WHEN ever_ran_boost = 0 THEN 1 END) AS non_boost_orders,
    ROUND(AVG(CASE WHEN ever_ran_boost = 1 THEN items_value_inr END) -
          AVG(CASE WHEN ever_ran_boost = 0 THEN items_value_inr END), 2) AS diff_inr
FROM base WHERE is_post_city_launch = 1
UNION ALL
SELECT
    'pre_city_launch_all',
    ROUND(AVG(CASE WHEN ever_ran_boost = 1 THEN items_value_inr END), 2),
    COUNT(CASE WHEN ever_ran_boost = 1 THEN 1 END),
    ROUND(AVG(CASE WHEN ever_ran_boost = 0 THEN items_value_inr END), 2),
    COUNT(CASE WHEN ever_ran_boost = 0 THEN 1 END),
    ROUND(AVG(CASE WHEN ever_ran_boost = 1 THEN items_value_inr END) -
          AVG(CASE WHEN ever_ran_boost = 0 THEN items_value_inr END), 2)
FROM base WHERE is_post_city_launch = 0
UNION ALL
SELECT
    'post_june1_naive_all',
    ROUND(AVG(CASE WHEN ever_ran_boost = 1 THEN items_value_inr END), 2),
    COUNT(CASE WHEN ever_ran_boost = 1 THEN 1 END),
    ROUND(AVG(CASE WHEN ever_ran_boost = 0 THEN items_value_inr END), 2),
    COUNT(CASE WHEN ever_ran_boost = 0 THEN 1 END),
    ROUND(AVG(CASE WHEN ever_ran_boost = 1 THEN items_value_inr END) -
          AVG(CASE WHEN ever_ran_boost = 0 THEN items_value_inr END), 2)
FROM base WHERE is_post_june1 = 1
UNION ALL
SELECT
    'wave' || rollout_wave || '_' || CASE WHEN is_post_city_launch = 1 THEN 'post' ELSE 'pre' END,
    ROUND(AVG(CASE WHEN ever_ran_boost = 1 THEN items_value_inr END), 2),
    COUNT(CASE WHEN ever_ran_boost = 1 THEN 1 END),
    ROUND(AVG(CASE WHEN ever_ran_boost = 0 THEN items_value_inr END), 2),
    COUNT(CASE WHEN ever_ran_boost = 0 THEN 1 END),
    ROUND(AVG(CASE WHEN ever_ran_boost = 1 THEN items_value_inr END) -
          AVG(CASE WHEN ever_ran_boost = 0 THEN items_value_inr END), 2)
FROM base
GROUP BY rollout_wave, is_post_city_launch
ORDER BY slice;
