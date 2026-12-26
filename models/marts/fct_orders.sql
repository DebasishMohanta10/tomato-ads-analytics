-- Mart fact: fct_orders
-- Grain: one row per unique order_id (811,935 rows)
DROP TABLE IF EXISTS fct_orders;
CREATE TABLE fct_orders AS
SELECT
    order_id,
    restaurant_id,
    customer_id,
    city,
    order_ts,
    order_date,
    order_epoch,
    dataset_week,
    iso_week,
    platform,
    app_version,
    payment_method,
    items_value_inr,
    delivery_fee_inr,
    discount_inr,
    gross_value_inr,
    net_customer_paid_inr,
    status,
    is_delivered
FROM stg_orders;
