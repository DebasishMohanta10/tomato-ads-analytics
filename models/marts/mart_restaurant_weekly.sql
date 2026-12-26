-- Mart panel: mart_restaurant_weekly
-- Grain: (restaurant_id, dataset_week) — balanced 1,080 x 26 = 28,080 rows
-- Primary analytical panel for M3 staggered-rollout DiD / TWFE, event studies, and forecasting.
DROP TABLE IF EXISTS mart_restaurant_weekly;
CREATE TABLE mart_restaurant_weekly AS
WITH weeks AS (
    SELECT DISTINCT
        dataset_week,
        iso_week,
        week_start_date,
        week_end_date
    FROM dim_date_city
),
spine AS (
    SELECT
        r.restaurant_id,
        r.city,
        r.cuisine,
        r.rating,
        r.rating_tier,
        r.avg_item_price,
        r.rollout_wave,
        r.city_launch_date,
        r.ever_ran_boost,
        r.campaign_id,
        r.campaign_start_date,
        r.campaign_end_date,
        r.campaign_start_week,
        r.campaign_end_week,
        r.objective,
        r.daily_budget_inr,
        r.cpc_bid_inr,
        r.campaign_ended_early,
        w.dataset_week,
        w.iso_week,
        w.week_start_date,
        w.week_end_date
    FROM dim_restaurant r
    CROSS JOIN weeks w
),
ord_wk AS (
    SELECT
        restaurant_id,
        dataset_week,
        COUNT(*) AS order_attempts,
        SUM(is_delivered) AS delivered_orders,
        SUM(CASE WHEN status = 'cancelled' THEN 1 ELSE 0 END) AS cancelled_orders,
        SUM(CASE WHEN status = 'payment_failed' THEN 1 ELSE 0 END) AS payment_failed_orders,
        ROUND(SUM(CASE WHEN is_delivered = 1 THEN items_value_inr ELSE 0.0 END), 2) AS gmv_items_inr,
        ROUND(SUM(CASE WHEN is_delivered = 1 THEN gross_value_inr ELSE 0.0 END), 2) AS gmv_gross_inr,
        ROUND(SUM(CASE WHEN is_delivered = 1 THEN net_customer_paid_inr ELSE 0.0 END), 2) AS gmv_net_inr
    FROM fct_orders
    GROUP BY restaurant_id, dataset_week
),
ads_wk AS (
    SELECT
        restaurant_id,
        dataset_week,
        SUM(impressions) AS impressions,
        SUM(viewable_impressions) AS viewable_impressions,
        SUM(clicks) AS ad_clicks,
        ROUND(SUM(spend_inr), 2) AS ad_spend_inr,
        SUM(is_overspend_gt105) AS overspend_days_gt105
    FROM fct_campaign_daily
    GROUP BY restaurant_id, dataset_week
),
cal_wk AS (
    SELECT
        city,
        dataset_week,
        ROUND(SUM(rain_mm), 2) AS weekly_rain_mm,
        SUM(is_festival) AS festival_days,
        MAX(is_post_city_launch) AS is_post_city_launch
    FROM dim_date_city
    GROUP BY city, dataset_week
)
SELECT
    s.restaurant_id,
    s.dataset_week,
    s.iso_week,
    s.week_start_date,
    s.week_end_date,
    s.city,
    s.cuisine,
    s.rating,
    s.rating_tier,
    s.avg_item_price,
    s.rollout_wave,
    s.city_launch_date,
    s.ever_ran_boost,
    s.campaign_id,
    s.objective,
    s.daily_budget_inr,
    s.cpc_bid_inr,
    s.campaign_ended_early,
    COALESCE(o.order_attempts, 0) AS order_attempts,
    COALESCE(o.delivered_orders, 0) AS delivered_orders,
    COALESCE(o.cancelled_orders, 0) AS cancelled_orders,
    COALESCE(o.payment_failed_orders, 0) AS payment_failed_orders,
    COALESCE(o.gmv_items_inr, 0.0) AS gmv_items_inr,
    COALESCE(o.gmv_gross_inr, 0.0) AS gmv_gross_inr,
    COALESCE(o.gmv_net_inr, 0.0) AS gmv_net_inr,
    CASE
        WHEN COALESCE(o.delivered_orders, 0) > 0
        THEN ROUND(o.gmv_items_inr / o.delivered_orders, 2)
        ELSE NULL
    END AS aov_inr,
    COALESCE(a.impressions, 0) AS impressions,
    COALESCE(a.viewable_impressions, 0) AS viewable_impressions,
    COALESCE(a.ad_clicks, 0) AS ad_clicks,
    COALESCE(a.ad_spend_inr, 0.0) AS ad_spend_inr,
    COALESCE(a.overspend_days_gt105, 0) AS overspend_days_gt105,
    CASE
        WHEN s.campaign_id IS NOT NULL
         AND s.campaign_start_date <= s.week_end_date
         AND s.campaign_end_date >= s.week_start_date
        THEN 1 ELSE 0
    END AS is_campaign_active,
    CASE
        WHEN s.campaign_id IS NOT NULL
         AND s.campaign_start_date <= s.week_end_date
         AND s.campaign_end_date >= s.week_start_date
        THEN CAST(ROUND(
            julianday(CASE WHEN s.campaign_end_date < s.week_end_date THEN s.campaign_end_date ELSE s.week_end_date END)
          - julianday(CASE WHEN s.campaign_start_date > s.week_start_date THEN s.campaign_start_date ELSE s.week_start_date END)
        ) AS INTEGER) + 1
        ELSE 0
    END AS active_days_in_week,
    COALESCE(c.weekly_rain_mm, 0.0) AS weekly_rain_mm,
    COALESCE(c.festival_days, 0) AS festival_days,
    COALESCE(c.is_post_city_launch, 0) AS is_post_city_launch,
    CASE WHEN s.city = 'Kolkata' AND s.dataset_week = 21 THEN 1 ELSE 0 END AS is_kolkata_wk21
FROM spine s
LEFT JOIN ord_wk o
    ON s.restaurant_id = o.restaurant_id AND s.dataset_week = o.dataset_week
LEFT JOIN ads_wk a
    ON s.restaurant_id = a.restaurant_id AND s.dataset_week = a.dataset_week
LEFT JOIN cal_wk c
    ON s.city = c.city AND s.dataset_week = c.dataset_week;
