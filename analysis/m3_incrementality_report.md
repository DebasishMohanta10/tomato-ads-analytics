# Milestone M3 — Causal Incrementality & Econometric Report

- **Generated (UTC):** `2026-12-26T21:33:14.726347+00:00` | **Runtime:** `1.61s`
- **Headline Finding:** Sales's 24h attributed ROAS is **`3.1243×`**, but clean staggered-rollout causal estimators place **true incremental ROAS at `0.31×–0.69×`** (`TWFE: 0.693×`, 95% CI `[0.5282, 0.8577]` → **`22.18%` incremental share**).

## 1. Pre-Launch Parallel Trends Audit

| Comparison | Pre-Window | Diff Slope (`ord/wk²`) | SE | `p`-value | Pass (5%)? |
|---|---|---:|---:|---:|---|
| `W1_AD_minus_W2_AD_wk1_8` | `Wk 1-8` | `+0.0277` | `0.0623` | `0.65627` | **PASS** |
| `W1_ALL_minus_W2_ALL_wk1_8` | `Wk 1-8` | `+0.0123` | `0.0376` | `0.74339` | **PASS** |
| `W1_NA_minus_W2_NA_wk1_8` | `Wk 1-8` | `+0.0067` | `0.0487` | `0.89040` | **PASS** |
| `W1_AD_minus_W1_NA_wk1_8` | `Wk 1-8` | `+0.0758` | `0.0541` | `0.16142` | **PASS** |
| `W2_AD_minus_W2_NA_wk1_16` | `Wk 1-16` | `+0.1109` | `0.0309` | `0.00033` | **FAIL (BIASED)** |

## 2. Estimator Comparison (Sales vs. Biased Naive DiD vs. Clean Causal Designs)

| Estimator | Validity | ATT Orders/Wk | ATT GMV/Wk | Spend (INR) | **iROAS (95% CI)** | Bootstrap 95% CI |
|---|---|---:|---:|---:|---:|---|
| Sales 24h Last-Touch (Descriptive) | Not Causal | — | — | `₹7,774,394` | **`3.124×`** | — |
| **TWFE Adopters-Only (`411` × `26` wks, excl. Kol Wk 21)** | **CLEAN** | `1.26/₹1K` | — | `₹7,774,394` | **`0.693×` `[0.53, 0.86]`** | Clustered SE `0.084` |
| W1 Adopters vs Not-Yet-Treated W2 Adopters (Wk 9-16) | `CLEAN` | `+1.31` | `₹+553` | `₹1,905,953` | **`0.402×` `[0.10, 0.71]`** | `[0.11, 0.74]` |
| W1 Adopters vs Not-Yet-Treated W2 Adopters (Steady Wk 11-16) | `CLEAN` | `+1.63` | `₹+695` | `₹1,713,356` | **`0.421×` `[0.14, 0.70]`** | — |
| Full-Duration W1 vs W2 Adopters (Wk 11-16) | `CLEAN` | `+1.43` | `₹+534` | `₹1,356,330` | **`0.309×` `[0.04, 0.58]`** | — |
| Reverse DiD: W2 Active (excl Kol) vs W1 Active (Wk 19-26) | `CLEAN` | `+2.15` | `₹+948` | `₹2,362,780` | **`0.536×` `[0.22, 0.85]`** | — |
| City-Level Market ITT (All W1 vs All W2, Wk 9-16) | `CLEAN` | `+0.49` | `₹+240` | `₹1,905,953` | **`0.484×` `[0.01, 0.96]`** | `[0.05, 0.94]` |
| Cannibalization Test (W1 Never-Adopters vs W2 Never-Adopters) | `CLEAN` | `+0.10` | `₹+105` | `₹0` | *(₹0 spend)* | — |
| Naive DiD: W1 Adopters vs W1 Never-Adopters | `BIASED_PRETREND` | `+2.33` | `₹+1,181` | `₹1,905,953` | **`0.858×` `[0.59, 1.12]`** | — |
| Naive DiD: W2 Adopters vs W2 Never-Adopters (All) | `FAILS_PT` | `+3.14` | `₹+1,774` | `₹3,495,588` | **`1.208×` `[0.97, 1.44]`** | — |
| Naive DiD: W2 Adopters vs W2 Never-Adopters (excl Kol) | `FAILS_PT` | `+3.17` | `₹+1,808` | `₹2,880,626` | **`1.224×` `[0.96, 1.49]`** | — |

