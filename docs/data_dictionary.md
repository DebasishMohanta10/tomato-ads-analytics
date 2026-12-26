# Data Dictionary & Production Anomaly Log (Milestone M1)

**Warehouse:** `data/processed/tomato_ads.db` (SQLite 3.46.1, built reproducibly via `python3 models/build_warehouse.py`)  
**Lineage:** `raw_*` (7 CSVs, `1,656,881` rows) → `stg_*` (cleaned, typed, deduplicated) → **9 Mart Tables** (`dim_*`, `fct_*`, `bridge_*`, `mart_*`)  
**Coverage:** `2026-04-06` (Dataset Week 1 / ISO Week 15) to `2026-10-04` (Dataset Week 26 / ISO Week 40), IST, 9 cities, 1,080 restaurants.

---

## Star Schema ERD

```mermaid
erDiagram
  dim_restaurant ||--o| dim_campaign : "runs (0..1)"
  dim_restaurant ||--o{ fct_orders : "receives"
  dim_restaurant ||--o{ fct_ad_clicks : "billed for"
  dim_restaurant ||--o{ mart_restaurant_weekly : "panel"
  dim_campaign ||--o{ fct_ad_clicks : "drives"
  dim_campaign ||--o{ fct_campaign_daily : "reports"
  dim_date_city ||--o{ fct_orders : "city x date"
  dim_date_city ||--o{ fct_sessions : "city x date"
  fct_ad_clicks ||--o{ bridge_click_attribution : "7d window"
  fct_orders ||--o{ bridge_click_attribution : "attributed"
```

---

## Mart Tables Reference

### 1. `dim_restaurant` (`1,080` rows · PK: `restaurant_id`)
| Column | Type | Description |
|---|---|---|
| `restaurant_id` | TEXT | Unique restaurant ID (120 per city × 9 cities). |
| `name` | TEXT | Display name. |
| `city` | TEXT | Canonical city (`Ahmedabad`, `Bengaluru`, `Chennai`, `Delhi`, `Hyderabad`, `Jaipur`, `Kolkata`, `Mumbai`, `Pune`). |
| `cuisine` | TEXT | Cuisine category (8 total). |
| `rating` | REAL | Average rating (`3.0–4.9`). |
| `rating_tier` | TEXT | `[3.0, 3.8)`, `[3.8, 4.2)`, `[4.2, 5.0]`. |
| `avg_item_price` | REAL | Menu average item price (INR). |
| `onboarded_at` | TEXT | Date restaurant joined Tomato (`YYYY-MM-DD`). |
| `rollout_wave` | INT | `1` (launch `2026-06-01`: Bengaluru, Hyderabad, Pune, Chennai) or `2` (launch `2026-07-27`: other 5 cities). |
| `city_launch_date` | TEXT | Wave launch date for the restaurant's city. |
| `ever_ran_boost` | INT | `1` if restaurant ran a Boost campaign (`411`), else `0` (`669`). |
| `campaign_id`, `campaign_start_date`, `campaign_end_date`, `campaign_start_week`, `campaign_end_week`, `objective`, `daily_budget_inr`, `cpc_bid_inr`, `campaign_ended_early` | mixed | Nullable campaign metadata for adopting restaurants. |

### 2. `dim_campaign` (`411` rows · PK: `campaign_id`)
1:1 with adopting restaurants. Adds restaurant `city`, `cuisine`, `rating`, `rating_tier`, `rollout_wave`, `city_launch_date`, plus `start_date`, `end_date`, `start_week`, `end_week`, `cpc_bid_inr`, `daily_budget_inr` (`300`/`500`/`800`/`1200`), `objective` (`orders`: `317`, `visibility`: `94`), `ended_early` (`1` for `77` campaigns ending before `2026-10-04`).

### 3. `dim_date_city` (`1,638` rows · PK: `(date, city)`)
Calendar grain (`182 days × 9 cities`) with `dataset_week` (`1–26`), `iso_week` (`15–40`), `week_start_date`, `week_end_date`, `rollout_wave`, `city_launch_date`, `is_post_city_launch`, `rain_mm`, `rain_bucket` (`0mm`, `0-10mm`, `10-25mm`, `25-50mm`, `50+mm`), `is_festival`, `festival_name`, and `is_kolkata_outage_day` (`Kolkata`, `2026-08-24`–`2026-08-29`).

### 4. `fct_orders` (`811,935` rows · PK: `order_id`)
Deduplicated order attempts (`raw_orders`: `813,135` rows; `-1,200` duplicate `order_id`s removed).
| Column | Type | Notes |
|---|---|---|
| `order_id` | TEXT | Unique PK. |
| `restaurant_id` | TEXT | FK → `dim_restaurant`. |
| `customer_id` | TEXT | Nullable (`397` NULL rows retained for GMV/counts; excluded from click joins). |
| `city` | TEXT | Canonicalized (`369` raw alias rows mapped; `0` mismatches vs `dim_restaurant`). |
| `order_ts`, `order_date`, `order_epoch` | mixed | IST timestamp, date string, and Unix seconds for indexed range joins. |
| `dataset_week`, `iso_week` | INT | Dataset Week `1–26` (`iso_week = dataset_week + 14`). |
| `platform`, `app_version`, `payment_method` | TEXT | `android`/`ios`/`web`; `UPI`/`card`/`COD`/`wallet`. |
| `items_value_inr` | REAL | Food items value — **canonical GMV basis when `is_delivered = 1`**. |
| `delivery_fee_inr`, `discount_inr` | REAL | Fees (`0/25/30/35`) and promo discounts (`0–120`). |
| `gross_value_inr`, `net_customer_paid_inr` | REAL | `items + fee`, and `items + fee - discount`. |
| `status`, `is_delivered` | TEXT/INT | `delivered` (`766,975`), `cancelled` (`32,060`), `payment_failed` (`12,900`). |

