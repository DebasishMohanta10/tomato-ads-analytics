# Milestone M2 — Verified Answers to All 15 Business Questions

- **Generated (UTC):** `2026-12-26T21:33:12.478531+00:00`
- **Total SQL Runtime:** `14.55s` (read-only SQLite marts)
- **Verification:** `15/15` headline assertions match independent Python raw-CSV audit.

## Master Answer Table

| Q# | Question | Headline Answer | SQL File | Sensitivity / Notes |
|---:|---|---|---|---|
| **Q1** | What was total GMV over the six months? | **`₹440,228,493.00`** | [`q01.sql`](sql/q01.sql) | Gross `₹452,819,303.00`; Net `₹438,146,397.00`; All attempts `₹466,038,637.00` |
| **Q2** | How many restaurants ran Boost at least once? | **`411`** | [`q02.sql`](sql/q02.sql) | Identical across campaigns, clicks & impressions (`38.06%` of `1,080`) |
| **Q3** | What is the overall CTR of Boost? | **`2.2937%`** (served) | [`q03.sql`](sql/q03.sql) | Viewable CTR: `3.5242%` (`804,876` / `35,090,638` served) |
| **Q4** | What share of Boost clicks led to an order? | **`5.2484%`** | [`q04.sql`](sql/q04.sql) | 24h all: `5.5652%`; 72h deliv: `6.2639%`; daytime 08–23h all: `3.8%` vs off-hours 72h: `99.94%` |
| **Q5** | What was total ad spend? | **`₹7,774,394.02`** | [`q05.sql`](sql/q05.sql) | Avg CPC `₹9.66`; excl. pre-start: `₹7,770,833.48` |
| **Q6** | What is the ROAS of Boost the way sales measures it? | **`3.1243×`** | [`q06.sql`](sql/q06.sql) | 24h gross: `3.2133×`; 72h deliv: `3.7147×`; **true causal iROAS = `0.40×–0.69×` (M3)** |
| **Q7** | Which city has the highest CTR? | **`Ahmedabad`** (`3.3280%`) | [`q07.sql`](sql/q07.sql) | Also #1 viewable (`5.1146%`); lowest: `Delhi` (`1.8242%`) |
| **Q8** | Which cuisine converts clicks to orders best? | **`Pizza`** (`5.9735%`) | [`q08.sql`](sql/q08.sql) | 72h deliv: `7.1095%`; #2 `Street Food` (`5.7498%`) |
| **Q9** | After launch, is the average order value different at restaurants that ran Boost? | **`No (-0.36 INR)`** | [`q09.sql`](sql/q09.sql) | Boost `₹573.55` vs Non-Boost `₹573.92`; **Simpson's paradox** in post-Jun-1 (`+8.32`) |
| **Q10** | Which week had the lowest GMV in Kolkata, and by how much did it fall? | **Wk `21`** (ISO `35`): **`₹-396,176` (`-20.91%`)** | [`q10.sql`](sql/q10.sql) | `₹1,498,844` vs Wk 20 `₹1,895,020`; vs prior 4-wk `-19.17%` |
| **Q11** | What share of orders were cancelled, and what share failed at payment? | **Cancelled `3.95%` / Failed `1.59%`** | [`q11.sql`](sql/q11.sql) | `32,060` cancelled, `12,900` failed, `766,975` delivered (`94.46%`) |
| **Q12** | Which restaurant spent the most on Boost, and how much? | **`RCHE093`** (`₹40,783.67`) | [`q12.sql`](sql/q12.sql) | Che Street Food Kitchen 93 (Chennai, Street Food, `3,345` clicks) |
| **Q13** | What share of all ad spend comes from the top 10% of advertisers? | **`18.83%`** (top `41`) | [`q13.sql`](sql/q13.sql) | Top `42` (`CEIL(41.1)`): `19.26%` (`₹1,497,052.76`) |
| **Q14** | How did all-India GMV change in week 21 compared with week 20? | **`₹+114,736` (`+0.67%`)** | [`q14.sql`](sql/q14.sql) | Raksha Bandhan masked Kolkata! ISO Wk 21 vs 20: `-0.71%` |
| **Q15** | How many distinct customers clicked an ad and then ordered from that restaurant? | **`34,483`** (24h deliv) | [`q15.sql`](sql/q15.sql) | 24h all: `36,211`; 72h deliv: `39,586`; ever deliv: `43,177` |

