-- Q6: What is the ROAS of Boost the way sales measures it?
-- Primary: 24h same-restaurant last-touch delivered items_value_inr / total ad spend (reproduces 3x claim).
WITH spend AS (
    SELECT SUM(cost_inr) AS total_spend_inr FROM fct_ad_clicks
),
rev AS (
    SELECT
        SUM(CASE WHEN is_last_touch_24h = 1 AND is_delivered = 1 THEN items_value_inr ELSE 0 END) AS rev_24h_deliv_items,
        SUM(CASE WHEN is_last_touch_24h = 1 AND is_delivered = 1 THEN gross_value_inr ELSE 0 END) AS rev_24h_deliv_gross,
        SUM(CASE WHEN is_last_touch_24h = 1 AND is_delivered = 1 THEN net_customer_paid_inr ELSE 0 END) AS rev_24h_deliv_net,
        SUM(CASE WHEN is_last_touch_24h = 1 THEN items_value_inr ELSE 0 END) AS rev_24h_all_items,
        SUM(CASE WHEN is_last_touch_72h = 1 AND is_delivered = 1 THEN items_value_inr ELSE 0 END) AS rev_72h_deliv_items,
        SUM(CASE WHEN is_last_touch_7d  = 1 AND is_delivered = 1 THEN items_value_inr ELSE 0 END) AS rev_7d_deliv_items,
        SUM(CASE WHEN is_last_touch_24h = 1 AND is_delivered = 1 THEN 1 ELSE 0 END) AS orders_24h_deliv
    FROM bridge_click_attribution
)
SELECT
    rev.orders_24h_deliv,
    ROUND(rev.rev_24h_deliv_items, 2) AS attributed_gmv_24h_deliv_items_inr,
    ROUND(spend.total_spend_inr, 2) AS total_ad_spend_inr,
    ROUND(rev.rev_24h_deliv_items / spend.total_spend_inr, 4) AS roas_24h_deliv_items,
    ROUND(rev.rev_24h_deliv_gross / spend.total_spend_inr, 4) AS roas_24h_deliv_gross,
    ROUND(rev.rev_24h_deliv_net   / spend.total_spend_inr, 4) AS roas_24h_deliv_net,
    ROUND(rev.rev_24h_all_items   / spend.total_spend_inr, 4) AS roas_24h_all_items,
    ROUND(rev.rev_72h_deliv_items / spend.total_spend_inr, 4) AS roas_72h_deliv_items,
    ROUND(rev.rev_7d_deliv_items  / spend.total_spend_inr, 4) AS roas_7d_deliv_items
FROM rev CROSS JOIN spend;
