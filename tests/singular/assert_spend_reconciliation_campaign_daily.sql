-- Reconciliation test: sum of daily campaign spend must equal sum of raw click costs (within 0.01 INR)
SELECT
    ROUND(daily_spend, 4) AS daily_spend,
    ROUND(click_spend, 4) AS click_spend,
    ROUND(ABS(daily_spend - click_spend), 4) AS abs_diff
FROM (
    SELECT
        (SELECT SUM(spend_inr) FROM fct_campaign_daily) AS daily_spend,
        (SELECT SUM(cost_inr) FROM fct_ad_clicks) AS click_spend
)
WHERE ABS(daily_spend - click_spend) >= 0.01;
