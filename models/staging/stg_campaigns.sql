-- Staging model: stg_campaigns
-- Grain: one row per Boost campaign (411 rows)
DROP TABLE IF EXISTS stg_campaigns;
CREATE TABLE stg_campaigns AS
SELECT
    TRIM(campaign_id) AS campaign_id,
    TRIM(restaurant_id) AS restaurant_id,
    TRIM(start_date) AS start_date,
    TRIM(end_date) AS end_date,
    CAST(ROUND(julianday(TRIM(start_date)) - julianday('2026-04-06')) AS INTEGER) / 7 + 1 AS start_week,
    CAST(ROUND(julianday(TRIM(end_date)) - julianday('2026-04-06')) AS INTEGER) / 7 + 1 AS end_week,
    CAST(cpc_bid_inr AS REAL) AS cpc_bid_inr,
    CAST(daily_budget_inr AS REAL) AS daily_budget_inr,
    TRIM(objective) AS objective,
    CASE WHEN TRIM(end_date) < '2026-10-04' THEN 1 ELSE 0 END AS ended_early
FROM raw_campaigns;
