-- Mart bridge: bridge_click_attribution
-- Grain: (click_id, order_id) within a 7-day same-restaurant post-click window (order_ts >= click_ts)
-- Prevents fan-out double-counting via is_last_touch_24h / 72h / 7d flags.
DROP TABLE IF EXISTS _tmp_attr_raw;
CREATE TEMP TABLE _tmp_attr_raw AS
SELECT
    c.click_id,
    c.campaign_id,
    o.order_id,
    c.customer_id,
    c.restaurant_id,
    c.city,
    c.click_ts,
    c.click_epoch,
    o.order_ts,
    o.order_epoch,
    (o.order_epoch - c.click_epoch) / 3600.0 AS hours_to_order,
    CASE WHEN (o.order_epoch - c.click_epoch) <= 3600   THEN 1 ELSE 0 END AS in_1h,
    CASE WHEN (o.order_epoch - c.click_epoch) <= 86400  THEN 1 ELSE 0 END AS in_24h,
    CASE WHEN (o.order_epoch - c.click_epoch) <= 172800 THEN 1 ELSE 0 END AS in_48h,
    CASE WHEN (o.order_epoch - c.click_epoch) <= 259200 THEN 1 ELSE 0 END AS in_72h,
    1 AS in_7d,
    c.is_offhours_click,
    c.is_pre_start,
    o.status,
    o.is_delivered,
    o.items_value_inr,
    o.gross_value_inr,
    o.net_customer_paid_inr
FROM fct_ad_clicks c
JOIN fct_orders o
    ON o.customer_id = c.customer_id
   AND o.restaurant_id = c.restaurant_id
   AND o.customer_id IS NOT NULL
   AND o.order_epoch >= c.click_epoch
   AND o.order_epoch <= c.click_epoch + 604800;

DROP TABLE IF EXISTS bridge_click_attribution;
CREATE TABLE bridge_click_attribution AS
WITH matched AS (
    SELECT
        r.*,
        CASE
            WHEN r.is_delivered = 1 AND NOT EXISTS (
                SELECT 1 FROM fct_orders prev
                WHERE prev.customer_id = r.customer_id
                  AND prev.restaurant_id = r.restaurant_id
                  AND prev.customer_id IS NOT NULL
                  AND prev.status = 'delivered'
                  AND prev.order_epoch < r.order_epoch
            ) THEN 1
            WHEN r.is_delivered = 0 AND NOT EXISTS (
                SELECT 1 FROM fct_orders prev
                WHERE prev.customer_id = r.customer_id
                  AND prev.restaurant_id = r.restaurant_id
                  AND prev.customer_id IS NOT NULL
                  AND prev.status = 'delivered'
                  AND prev.order_epoch <= r.order_epoch
            ) THEN 1
            ELSE 0
        END AS is_new_to_restaurant_order,
        ROW_NUMBER() OVER (
            PARTITION BY r.order_id
            ORDER BY r.click_epoch DESC, r.click_id DESC
        ) AS rn_latest_click
    FROM _tmp_attr_raw r
)
SELECT
    click_id,
    campaign_id,
    order_id,
    customer_id,
    restaurant_id,
    city,
    click_ts,
    order_ts,
    ROUND(hours_to_order, 4) AS hours_to_order,
    in_1h,
    in_24h,
    in_48h,
    in_72h,
    in_7d,
    is_offhours_click,
    is_pre_start,
    status,
    is_delivered,
    items_value_inr,
    gross_value_inr,
    net_customer_paid_inr,
    is_new_to_restaurant_order,
    CASE WHEN in_24h = 1 AND rn_latest_click = 1 THEN 1 ELSE 0 END AS is_last_touch_24h,
    CASE WHEN in_72h = 1 AND rn_latest_click = 1 THEN 1 ELSE 0 END AS is_last_touch_72h,
    CASE WHEN in_7d  = 1 AND rn_latest_click = 1 THEN 1 ELSE 0 END AS is_last_touch_7d
FROM matched;

DROP TABLE IF EXISTS _tmp_attr_raw;
