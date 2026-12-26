-- Mart fact: fct_sessions
-- Grain: (city, date, platform, app_version) — 4,920 rows
DROP TABLE IF EXISTS fct_sessions;
CREATE TABLE fct_sessions AS
SELECT
    city,
    date,
    dataset_week,
    platform,
    app_version,
    sessions,
    is_kolkata_740_bug_window
FROM stg_sessions;
