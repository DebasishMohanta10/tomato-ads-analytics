-- Invariant test: is_last_touch_24h must map at most ONE click per unique order_id (zero fan-out double-counting)
SELECT order_id, COUNT(*) AS matched_rows
FROM bridge_click_attribution
WHERE is_last_touch_24h = 1
GROUP BY order_id
HAVING COUNT(*) > 1;
