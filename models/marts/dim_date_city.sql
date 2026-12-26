-- Mart dimension: dim_date_city
-- Grain: (date, city) — 1,638 rows (182 days x 9 cities)
DROP TABLE IF EXISTS dim_date_city;
CREATE TABLE dim_date_city AS
SELECT
    cal.date,
    cal.city,
    cal.dataset_week,
    cal.iso_week,
    date('2026-04-06', '+' || ((cal.dataset_week - 1) * 7) || ' days') AS week_start_date,
    date('2026-04-06', '+' || ((cal.dataset_week - 1) * 7 + 6) || ' days') AS week_end_date,
    CASE WHEN cal.city IN ('Bengaluru', 'Hyderabad', 'Pune', 'Chennai') THEN 1 ELSE 2 END AS rollout_wave,
    CASE
        WHEN cal.city IN ('Bengaluru', 'Hyderabad', 'Pune', 'Chennai') THEN '2026-06-01'
        ELSE '2026-07-27'
    END AS city_launch_date,
    CASE
        WHEN (cal.city IN ('Bengaluru', 'Hyderabad', 'Pune', 'Chennai') AND cal.date >= '2026-06-01')
          OR (cal.city NOT IN ('Bengaluru', 'Hyderabad', 'Pune', 'Chennai') AND cal.date >= '2026-07-27')
        THEN 1 ELSE 0
    END AS is_post_city_launch,
    cal.rain_mm,
    cal.rain_bucket,
    cal.is_festival,
    cal.festival_name,
    cal.is_kolkata_outage_day
FROM stg_calendar cal;
