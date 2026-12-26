-- Observability warning: campaign-days exceeding 105% of configured daily_budget_inr (expected: 1,084 rows)
SELECT campaign_id, date, spend_inr, daily_budget_inr, excess_spend_inr
FROM fct_campaign_daily
WHERE is_overspend_gt105 = 1;
