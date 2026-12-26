-- Observability warning: city-days with payment_failed share > 5% (expected: 6 Kolkata days Aug 24-29)
SELECT
    city,
    order_date,
    COUNT(*) AS attempts,
    SUM(CASE WHEN status = 'payment_failed' THEN 1 ELSE 0 END) AS payment_failed,
    ROUND(SUM(CASE WHEN status = 'payment_failed' THEN 1.0 ELSE 0.0 END) / COUNT(*) * 100, 2) AS fail_pct
FROM fct_orders
GROUP BY city, order_date
HAVING COUNT(*) >= 30
   AND (SUM(CASE WHEN status = 'payment_failed' THEN 1.0 ELSE 0.0 END) / COUNT(*)) > 0.05;
