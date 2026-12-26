-- Q2: How many restaurants ran Boost at least once?
SELECT
    (SELECT COUNT(DISTINCT restaurant_id) FROM dim_campaign) AS restaurants_in_campaigns,
    (SELECT COUNT(DISTINCT restaurant_id) FROM fct_ad_clicks) AS restaurants_with_clicks,
    (SELECT COUNT(DISTINCT restaurant_id) FROM fct_campaign_daily WHERE impressions > 0) AS restaurants_with_impressions,
    (SELECT COUNT(*) FROM dim_restaurant) AS total_restaurants,
    ROUND((SELECT COUNT(DISTINCT restaurant_id) FROM dim_campaign) * 100.0 / (SELECT COUNT(*) FROM dim_restaurant), 2) AS adoption_rate_pct;
