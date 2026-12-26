-- Invariant test: cleaned order city must always match dim_restaurant canonical city
SELECT o.order_id, o.restaurant_id, o.city AS order_city, r.city AS rest_city
FROM fct_orders o
JOIN dim_restaurant r ON o.restaurant_id = r.restaurant_id
WHERE o.city <> r.city;
