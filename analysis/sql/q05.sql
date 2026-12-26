-- Q5: What was total ad spend?
SELECT
    ROUND(SUM(cost_inr), 2) AS total_ad_spend_inr,
    ROUND(SUM(CASE WHEN is_pre_start = 0 THEN cost_inr ELSE 0 END), 2) AS spend_excl_prestart_inr,
    ROUND(SUM(CASE WHEN is_pre_start = 1 THEN cost_inr ELSE 0 END), 2) AS prestart_spend_inr,
    COUNT(*) AS total_clicks,
    ROUND(AVG(cost_inr), 4) AS avg_cpc_inr
FROM fct_ad_clicks;
