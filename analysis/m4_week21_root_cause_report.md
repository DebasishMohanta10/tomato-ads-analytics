# Milestone M4 — Week-21 Kolkata Root Cause & Impact Sizing Report

- **Generated (UTC):** `2026-12-26T21:33:17.779289+00:00` | **Runtime:** `2.77s`
- **Root Cause:** Android **`7.4.0`** (shipped exclusively in Kolkata, `2026-08-24`–`29`) caused a **`64.47%` UPI payment failure rate** (`606 / 940` attempts vs. `1.24%` on `7.3.5` and `1.92%` on patched `7.4.1`).
- **Decomposition:** Completion rate (`Delivered / Attempt`) explains **`85.95%`** (`₹-340,525`) of Kolkata's **`₹-396,176` (`-20.91%`)** Wk 20 → Wk 21 GMV drop.
- **Direct Impact Sizing:** **`575.0` lost orders**, **`₹326,960.07`** (at Wk 20 Android AOV) to **`₹338,576.90`** (at actual failed-cart value); **`₹-387,601.52`** vs. rain-adjusted counterfactual.
- **Rain Red Herring Debunked:** Across 9 cities (excl. Kolkata `Aug 24–29`), rain **increases** orders (`+0.4697 orders/mm`, `p = 0.003182`). Festivals lift orders by **`+52.2%`** (`708.75` vs. `465.66`/day).

## Android Version × Payment Method (Kolkata Week 21)

| Payment Method | `7.3.5` (Control) | `7.4.0` (Bugged) | `7.4.1` (Patched) | Failed Cart Value (`7.4.0`) |
|---|---:|---:|---:|---:|
| **UPI** | `4/323` (`1.24%`) | **`606/940` (`64.47%`)** | `5/260` (`1.92%`) | `₹356,833.00` |
| **card** | `0/66` (`0.0%`) | **`4/162` (`2.47%`)** | `1/40` (`2.5%`) | `₹1,755.00` |
| **COD** | `0/48` (`0.0%`) | **`7/167` (`4.19%`)** | `0/37` (`0.0%`) | `₹6,572.00` |
| **wallet** | `1/34` (`2.94%`) | **`1/105` (`0.95%`)** | `0/36` (`0.0%`) | `₹884.00` |

## All-India Week 20 → Week 21 Bridge (Raksha Bandhan Masking)

| City | Wave | Raksha Bandhan? | Wk 20 GMV | Wk 21 GMV | Diff (INR) | % Change |
|---|---:|---|---:|---:|---:|---:|
| Pune | 1 | Yes | `₹1,932,017` | `₹2,134,812` | `₹+202,795` | `+10.50%` |
| Mumbai | 2 | Yes | `₹1,663,036` | `₹1,825,199` | `₹+162,163` | `+9.75%` |
| Jaipur | 2 | Yes | `₹2,172,684` | `₹2,268,173` | `₹+95,489` | `+4.39%` |
| Ahmedabad | 2 | Yes | `₹1,964,706` | `₹2,043,020` | `₹+78,314` | `+3.99%` |
| Delhi | 2 | Yes | `₹1,968,016` | `₹2,041,622` | `₹+73,606` | `+3.74%` |
| Chennai | 1 | No | `₹1,966,286` | `₹1,967,296` | `₹+1,010` | `+0.05%` |
| Hyderabad | 1 | No | `₹1,747,256` | `₹1,718,726` | `₹-28,530` | `-1.63%` |
| Bengaluru | 1 | No | `₹1,940,365` | `₹1,866,430` | `₹-73,935` | `-3.81%` |
| Kolkata | 2 | No | `₹1,895,020` | `₹1,498,844` | `₹-396,176` | `-20.91%` |
