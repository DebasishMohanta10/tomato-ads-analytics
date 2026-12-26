# Tomato Ads Executive Readout & CFO Memo (2 Pages)

**PDF:** [`report/Tomato_Ads_Executive_Readout.pdf`](Tomato_Ads_Executive_Readout.pdf) | **Print HTML:** [`report/executive_readout.html`](executive_readout.html)

---

## Page 1 — Standalone CFO Memo

- **TO:** CFO, VP Ads & VP Engineering
- **FROM:** Debasish, Data Analytics
- **DATE:** December 2026
- **DATA WINDOW:** `2026-04-06` to `2026-10-04` IST (`1,656,881` raw / `1,655,681` deduplicated rows, 9 cities, 1,080 restaurants)

### Executive Verdict
Boost is **not** a `3×` incremental growth engine. Sales's **`3.1243×`** figure measures 24-hour last-touch attributed GMV (`₹24,289,200 ÷ ₹7,774,394.02`). Using the staggered rollout as a natural experiment, **true causal incremental ROAS is `0.31×–0.69×`** (`TWFE: 0.693×`, `95% CI [0.528, 0.858]`) — meaning **`78%–87%` of attributed orders would have happened anyway**. **Do not kill Boost** (zero cannibalization of non-adopters, `p = 0.44`); **reprice, retarget, enforce billing caps, and add payment release guardrails**.

### ROAS Truth Table
| Estimator | Validity | Total Inc. GMV | Spend | ROAS / iROAS (`95% CI`) |
|---|---|---:|---:|---:|
| Sales 24h Last-Touch | Not causal | `₹24,289,200` | `₹7,774,394` | **`3.124×`** |
| Naive W2 DiD (excl. Kol) | FAILS PT (`p=0.00033`) | `₹3,526,233` | `₹2,880,626` | `1.224× [0.96, 1.49]` |
| W1 vs Not-Yet-Treated W2 (`Wk 9–16`) | **CLEAN** (`p=0.656`) | `₹765,842` | `₹1,905,953` | **`0.402× [0.10, 0.71]`** |
| Reverse W2 Active vs W1 Active | **CLEAN** | `₹1,267,176` | `₹2,362,780` | **`0.536× [0.22, 0.85]`** |
| Pooled Adopters-Only TWFE (`411×26`) | **CLEAN** (headline) | `₹5,387,479` | `₹7,774,394` | **`0.693× [0.53, 0.86]`** |
| City-Level Market ITT (`All W1 vs W2`) | **CLEAN** (`p=0.743`) | `₹922,348` | `₹1,905,953` | **`0.484× [0.01, 0.96]`** |
| Cannibalization (`W1_NA vs W2_NA`) | **CLEAN** | `+₹258,582` | `₹0` | `p = 0.44` (no loss) |

### Key Risks & Week-21 Root Cause
- **Early churn:** `77 / 411` (`18.7%`) advertisers stopped before `2026-10-04`.
- **Over-billing:** `1,084` campaign-days exceeded `105%` of daily budget (**`₹66,763.20` excess**; worst `CMP0132` at `1.81×`).
- **Week-21 Kolkata outage:** `-₹396,176` (`-20.91%`) vs. Wk 20 caused by **Android `7.4.0` UPI failures (`64.47%`, `606 / 940`)** vs `1.24%` on `7.3.5` and `1.92%` on `7.4.1` (`Aug 30`). Accounts for **`85.95%`** of log-additive GMV loss (**`₹326,960–₹338,577`** direct lost GMV). Rain (`240.7 mm`) is a red herring (`+0.4697 ord/mm`, `p = 0.0032`); Raksha Bandhan (`Aug 28`) masked Kolkata in All-India GMV (`+0.67%`).

---

## Page 2 — Evidence & 4-Point Action Plan

1. **Reprice Boost CPC (`₹9.66 → ₹4.50–₹5.50`):** At `₹4.80` CPC, TWFE iROAS flips **`0.69× → 1.39×` GMV**. Consider hybrid Pay-per-New-Customer pricing (floor bids for returning diners).
2. **Retarget High-iROAS Discovery Segments:** Shift budget from `4.2+` rating (`0.26×`), `visibility` (`0.33×`), `Pizza` (`-0.01×`), and `Street Food` (`-0.05×`) toward **`[3.8, 4.2)` rating (`0.62×`)**, **`orders` (`0.43×`)**, **`Healthy`/`Chinese`/`Biryani` (`0.75–0.88×`)**, and **`₹800/day` tier (`0.88×`)**. Bonus Optimiser yields **`+₹61,585` (`+2.03%`)** at `±50%` shift cap.
3. **Fix Billing Caps & Audit Off-Hours Pipeline:** Enforce hard server-side pacing (`≤102%`), issue **`₹66,763` goodwill credit**, show dual metrics (`24h Attributed` + `Causal Incremental`) in the Restaurant Portal, and investigate `17,518` `00:00–07:59` clicks (`99.94%` 72h conv).
4. **Payment Canary & P0 Rollback Guardrails:** Mandate 1%→10%→100% rollouts with automated `P0` alerts when `app_version × payment_method` exceeds `15%` fail rate (`n ≥ 50`) — catches Android `7.4.0` on **`2026-08-24`** (5 days early, 0 false alarms).
