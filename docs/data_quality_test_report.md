# Data Quality & Observability Test Report (Milestone M1)

- **Generated (UTC):** `2026-12-26T21:27:09.143456+00:00`
- **Warehouse DB:** `data/processed/tomato_ads.db` (read-only verification)
- **Runtime:** `3.81s`
- **Error-Severity Tests:** **`87/87` PASSED**, **`0` FAILED**
- **Observability Warning Checks:** **`4`** (surfacing known planted production anomalies)

## Test Results

| Status | Suite | Test Name | Rows Flagged |
|---|---|---|---:|
| **PASS** | `schema` | `unique(dim_restaurant.restaurant_id)` | `0` |
| **PASS** | `schema` | `not_null(dim_restaurant.restaurant_id)` | `0` |
| **PASS** | `schema` | `not_null(dim_restaurant.city)` | `0` |
| **PASS** | `schema` | `accepted_values(dim_restaurant.city)` | `0` |
| **PASS** | `schema` | `not_null(dim_restaurant.cuisine)` | `0` |
| **PASS** | `schema` | `accepted_values(dim_restaurant.cuisine)` | `0` |
| **PASS** | `schema` | `not_null(dim_restaurant.rating_tier)` | `0` |
| **PASS** | `schema` | `accepted_values(dim_restaurant.rating_tier)` | `0` |
| **PASS** | `schema` | `not_null(dim_restaurant.rollout_wave)` | `0` |
| **PASS** | `schema` | `accepted_values(dim_restaurant.rollout_wave)` | `0` |
| **PASS** | `schema` | `not_null(dim_restaurant.ever_ran_boost)` | `0` |
| **PASS** | `schema` | `accepted_values(dim_restaurant.ever_ran_boost)` | `0` |
| **PASS** | `schema` | `unique(dim_campaign.campaign_id)` | `0` |
| **PASS** | `schema` | `not_null(dim_campaign.campaign_id)` | `0` |
| **PASS** | `schema` | `unique(dim_campaign.restaurant_id)` | `0` |
| **PASS** | `schema` | `not_null(dim_campaign.restaurant_id)` | `0` |
| **PASS** | `schema` | `relationships(dim_campaign.restaurant_id->dim_restaurant.restaurant_id)` | `0` |
| **PASS** | `schema` | `not_null(dim_campaign.objective)` | `0` |
| **PASS** | `schema` | `accepted_values(dim_campaign.objective)` | `0` |
| **PASS** | `schema` | `not_null(dim_campaign.daily_budget_inr)` | `0` |
| **PASS** | `schema` | `accepted_values(dim_campaign.daily_budget_inr)` | `0` |
| **PASS** | `schema` | `not_null(dim_campaign.start_date)` | `0` |
| **PASS** | `schema` | `not_null(dim_campaign.end_date)` | `0` |
| **PASS** | `schema` | `composite_unique(dim_date_city.date,city)` | `0` |
| **PASS** | `schema` | `not_null(dim_date_city.date)` | `0` |
| **PASS** | `schema` | `not_null(dim_date_city.city)` | `0` |
| **PASS** | `schema` | `accepted_values(dim_date_city.city)` | `0` |
| **PASS** | `schema` | `not_null(dim_date_city.dataset_week)` | `0` |
| **PASS** | `schema` | `not_null(dim_date_city.rain_mm)` | `0` |
| **PASS** | `schema` | `not_null(dim_date_city.is_festival)` | `0` |
| **PASS** | `schema` | `accepted_values(dim_date_city.is_festival)` | `0` |
| **PASS** | `schema` | `unique(fct_orders.order_id)` | `0` |
| **PASS** | `schema` | `not_null(fct_orders.order_id)` | `0` |
| **PASS** | `schema` | `not_null(fct_orders.restaurant_id)` | `0` |
| **PASS** | `schema` | `relationships(fct_orders.restaurant_id->dim_restaurant.restaurant_id)` | `0` |
| **PASS** | `schema` | `not_null(fct_orders.city)` | `0` |
| **PASS** | `schema` | `accepted_values(fct_orders.city)` | `0` |
| **PASS** | `schema` | `not_null(fct_orders.platform)` | `0` |
| **PASS** | `schema` | `accepted_values(fct_orders.platform)` | `0` |
| **PASS** | `schema` | `not_null(fct_orders.payment_method)` | `0` |
| **PASS** | `schema` | `accepted_values(fct_orders.payment_method)` | `0` |
| **PASS** | `schema` | `not_null(fct_orders.status)` | `0` |
| **PASS** | `schema` | `accepted_values(fct_orders.status)` | `0` |
| **PASS** | `schema` | `not_null(fct_orders.items_value_inr)` | `0` |
| **PASS** | `schema` | `unique(fct_ad_clicks.click_id)` | `0` |
| **PASS** | `schema` | `not_null(fct_ad_clicks.click_id)` | `0` |
| **PASS** | `schema` | `not_null(fct_ad_clicks.campaign_id)` | `0` |
| **PASS** | `schema` | `relationships(fct_ad_clicks.campaign_id->dim_campaign.campaign_id)` | `0` |
| **PASS** | `schema` | `not_null(fct_ad_clicks.restaurant_id)` | `0` |
| **PASS** | `schema` | `relationships(fct_ad_clicks.restaurant_id->dim_restaurant.restaurant_id)` | `0` |
| **PASS** | `schema` | `not_null(fct_ad_clicks.customer_id)` | `0` |
| **PASS** | `schema` | `not_null(fct_ad_clicks.platform)` | `0` |
| **PASS** | `schema` | `accepted_values(fct_ad_clicks.platform)` | `0` |
| **PASS** | `schema` | `not_null(fct_ad_clicks.cost_inr)` | `0` |
| **PASS** | `schema` | `composite_unique(fct_campaign_daily.campaign_id,date)` | `0` |
| **PASS** | `schema` | `not_null(fct_campaign_daily.campaign_id)` | `0` |
| **PASS** | `schema` | `relationships(fct_campaign_daily.campaign_id->dim_campaign.campaign_id)` | `0` |
| **PASS** | `schema` | `not_null(fct_campaign_daily.date)` | `0` |
| **PASS** | `schema` | `not_null(fct_campaign_daily.impressions)` | `0` |
| **PASS** | `schema` | `not_null(fct_campaign_daily.viewable_impressions)` | `0` |
| **PASS** | `schema` | `not_null(fct_campaign_daily.spend_inr)` | `0` |
| **PASS** | `schema` | `composite_unique(fct_sessions.city,date,platform,app_version)` | `0` |
| **PASS** | `schema` | `not_null(fct_sessions.city)` | `0` |
| **PASS** | `schema` | `accepted_values(fct_sessions.city)` | `0` |
| **PASS** | `schema` | `not_null(fct_sessions.platform)` | `0` |
| **PASS** | `schema` | `accepted_values(fct_sessions.platform)` | `0` |
| **PASS** | `schema` | `not_null(fct_sessions.sessions)` | `0` |
| **PASS** | `schema` | `composite_unique(bridge_click_attribution.click_id,order_id)` | `0` |
| **PASS** | `schema` | `not_null(bridge_click_attribution.click_id)` | `0` |
| **PASS** | `schema` | `relationships(bridge_click_attribution.click_id->fct_ad_clicks.click_id)` | `0` |
| **PASS** | `schema` | `not_null(bridge_click_attribution.order_id)` | `0` |
| **PASS** | `schema` | `relationships(bridge_click_attribution.order_id->fct_orders.order_id)` | `0` |
| **PASS** | `schema` | `not_null(bridge_click_attribution.is_last_touch_24h)` | `0` |
| **PASS** | `schema` | `accepted_values(bridge_click_attribution.is_last_touch_24h)` | `0` |
| **PASS** | `schema` | `composite_unique(mart_restaurant_weekly.restaurant_id,dataset_week)` | `0` |
| **PASS** | `schema` | `not_null(mart_restaurant_weekly.restaurant_id)` | `0` |
| **PASS** | `schema` | `relationships(mart_restaurant_weekly.restaurant_id->dim_restaurant.restaurant_id)` | `0` |
| **PASS** | `schema` | `not_null(mart_restaurant_weekly.dataset_week)` | `0` |
| **PASS** | `schema` | `not_null(mart_restaurant_weekly.gmv_items_inr)` | `0` |
| **PASS** | `schema` | `not_null(mart_restaurant_weekly.ad_spend_inr)` | `0` |
| **PASS** | `singular_assert` | `assert_balanced_weekly_panel_28080` | `0` |
| **PASS** | `singular_assert` | `assert_cost_le_bid` | `0` |
| **PASS** | `singular_assert` | `assert_discount_le_items` | `0` |
| **PASS** | `singular_assert` | `assert_no_city_mismatch_orders` | `0` |
| **PASS** | `singular_assert` | `assert_no_fanout_last_touch_24h` | `0` |
| **PASS** | `singular_assert` | `assert_spend_reconciliation_campaign_daily` | `0` |
| **PASS** | `singular_assert` | `assert_viewable_le_served` | `0` |
| **WARN** | `observability_warn` | `warn_daily_budget_overspend_gt105` | `1,084` |
| **WARN** | `observability_warn` | `warn_kolkata_upi_failure_spike` | `6` |
| **WARN** | `observability_warn` | `warn_offhours_clicks` | `17,518` |
| **WARN** | `observability_warn` | `warn_pre_start_clicks` | `368` |
