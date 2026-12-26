-- Invariant test: mart_restaurant_weekly must be a balanced panel of 1,080 restaurants x 26 weeks = 28,080 rows
SELECT COUNT(*) AS row_count, COUNT(DISTINCT restaurant_id) AS n_rest, COUNT(DISTINCT dataset_week) AS n_weeks
FROM mart_restaurant_weekly
HAVING COUNT(*) <> 28080
    OR COUNT(DISTINCT restaurant_id) <> 1080
    OR COUNT(DISTINCT dataset_week) <> 26;
