-- Invariant test: discount must never exceed items_value_inr, and monetary columns must be non-negative
SELECT order_id, items_value_inr, delivery_fee_inr, discount_inr
FROM fct_orders
WHERE items_value_inr <= 0
   OR delivery_fee_inr < 0
   OR discount_inr < 0
   OR discount_inr > items_value_inr;
