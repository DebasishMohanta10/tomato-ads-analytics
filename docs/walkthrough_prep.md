# 20-Minute AI Walkthrough Defense Guide (50% of Final Score!)

Keep this cheat sheet open while rehearsing out loud before starting your single-attempt camera+mic walkthrough.

---

## 1. *"Why is your incrementality estimate believable?"*
- **Start with the bias you caught & rejected:** *"Restaurants self-selected into Boost. I tested pre-launch parallel trends and found Wave 2 future adopters were already growing `+0.1128 ord/wk²` (`p < 0.0001`) before launch, while never-adopters were flat (`+0.0019`, `p = 0.91`). So a naive Adopter-vs-Never-Adopter DiD (`1.22×`) fails Parallel Trends (`p = 0.00033`) and overstates lift by ~2×."*
- **Triangulate across 4 clean natural experiments:**
  1. `W1_AD` vs. *not-yet-treated* `W2_AD` (`Wk 9–16 vs Wk 1–8`, PT **`p = 0.656`**): **`0.402×`** (1,000-draw cluster bootstrap CI `[0.111, 0.738]`).
  2. Reverse DiD `W2_ACT` (excl. Kolkata) vs. *already-treated* `W1_ACT`: **`0.536×`** (`[0.224, 0.849]`).
  3. Pooled Adopters-Only TWFE (`411 × 26` wks, restaurant-clustered SE, Kolkata Wk 21 excluded): **`0.693×`** (`[0.528, 0.858]`).
  4. City-Level Market ITT (`All W1 vs All W2`, PT **`p = 0.743`**): **`0.484×`** (`[0.008, 0.960]`).
- **Close with falsification checks:** Zero negative cannibalization on Wave 1 never-adopters (`+0.09 ord/wk`, `p = 0.44`), and early-stopping campaigns (`n = 61`) dropped back toward baseline after stopping (`+₹2,735/wk` active → `+₹1,036/wk` post-end).

## 2. *"Correlation versus causation in the Week-21 dip?"*
- **Refute the tempting correlate (rain):** *"Kolkata received `240.7 mm` of rain in Wk 21, so rain looks guilty at first glance. Regressing daily city orders on rain across all 9 cities (excl. Kolkata Aug 24–29) flips it: rain significantly **raises** orders (`+0.4697 ord/mm`, `p = 0.003182`)."*
- **Prove causation via a sharp natural experiment:** *"Log-additive decomposition isolates **`85.95%`** of the `−₹396,176` drop to completion rate (`Delivered / Attempt`). On the exact same days (`Aug 24–29`) inside Kolkata, Android `7.4.0` UPI failed **`64.47%` (`606 / 940`)**, while Android `7.3.5` UPI failed **`1.24%`**, and `card`/`COD`/`wallet` on `7.4.0` stayed normal (`0.95%–4.19%`). When `7.4.1` shipped on `Aug 30`, UPI failures plunged immediately to **`1.92%`** and GMV rebounded to `₹313K` in one day."*
- **Explain the masking:** *"All-India GMV looked flat (`+0.67%` / `+₹114,736`) only because Raksha Bandhan (`Aug 28`) boosted 5 other cities (`+₹612,367`)."*

## 3. *"Tell me about one wrong answer from your AI analyst (and how you fixed it)."*
- **Real Eval Run #1 Catch (`18/20` → `20/20`):** *"On our first run of the 20-question eval harness, **`E08`** (*'Which cuisine converts clicks to orders best?'*) returned `clarify / value: null` instead of `Pizza`, and stress test **`S04`** (*'exceeded 105% of daily budget'*) missed the SQL route. Both failed because my word-boundary regexes checked base verbs (`convert`, `exceed`) instead of inflected forms (`converts`, `exceeded`). Fixing the inflected patterns in both `guardrails.py` and `text_to_sql.py` moved us from **`18/20` → `20/20` (100%)** and **`9/10` → `10/10`**!"*
- **Bonus real engineering catches you can also mention (proves genuine authorship!):**
  1. **SQLite `bridge_click_attribution` Optimization (`41s+ → 1.95s`):** An unindexed CTE `LEFT JOIN` slowed the 7-day range join; replacing it with an indexed `TEMP TABLE` + `NOT EXISTS` using `idx_fct_orders_attr` dropped build time to **`1.95s`** (total warehouse build **`25.09s`**).
  2. **Order-Level vs. Click-Level New-Customer Nuance (`22` orders):** `bridge_click_attribution.sql` caught `21` orders placed *after* a prior delivered order inside the same 24h click window (+1 exact timestamp tie), tightening new-to-restaurant orders from `39,090` (`92.68%`) to **`39,068` (`92.63%`)**.
  3. **P0 Alert Binomial Noise Tuning (`292 → 0` false alarms):** Initial `fail_rate > 5%, n >= 30` fired `292` false alarms from tiny `2/30` binomial spikes. Tuning to **`fail_rate > 15%, n >= 50`** yielded **zero false positives** over 6 months and fired precisely on **`2026-08-24`** (5 days before the hotfix).
  4. **3-Layer Defense-in-Depth Security:** Pre-SQL intent blocklist + comment-stripped SQL allowlist + **SQLite C-level `conn.set_authorizer()`** (verified `5/5` kernel blocks on `DELETE`, `DROP`, `UPDATE`, `INSERT`, `PRAGMA`).
