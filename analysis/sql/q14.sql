-- Q14: How did all-India GMV change in week 21 compared with week 20?
-- Primary: Dataset Weeks 20 (Aug 17-23) vs 21 (Aug 24-30). Sensitivity: ISO Weeks 20 vs 21.
WITH wk AS (
    SELECT
        dataset_week,
        iso_week,
        ROUND(SUM(gmv_items_inr), 2) AS gmv_inr
    FROM mart_restaurant_weekly
    GROUP BY dataset_week, iso_week
)
SELECT
    'dataset_week_21_vs_20' AS convention,
    (SELECT gmv_inr FROM wk WHERE dataset_week = 20) AS wk20_gmv_inr,
    (SELECT gmv_inr FROM wk WHERE dataset_week = 21) AS wk21_gmv_inr,
    ROUND((SELECT gmv_inr FROM wk WHERE dataset_week = 21) - (SELECT gmv_inr FROM wk WHERE dataset_week = 20), 2) AS diff_inr,
    ROUND(((SELECT gmv_inr FROM wk WHERE dataset_week = 21) - (SELECT gmv_inr FROM wk WHERE dataset_week = 20)) * 100.0 /
          (SELECT gmv_inr FROM wk WHERE dataset_week = 20), 2) AS pct_change
UNION ALL
SELECT
    'iso_week_21_vs_20',
    (SELECT gmv_inr FROM wk WHERE iso_week = 20),
    (SELECT gmv_inr FROM wk WHERE iso_week = 21),
    ROUND((SELECT gmv_inr FROM wk WHERE iso_week = 21) - (SELECT gmv_inr FROM wk WHERE iso_week = 20), 2),
    ROUND(((SELECT gmv_inr FROM wk WHERE iso_week = 21) - (SELECT gmv_inr FROM wk WHERE iso_week = 20)) * 100.0 /
          (SELECT gmv_inr FROM wk WHERE iso_week = 20), 2);
