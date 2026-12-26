-- Q12: Which restaurant spent the most on Boost, and how much? (Top 5)
SELECT
    k.restaurant_id,
    r.name,
    r.city,
    r.cuisine,
    r.rating,
    COUNT(*) AS clicks,
    ROUND(SUM(k.cost_inr), 2) AS spend_inr
FROM fct_ad_clicks k
JOIN dim_restaurant r ON r.restaurant_id = k.restaurant_id
GROUP BY k.restaurant_id, r.name, r.city, r.cuisine, r.rating
ORDER BY spend_inr DESC
LIMIT 5;