### 5. `fct_ad_clicks` (`804,876` rows · PK: `click_id`)
Billed Boost clicks (`₹7,774,394.02` total spend, avg CPC `₹9.66`, `android` `458,654`, `ios` `346,222`, `web` `0`). Includes anomaly flags `is_pre_start` (`368` rows, `₹3,560.54`) and `is_offhours_click` (`17,518` rows between `00:00–07:59` IST).

### 6. `fct_campaign_daily` (`30,821` rows · PK: `(campaign_id, date)`)
Daily ad delivery & pacing (`35,090,638` served impressions, `22,838,649` viewable = `65.08%`, `804,876` clicks, `₹7,774,394.02` spend). Includes `budget_utilization_ratio`, `excess_spend_inr`, `is_overspend_gt100` (`1,408` days), `is_overspend_gt105` (`1,084` days, `₹66,763.20` excess), and `is_pre_start` (`271` rows).

### 7. `fct_sessions` (`4,920` rows · PK: `(city, date, platform, app_version)`)
Daily traffic sessions. Flags `is_kolkata_740_bug_window` (`6` rows `2026-08-24`..`2026-08-29` totaling `7,606` sessions).

### 8. `bridge_click_attribution` (PK: `(click_id, order_id)`)
Same-restaurant post-click attribution matches where `0 <= order_epoch - click_epoch <= 604800` (7 days) and `customer_id IS NOT NULL`.
- Window flags: `in_1h`, `in_24h`, `in_48h`, `in_72h`, `in_7d`.
- **Anti-fan-out deduplication:** `is_last_touch_24h`, `is_last_touch_72h`, `is_last_touch_7d` select **at most one click per `order_id`** (`rn_latest_click = 1`).
- `is_new_to_restaurant_order`: `1` if the order is the customer's first delivered order at that restaurant (or occurred before their first delivered order).

### 9. `mart_restaurant_weekly` (`28,080` rows · PK: `(restaurant_id, dataset_week)`)
Balanced `1,080 × 26` panel combining delivered orders, attempts, GMV (`items`/`gross`/`net`), AOV, impressions, clicks, spend, active campaign days, `weekly_rain_mm`, `festival_days`, `is_post_city_launch`, and `is_kolkata_wk21` (allows clean exclusion of Kolkata Wk 21 outage in causal TWFE regressions).

---

## All 9 Planted Production Data Anomalies & Handling

| # | Anomaly | Verified Count / Impact | Warehouse Handling |
|---:|---|---|---|
| 1 | Duplicate `order_id` rows | `1,200` extras (`1,195` exact, `5` differing: `2` city, `3` `customer_id`) → `+₹647,216` raw deliv GMV | Deduplicated in `stg_orders` (prefers non-null `customer_id` + canonical city) |
| 2 | Non-canonical city aliases | `369` raw rows (`New Delhi` `102`, `Calcutta` `100`, `Bombay` `81`, `Bangalore` `86`) | Mapped to canonical names in `stg_orders`; verified `0` mismatches |
| 3 | Blank `customer_id`s | `400` raw / `397` deduped (`3` recovered from duplicate merge) | Cast to `NULL`; retained in GMV/counts, excluded from click joins |
| 4 | Pre-start clicks & impressions | `368` clicks (`₹3,560.54`, 1–3d early) + `271` impression rows (`15,400` impr.) | Flagged via `is_pre_start`; retained in billed totals, reported in sensitivity |
| 5 | Off-hours `00:00–07:59` clicks | `17,518` clicks (`₹168,103.96`; `99.94%` 72h conv vs `4.56%` daytime; `0` orders in `00–07h`) | Flagged via `is_offhours_click`; retained for Q3–Q6 reconciliation + flagged as sensitivity |
| 6 | Daily budget overspend | `1,084` campaign-days `>105%` (`₹66,763.20` excess; max `1.81×` on `CMP0132` `2026-06-12`) | Flagged via `is_overspend_gt105` & `excess_spend_inr` in `fct_campaign_daily` |
| 7 | Kolkata Android `7.4.0` UPI bug | `606 / 940` (`64.47%`) UPI failures on `2026-08-24`–`29` (`1.24%` on `7.3.5`, `1.92%` on `7.4.1`) | Preserved in facts; flagged `is_kolkata_outage_day` / `is_kolkata_wk21` for M3 exclusion |
| 8 | Selection-on-trends & Simpson's paradox | W2 future adopters grew `+0.1128 ord/wk²` pre-launch vs `+0.0019` never-adopters | Exposed via `rollout_wave` + `ever_ran_boost` in `mart_restaurant_weekly` |
| 9 | Non-delivered orders | `32,060` cancelled (`₹18.39M`) + `12,900` failed (`₹7.42M`) = `₹25.81M` non-realized | Kept in `fct_orders` for funnel/Q11; filtered via `is_delivered = 1` for GMV/ROAS/AOV |
