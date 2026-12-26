-- Q8: Which cuisine converts clicks to orders best?
WITH per_click AS (
    SELECT
        c.click_id,
        r.cuisine,
        MAX(CASE WHEN b.in_24h = 1 AND b.is_delivered = 1 THEN 1 ELSE 0 END) AS conv_24h_deliv,
        MAX(CASE WHEN b.in_24h = 1 THEN 1 ELSE 0 END) AS conv_24h_all,
        MAX(CASE WHEN b.in_72h = 1 AND b.is_delivered = 1 THEN 1 ELSE 0 END) AS conv_72h_deliv,
        MAX(CASE WHEN b.in_7d  = 1 AND b.is_delivered = 1 THEN 1 ELSE 0 END) AS conv_7d_deliv
    FROM fct_ad_clicks c
    JOIN dim_restaurant r ON r.restaurant_id = c.restaurant_id
    LEFT JOIN bridge_click_attribution b ON b.click_id = c.click_id
    GROUP BY c.click_id, r.cuisine
)
SELECT
    cuisine,
    COUNT(*) AS clicks,
    SUM(conv_24h_deliv) AS conv_24h_deliv_clicks,
    ROUND(SUM(conv_24h_deliv) * 100.0 / COUNT(*), 4) AS conv_24h_deliv_pct,
    ROUND(SUM(conv_24h_all)   * 100.0 / COUNT(*), 4) AS conv_24h_all_pct,
    ROUND(SUM(conv_72h_deliv) * 100.0 / COUNT(*), 4) AS conv_72h_deliv_pct,
    ROUND(SUM(conv_7d_deliv)  * 100.0 / COUNT(*), 4) AS conv_7d_deliv_pct
FROM per_click
GROUP BY cuisine
ORDER BY conv_24h_deliv_pct DESC;