## Q7 — CTR by City

| City | Wave | Clicks | Served Impr. | Viewable Impr. | Served CTR | Viewable CTR |
|---|---:|---:|---:|---:|---:|---:|
| Ahmedabad | 2 | 73,929 | 2,221,401 | 1,445,438 | 3.3280% | 5.1146% |
| Mumbai | 2 | 73,812 | 2,633,825 | 1,713,026 | 2.8025% | 4.3089% |
| Chennai | 1 | 118,891 | 4,367,656 | 2,839,361 | 2.7221% | 4.1872% |
| Kolkata | 2 | 62,888 | 2,384,405 | 1,550,908 | 2.6375% | 4.0549% |
| Hyderabad | 1 | 110,416 | 4,857,863 | 3,162,585 | 2.2729% | 3.4913% |
| Jaipur | 2 | 81,418 | 3,613,159 | 2,348,556 | 2.2534% | 3.4667% |
| Pune | 1 | 103,396 | 5,289,426 | 3,447,034 | 1.9548% | 2.9996% |
| Bengaluru | 1 | 112,869 | 6,035,995 | 3,933,382 | 1.8699% | 2.8695% |
| Delhi | 2 | 67,257 | 3,686,908 | 2,398,359 | 1.8242% | 2.8043% |

## Q8 — Click-to-Order Conversion by Cuisine

| Cuisine | Clicks | 24h Deliv Clicks | 24h Deliv % | 24h All % | 72h Deliv % | 7d Deliv % |
|---|---:|---:|---:|---:|---:|---:|
| Pizza | 106,520 | 6,363 | 5.9735% | 6.3284% | 7.1095% | 7.3019% |
| Street Food | 106,404 | 6,118 | 5.7498% | 6.1022% | 6.9114% | 7.1200% |
| Chinese | 89,556 | 4,768 | 5.3240% | 5.6512% | 6.3424% | 6.5557% |
| Healthy | 108,399 | 5,688 | 5.2473% | 5.5646% | 6.1938% | 6.3414% |
| South Indian | 76,598 | 3,993 | 5.2129% | 5.5367% | 6.2639% | 6.4532% |
| Desserts | 98,356 | 4,963 | 5.0460% | 5.3286% | 6.0068% | 6.1582% |
| North Indian | 113,895 | 5,542 | 4.8659% | 5.1416% | 5.7974% | 5.9529% |
| Biryani | 105,148 | 4,808 | 4.5726% | 4.8769% | 5.5037% | 5.6663% |

## Q9 — AOV Simpson's Paradox Check

| Slice | Boost AOV (INR) | Non-Boost AOV (INR) | Diff (INR) |
|---|---:|---:|---:|
| `post_city_launch_all` | ₹573.55 | ₹573.92 | -0.36 |
| `pre_city_launch_all` | ₹584.57 | ₹565.93 | +18.64 |
| `post_june1_naive_all` | ₹578.55 | ₹570.23 | +8.32 |
| `wave1_pre` | ₹561.83 | ₹583.47 | -21.65 |
| `wave1_post` | ₹560.69 | ₹584.1 | -23.42 |
| `wave2_pre` | ₹592.37 | ₹558.05 | +34.32 |
| `wave2_post` | ₹589.44 | ₹557.39 | +32.05 |

## Q12 — Top 5 Advertisers by Spend

| Restaurant ID | Name | City | Cuisine | Rating | Clicks | Spend (INR) |
|---|---|---|---|---:|---:|---:|
| `RCHE093` | Che Street Food Kitchen 93 | Chennai | Street Food | 4.9 | 3,345 | ₹40,783.67 |
| `RBEN091` | Ben South Indian Kitchen 91 | Bengaluru | South Indian | 4.1 | 3,405 | ₹39,767.56 |
| `RCHE101` | Che North Indian Kitchen 101 | Chennai | North Indian | 4.1 | 3,095 | ₹39,553.13 |
| `RBEN092` | Ben Pizza Kitchen 92 | Bengaluru | Pizza | 4.3 | 3,059 | ₹39,118.87 |
| `RHYD079` | Hyd Pizza Kitchen 79 | Hyderabad | Pizza | 4.0 | 3,342 | ₹39,071.56 |