## 3. Early-Stopper Turn-Off Check

- Among **`61`** early-ending campaigns (out of `77` total): excess weekly GMV vs. same-city never-adopters rose from **`₹+6,174` (pre)** → **`₹+8,909` (active, `₹+2,735` lift)** → **`₹+7,210` (post-end, `₹+1,036` vs pre)**.

## 4. Heterogeneous iROAS (with Empirical-Bayes Shrinkage)

| Dimension | Segment | `nT / nC` | Spend (`Wk 9–16`) | Raw iROAS (`95% CI`) | **EB Shrunk iROAS** |
|---|---|---:|---:|---:|---:|
| `objective` | `orders` | `139/178` | `₹1,536,572` | `0.429× [0.08, 0.78]` | **`0.417×`** |
| `objective` | `visibility` | `34/60` | `₹369,381` | `0.332× [-0.30, 0.97]` | **`0.383×`** |
| `rating_tier` | `[3.0, 3.8)` | `10/18` | `₹104,608` | `0.273× [-0.89, 1.44]` | **`0.389×`** |
| `rating_tier` | `[3.8, 4.2)` | `66/81` | `₹755,510` | `0.621× [0.16, 1.08]` | **`0.495×`** |
| `rating_tier` | `[4.2, 5.0]` | `97/139` | `₹1,045,835` | `0.257× [-0.17, 0.68]` | **`0.335×`** |
| `daily_budget_inr` | `300` | `36/49` | `₹386,531` | `0.148× [-0.64, 0.93]` | **`0.351×`** |
| `daily_budget_inr` | `500` | `53/77` | `₹588,850` | `0.260× [-0.22, 0.74]` | **`0.346×`** |
| `daily_budget_inr` | `800` | `34/60` | `₹373,010` | `0.879× [0.16, 1.60]` | **`0.510×`** |
| `daily_budget_inr` | `1200` | `50/52` | `₹557,562` | `0.451× [-0.13, 1.03]` | **`0.417×`** |
| `cuisine` | `Biryani` | `23/31` | `₹235,129` | `0.752× [-0.16, 1.66]` | **`0.457×`** |
| `cuisine` | `Chinese` | `19/24` | `₹198,511` | `0.809× [-0.10, 1.72]` | **`0.466×`** |
| `cuisine` | `Desserts` | `21/31` | `₹241,386` | `0.513× [-0.10, 1.13]` | **`0.434×`** |
| `cuisine` | `Healthy` | `23/34` | `₹251,666` | `0.879× [-0.11, 1.87]` | **`0.466×`** |
| `cuisine` | `North Indian` | `23/34` | `₹263,552` | `0.297× [-0.46, 1.05]` | **`0.379×`** |
| `cuisine` | `Pizza` | `20/33` | `₹238,690` | `-0.014× [-1.11, 1.09]` | **`0.355×`** |
| `cuisine` | `South Indian` | `20/22` | `₹205,212` | `0.232× [-0.59, 1.05]` | **`0.370×`** |
| `cuisine` | `Street Food` | `24/29` | `₹271,807` | `-0.048× [-0.50, 0.40]` | **`0.207×`** |
| `wave1_city` | `Bengaluru` | `42/238` | `₹463,249` | `0.561× [0.09, 1.03]` | **`0.467×`** |
| `wave1_city` | `Chennai` | `46/238` | `₹524,293` | `0.370× [-0.14, 0.88]` | **`0.390×`** |
| `wave1_city` | `Hyderabad` | `44/238` | `₹474,863` | `0.247× [-0.22, 0.71]` | **`0.338×`** |
| `wave1_city` | `Pune` | `41/238` | `₹443,548` | `0.438× [-0.09, 0.96]` | **`0.415×`** |
