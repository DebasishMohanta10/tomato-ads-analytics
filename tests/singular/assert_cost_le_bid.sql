-- Invariant test: billed CPC cost_inr must never exceed campaign cpc_bid_inr (or be negative)
SELECT k.click_id, k.campaign_id, k.cost_inr, c.cpc_bid_inr
FROM fct_ad_clicks k
JOIN dim_campaign c ON k.campaign_id = c.campaign_id
WHERE k.cost_inr < 0
   OR k.cost_inr > c.cpc_bid_inr + 1e-6;
