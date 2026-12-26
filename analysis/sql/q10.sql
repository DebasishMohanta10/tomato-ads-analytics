-- Q10: Which week had the lowest GMV in Kolkata, and by how much did it fall?
WITH kol_wk AS (
    SELECT
        dataset_week,
        iso_week,
        week_start_date,
        week_end_date,
        ROUND(SUM(gmv_items_inr), 2) AS gmv_inr,
        SUM(delivered_orders) AS delivered_orders
    FROM mart_restaurant_weekly
    WHERE city = 'Kolkata'
    GROUP BY dataset_week, iso_week, week_start_date, week_end_date
),
lowest AS (
    SELECT * FROM kol_wk ORDER BY gmv_inr ASC LIMIT 1
),
refs AS (
    SELECT
        (SELECT gmv_inr FROM kol_wk WHERE dataset_week = 20) AS wk20_gmv,
        (SELECT AVG(gmv_inr) FROM kol_wk WHERE dataset_week BETWEEN 17 AND 20) AS prior_4wk_avg_gmv,
        (SELECT AVG(gmv_inr) FROM kol_wk WHERE dataset_week <> (SELECT dataset_week FROM lowest)) AS other_25wk_avg_gmv
)
SELECT
    l.dataset_week,
    l.iso_week,
    l.week_start_date,
    l.week_end_date,
    l.gmv_inr AS lowest_week_gmv_inr,
    l.delivered_orders,
    ROUND(r.wk20_gmv, 2) AS wk20_gmv_inr,
    ROUND(l.gmv_inr - r.wk20_gmv, 2) AS drop_vs_wk20_inr,
    ROUND((l.gmv_inr - r.wk20_gmv) * 100.0 / r.wk20_gmv, 2) AS drop_vs_wk20_pct,
    ROUND(r.prior_4wk_avg_gmv, 2) AS prior_4wk_avg_gmv_inr,
    ROUND(l.gmv_inr - r.prior_4wk_avg_gmv, 2) AS drop_vs_prior_4wk_inr,
    ROUND((l.gmv_inr - r.prior_4wk_avg_gmv) * 100.0 / r.prior_4wk_avg_gmv, 2) AS drop_vs_prior_4wk_pct,
    ROUND(r.other_25wk_avg_gmv, 2) AS other_25wk_avg_gmv_inr,
    ROUND(l.gmv_inr - r.other_25wk_avg_gmv, 2) AS drop_vs_other_25wk_inr,
    ROUND((l.gmv_inr - r.other_25wk_avg_gmv) * 100.0 / r.other_25wk_avg_gmv, 2) AS drop_vs_other_25wk_pct
FROM lowest l CROSS JOIN refs r;
