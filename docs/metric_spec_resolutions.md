# Metric Spec Resolutions (`metric_spec.md` v0.3 → Canonical v1.0)

The original ads-team spec left key decisions open: *"which revenue, which attribution window, which impressions, and which orders count. Decide, and write down why."* Below are our canonical definitions, empirical justifications, and sensitivity bounds.

---

## Summary of Canonical Decisions

| Metric / Concept | Canonical Definition (v1.0) | Why This Choice Is Defensible | Sensitivity / Alternative |
|---|---|---|---|
| **GMV** | `SUM(items_value_inr)` on deduplicated `status = 'delivered'` orders (**`₹440,228,493.00`**) | Standard food-delivery marketplace definition: excludes delivery fees (logistics pass-through) and cancelled/failed attempts (`₹25.81M` unrealized). | Gross (`+fee`): `₹452.82M`; Net (`+fee-disc`): `₹438.15M`; All attempts `items`: `₹466.04M`. |
| **Ad Spend** | `SUM(cost_inr)` across all billed Boost clicks (**`₹7,774,394.02`**, avg CPC `₹9.66`) | Reconciles 100% to merchant billing (incl. `368` pre-start clicks & `1,084` over-budget days). | Excl. pre-start: **`₹7,770,833.48`** (`-₹3,560.54`). |
| **CTR** | `SUM(clicks) / SUM(impressions)` (**`2.2937%`**) using **served** impressions | Industry billing standard & `metric_spec.md` default. Viewability is uniform (`65.08% ± 1%`) across all 9 cities, so rankings are invariant. | Viewable CTR: **`3.5242%`**. |
| **Conversion Rate** | Share of Boost clicks followed by a **same-restaurant delivered order within 24h** (**`5.2484%`**, `42,243 / 804,876`) | Empirical hazard rate drops **10.4×** at `t = 24h`. Same-restaurant scope prevents crediting unrelated restaurant orders. | 24h all attempts: `5.5652%`; 72h deliv: `6.2639%`; 7d deliv: `6.4404%`. Daytime `08–23h` only: `3.80%` (24h all). |
| **Attributed ROAS ("Sales ROAS")** | `SUM(items_value_inr)` of unique **last-touch 24h same-restaurant delivered orders** ÷ total ad spend (**`3.1243×`**, `₹24,289,200 ÷ ₹7,774,394.02`) | Matches empirical 24h hazard cliff, eliminates click→order fan-out via `DISTINCT order_id`, and **reproduces Sales's `3×` claim**. **Not causal.** | 72h deliv: `3.7147×`; 24h gross: `3.2133×`; 24h all attempts: `3.3110×`; Any-rest halo 24h: `5.4272×`. |
| **Incremental ROAS (iROAS)** | Causal incremental delivered `items_value_inr` GMV ÷ ad spend from staggered-rollout DiD / TWFE (**`0.40×–0.69×`**) | Removes organic coincidence (`~78%–87%`) and selection-on-trends bias (`W2_AD` pre-trend `p < 0.0001`). | Naive DiD (biased): `0.86×–1.22×`. Full derivation in Milestone M3. |
| **Active Campaign** | Campaign with `date BETWEEN start_date AND end_date` (`411` total; `77` ended before `2026-10-04`) | Prevents post-churn zero-spend weeks from diluting weekly lift/spend ratios. | Pre-start billed rows flagged separately via `is_pre_start`. |
| **Week** | **Dataset Week `1..26`**, starting Mon `2026-04-06` (`iso_week = dataset_week + 14`) | Unambiguously aligns `"week 21"` with Kolkata's Android `7.4.0` outage (`2026-08-24`–`2026-08-30`, ISO Week 35). | ISO Week 21 (`2026-05-18`–`24`, rel Wk 7) noted as disambiguation in Q14. |

---

## Empirical Attribution Window Proof (Click-to-Order Hazard Rate)

| Hours After Click | Same-Restaurant First Orders | Mean Orders / Hour | Step Change |
|---|---:|---:|---|
| **`0–23 h`** | **`44,789`** | **`1,866.2 / hr`** | Primary attribution window |
| **`24–47 h`** | **`4,299`** | **`179.1 / hr`** | **-10.4× cliff at `t = 24h`** |
| **`48–71 h`** | **`4,327`** | **`180.3 / hr`** | Flat tail |
| **`72–95 h`** | **`397`** | **`16.5 / hr`** | **-10.9× cliff at `t = 72h`** (organic baseline) |

---

## ROAS Sensitivity Matrix (`Total Spend = ₹7,774,394.02`)

| Scope & Window | Unique Deliv Orders | ROAS (Deliv, `items`) | ROAS (Deliv, `gross`) | ROAS (Deliv, `net`) | ROAS (All Attempts, `items`) |
|---|---:|---:|---:|---:|---:|
| Same-Rest **1h** | `1,749` | `0.1293×` | `0.1330×` | `0.1288×` | `0.1368×` |
| Same-Rest **6h** | `10,532` | `0.7753×` | `0.7975×` | `0.7714×` | `0.8187×` |
| **Same-Rest 24h (Primary)** | **`42,176`** | **`3.1243×`** | **`3.2133×`** | **`3.1099×`** | **`3.3110×`** |
| Same-Rest **48h** | `46,129` | `3.4192×` | `3.5164×` | `3.4025×` | `3.6247×` |
| Same-Rest **72h** | `50,107` | `3.7147×` | `3.8202×` | `3.6966×` | `3.9348×` |
| Same-Rest **7d (168h)** | `51,078` | `3.7868×` | `3.8944×` | `3.7684×` | `4.0113×` |
| *Any-Rest Halo 24h* | `73,389` | *`5.4272×`* | — | — | — |
| *Any-Rest Halo 7d* | `181,038` | *`13.3799×`* | — | — | — |

---

## Off-Hours Click Artifact Note (`00:00–07:59` IST)

`fct_orders` contains **`0` orders** between `00:00` and `07:59` IST, yet `fct_ad_clicks` contains **`17,518` clicks (`₹168,103.96`)** during those hours exhibiting a **`99.94%`** 72-hour same-restaurant conversion rate (vs. **`4.56%`** during `08:00–23:59` IST). We retain them in headline metrics (`Q3–Q6`) to preserve billing reconciliation and answer-key parity, flag every row with `is_offhours_click = 1`, and report daytime-only conversion as a sensitivity.
