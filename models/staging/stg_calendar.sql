-- Staging model: stg_calendar
-- Grain: city x date (1,638 rows = 9 cities x 182 days)
DROP TABLE IF EXISTS stg_calendar;
CREATE TABLE stg_calendar AS
WITH base AS (
    SELECT
        TRIM(date) AS date,
        TRIM(city) AS city,
        CAST(rain_mm AS REAL) AS rain_mm,
        CASE WHEN LOWER(TRIM(is_festival)) = 'true' THEN 1 ELSE 0 END AS is_festival,
        NULLIF(TRIM(festival_name), '') AS festival_name,
        CAST(ROUND(julianday(TRIM(date)) - julianday('2026-04-06')) AS INTEGER) / 7 + 1 AS dataset_week
    FROM raw_calendar
)
SELECT
    date,
    city,
    dataset_week,
    dataset_week + 14 AS iso_week,
    rain_mm,
    CASE
        WHEN rain_mm = 0 THEN '0mm'
        WHEN rain_mm < 10 THEN '0-10mm'
        WHEN rain_mm < 25 THEN '10-25mm'
        WHEN rain_mm < 50 THEN '25-50mm'
        ELSE '50+mm'
    END AS rain_bucket,
    is_festival,
    festival_name,
    CASE
        WHEN city = 'Kolkata' AND date BETWEEN '2026-08-24' AND '2026-08-29' THEN 1
        ELSE 0
    END AS is_kolkata_outage_day
FROM base;
