-- Q4: What share of Boost clicks led to an order?
-- Primary: same-restaurant delivered order within 24 hours after click.
WITH per_click AS (
    SELECT
        c.click_id,
        c.is_offhours_click,
        MAX(CASE WHEN b.in_24h = 1 AND b.is_delivered = 1 THEN 1 ELSE 0 END) AS conv_24h_deliv,
        MAX(CASE WHEN b.in_24h = 1 THEN 1 ELSE 0 END) AS conv_24h_all,
        MAX(CASE WHEN b.in_72h = 1 AND b.is_delivered = 1 THEN 1 ELSE 0 END) AS conv_72h_deliv,
        MAX(CASE WHEN b.in_72h = 1 THEN 1 ELSE 0 END) AS conv_72h_all,
        MAX(CASE WHEN b.in_7d  = 1 AND b.is_delivered = 1 THEN 1 ELSE 0 END) AS conv_7d_deliv
    FROM fct_ad_clicks c
    LEFT JOIN bridge_click_attribution b ON b.click_id = c.click_id
    GROUP BY c.click_id, c.is_offhours_click
)
SELECT
    COUNT(*) AS total_clicks,
    SUM(conv_24h_deliv) AS clicks_conv_24h_deliv,
    ROUND(SUM(conv_24h_deliv) * 100.0 / COUNT(*), 4) AS conv_24h_deliv_pct,
    SUM(conv_24h_all) AS clicks_conv_24h_all,
    ROUND(SUM(conv_24h_all) * 100.0 / COUNT(*), 4) AS conv_24h_all_pct,
    SUM(conv_72h_deliv) AS clicks_conv_72h_deliv,
    ROUND(SUM(conv_72h_deliv) * 100.0 / COUNT(*), 4) AS conv_72h_deliv_pct,
    SUM(conv_7d_deliv) AS clicks_conv_7d_deliv,
    ROUND(SUM(conv_7d_deliv) * 100.0 / COUNT(*), 4) AS conv_7d_deliv_pct,
    ROUND(SUM(CASE WHEN is_offhours_click = 0 THEN conv_24h_all ELSE 0 END) * 100.0 /
          SUM(CASE WHEN is_offhours_click = 0 THEN 1 ELSE 0 END), 2) AS daytime_08_23_conv_24h_all_pct,
    ROUND(SUM(CASE WHEN is_offhours_click = 1 THEN conv_72h_all ELSE 0 END) * 100.0 /
          SUM(CASE WHEN is_offhours_click = 1 THEN 1 ELSE 0 END), 2) AS offhours_00_07_conv_72h_all_pct
FROM per_click;
