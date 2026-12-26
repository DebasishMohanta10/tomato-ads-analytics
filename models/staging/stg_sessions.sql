-- Staging model: stg_sessions
-- Grain: city x date x platform x app_version (4,920 rows)
DROP TABLE IF EXISTS stg_sessions;
CREATE TABLE stg_sessions AS
SELECT
    TRIM(city) AS city,
    TRIM(date) AS date,
    CAST(ROUND(julianday(TRIM(date)) - julianday('2026-04-06')) AS INTEGER) / 7 + 1 AS dataset_week,
    TRIM(platform) AS platform,
    TRIM(app_version) AS app_version,
    CAST(sessions AS INTEGER) AS sessions,
    CASE
        WHEN TRIM(city) = 'Kolkata'
         AND TRIM(platform) = 'android'
         AND TRIM(app_version) = '7.4.0'
         AND TRIM(date) BETWEEN '2026-08-24' AND '2026-08-29'
        THEN 1 ELSE 0
    END AS is_kolkata_740_bug_window
FROM raw_sessions;
