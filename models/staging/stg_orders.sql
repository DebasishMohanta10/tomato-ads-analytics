-- Staging model: stg_orders
-- Grain: one row per unique order_id (811,935 rows; deduplicated from 813,135 raw rows)
-- Deduplication resolves 1,200 duplicates (1,195 exact + 5 differing: 2 city alias, 3 blank customer_id).
-- Prefers non-empty customer_id and canonical city name before earliest rowid.
DROP TABLE IF EXISTS stg_orders;
CREATE TABLE stg_orders AS
WITH ranked AS (
    SELECT
        TRIM(order_id) AS order_id,
        TRIM(restaurant_id) AS restaurant_id,
        NULLIF(TRIM(customer_id), '') AS customer_id,
        CASE TRIM(city)
            WHEN 'New Delhi' THEN 'Delhi'
            WHEN 'Calcutta' THEN 'Kolkata'
            WHEN 'Bombay' THEN 'Mumbai'
            WHEN 'Bangalore' THEN 'Bengaluru'
            ELSE TRIM(city)
        END AS city,
        TRIM(order_ts) AS order_ts,
        SUBSTR(TRIM(order_ts), 1, 10) AS order_date,
        CAST(strftime('%s', TRIM(order_ts)) AS INTEGER) AS order_epoch,
        TRIM(platform) AS platform,
        TRIM(app_version) AS app_version,
        TRIM(payment_method) AS payment_method,
        CAST(items_value_inr AS REAL) AS items_value_inr,
        CAST(delivery_fee_inr AS REAL) AS delivery_fee_inr,
        CAST(discount_inr AS REAL) AS discount_inr,
        TRIM(status) AS status,
        ROW_NUMBER() OVER (
            PARTITION BY TRIM(order_id)
            ORDER BY
                CASE WHEN TRIM(COALESCE(customer_id, '')) <> '' THEN 1 ELSE 0 END DESC,
                CASE WHEN TRIM(city) IN ('New Delhi', 'Calcutta', 'Bombay', 'Bangalore') THEN 1 ELSE 0 END ASC,
                rowid ASC
        ) AS rn
    FROM raw_orders
)
SELECT
    order_id,
    restaurant_id,
    customer_id,
    city,
    order_ts,
    order_date,
    order_epoch,
    CAST(ROUND(julianday(order_date) - julianday('2026-04-06')) AS INTEGER) / 7 + 1 AS dataset_week,
    (CAST(ROUND(julianday(order_date) - julianday('2026-04-06')) AS INTEGER) / 7 + 1) + 14 AS iso_week,
    platform,
    app_version,
    payment_method,
    items_value_inr,
    delivery_fee_inr,
    discount_inr,
    items_value_inr + delivery_fee_inr AS gross_value_inr,
    items_value_inr + delivery_fee_inr - discount_inr AS net_customer_paid_inr,
    status,
    CASE WHEN status = 'delivered' THEN 1 ELSE 0 END AS is_delivered
FROM ranked
WHERE rn = 1;
