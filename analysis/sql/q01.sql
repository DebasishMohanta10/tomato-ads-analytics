-- Q1: What was total GMV over the six months?
-- Primary definition: deduplicated delivered items_value_inr (canonical marketplace GMV).
SELECT
    ROUND(SUM(CASE WHEN is_delivered = 1 THEN items_value_inr ELSE 0 END), 2) AS gmv_delivered_items_inr,
    ROUND(SUM(CASE WHEN is_delivered = 1 THEN gross_value_inr ELSE 0 END), 2) AS gmv_delivered_gross_inr,
    ROUND(SUM(CASE WHEN is_delivered = 1 THEN items_value_inr - discount_inr ELSE 0 END), 2) AS gmv_delivered_items_minus_disc_inr,
    ROUND(SUM(CASE WHEN is_delivered = 1 THEN net_customer_paid_inr ELSE 0 END), 2) AS gmv_delivered_net_inr,
    ROUND(SUM(items_value_inr), 2) AS gmv_all_attempts_items_inr,
    ROUND(SUM(gross_value_inr), 2) AS gmv_all_attempts_gross_inr,
    COUNT(*) AS dedup_order_attempts,
    SUM(is_delivered) AS delivered_orders
FROM fct_orders;
