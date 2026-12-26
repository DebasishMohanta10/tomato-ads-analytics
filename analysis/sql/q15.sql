-- Q15: How many distinct customers clicked an ad and then ordered from that restaurant?
-- Primary: 24h same-restaurant delivered orders. Sensitivities: 24h all, 72h, 7d, ever-after.
WITH ever_matches AS (
    SELECT
        COUNT(DISTINCT CASE WHEN o.is_delivered = 1 THEN c.customer_id END) AS ever_deliv_customers,
        COUNT(DISTINCT c.customer_id) AS ever_all_customers
    FROM fct_ad_clicks c
    JOIN fct_orders o
      ON o.customer_id = c.customer_id
     AND o.restaurant_id = c.restaurant_id
     AND o.customer_id IS NOT NULL
     AND o.order_epoch >= c.click_epoch
)
SELECT
    COUNT(DISTINCT CASE WHEN b.in_24h = 1 AND b.is_delivered = 1 THEN b.customer_id END) AS cust_24h_deliv,
    COUNT(DISTINCT CASE WHEN b.in_24h = 1 THEN b.customer_id END) AS cust_24h_all,
    COUNT(DISTINCT CASE WHEN b.in_72h = 1 AND b.is_delivered = 1 THEN b.customer_id END) AS cust_72h_deliv,
    COUNT(DISTINCT CASE WHEN b.in_72h = 1 THEN b.customer_id END) AS cust_72h_all,
    COUNT(DISTINCT CASE WHEN b.in_7d  = 1 AND b.is_delivered = 1 THEN b.customer_id END) AS cust_7d_deliv,
    (SELECT ever_deliv_customers FROM ever_matches) AS cust_ever_deliv,
    (SELECT ever_all_customers FROM ever_matches) AS cust_ever_all
FROM bridge_click_attribution b;
