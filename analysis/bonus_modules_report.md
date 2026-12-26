# Bonus Modules Report (+30 pts): Budget Optimiser, Forecast & Anomaly Alerts

- **Generated (UTC):** `2026-12-26T21:52:43.006932+00:00` | **Runtime:** `2.25s`

## Bonus 1 — Budget Optimiser (Empirical-Bayes + Concave Diminishing Returns)

- **At `±50%` shift cap across cuisines (`₹7,774,394.02` fixed budget):** projected incremental GMV rises from **`₹3,027,472`** (`0.389×`) to **`₹3,089,056`** (`0.397×`) — **`+₹61,585` (`+2.03%`)**!

| Cuisine | EB iROAS | Baseline Spend | Optimized Spend (`±50%`) | Delta % |
|---|---:|---:|---:|---:|
| Healthy | `0.466×` | `₹1,064,650` | `₹1,410,937` | `+32.5%` |
| Chinese | `0.466×` | `₹842,668` | `₹1,114,360` | `+32.2%` |
| Biryani | `0.457×` | `₹989,290` | `₹1,256,537` | `+27.0%` |
| Desserts | `0.434×` | `₹964,743` | `₹1,106,524` | `+14.7%` |
| North Indian | `0.379×` | `₹1,092,618` | `₹958,590` | `-12.3%` |
| South Indian | `0.370×` | `₹719,081` | `₹600,324` | `-16.5%` |
| Pizza | `0.355×` | `₹1,032,756` | `₹792,829` | `-23.2%` |
| Street Food | `0.207×` | `₹1,068,586` | `₹534,293` | `-50.0%` |

## Bonus 2 — 6-Week GMV Forecast w/ 80% & 95% Prediction Intervals

- **Model:** OLS (linear trend + festival city-days) with Kolkata Wk 21 midpoint imputation
- **Backtest (`Wk 22–26`, trained on `Wk 1–21`):** **MAPE = `1.37%`**, RMSE = `₹309,664`

| Week | Dates | Point Forecast (INR) | 80% CI | 95% CI | Spend Forecast (INR) |
|---:|---|---:|---|---|---:|
| Wk 27 | `2026-10-05..2026-10-11` | `₹17,307,356` | `[₹17,094,470, ₹17,520,242]` | `[₹16,981,782, ₹17,632,930]` | `₹605,280` |
| Wk 28 | `2026-10-12..2026-10-18` | `₹17,340,817` | `[₹17,125,941, ₹17,555,694]` | `[₹17,012,199, ₹17,669,436]` | `₹600,269` |
| Wk 29 | `2026-10-19..2026-10-25` | `₹17,374,279` | `[₹17,157,298, ₹17,591,260]` | `[₹17,042,442, ₹17,706,116]` | `₹595,257` |
| Wk 30 | `2026-10-26..2026-11-01` | `₹17,407,740` | `[₹17,188,545, ₹17,626,936]` | `[₹17,072,516, ₹17,742,964]` | `₹590,246` |
| Wk 31 | `2026-11-02..2026-11-08` | `₹17,441,202` | `[₹17,219,684, ₹17,662,719]` | `[₹17,102,426, ₹17,779,977]` | `₹585,235` |
| Wk 32 | `2026-11-09..2026-11-15` | `₹17,474,663` | `[₹17,250,720, ₹17,698,606]` | `[₹17,132,178, ₹17,817,148]` | `₹580,223` |

## Bonus 3 — Automated Anomaly Alerts Engine

- **P0 First Trigger Proof:** Fires **`2026-08-24`** on Kolkata Android `7.4.0` UPI — **5 days before the `2026-08-30` hotfix**!
- **Summary:** `6` P0 alerts, `14` P1 alerts (`1,084` over-budget days / `₹66,763.20` excess), `1` P2 alerts.
