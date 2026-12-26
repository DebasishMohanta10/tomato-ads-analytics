# Tomato Ads Analytics — Is Restaurant Advertising Actually Incremental?

**AccioJob India AI Open · Round 2 · Data Analyst (Gen AI) — Scale Track**

Six months of production data across 9 Indian cities (`2026-04-06` to `2026-10-04` IST, ~1.65M rows), a staggered Boost ad rollout natural experiment (Wave 1: `2026-06-01`, Wave 2: `2026-07-27`), and an unexplained Week-21 GMV dip in Kolkata.

---

## Repository Layout

| Path | Purpose |
|---|---|
| `data/raw/` | Extracted dataset specs (`README.md`, `metric_spec.md`, `questions.md`) and local CSV files (gitignored due to file size). |
| `models/` | Star schema / dbt-style SQL models (`staging` → `marts`) and DuckDB build scripts (**M1**). |
| `tests/` | Data quality tests (`unique`, `not_null`, `relationships`, invariant checks, and anomaly warnings) (**M1**). |
| `analysis/` | Reproducible SQL & Python scripts for Q1–Q15 (**M2**), staggered-rollout causal incrementality (**M3**), and Week-21 root cause (**M4**). |
| `semantic/` | YAML semantic layer (`metrics.yaml`), read-only guardrails, and 20-question AI analyst eval suite (**M6**). |
| `app/` | Unified FastAPI + DuckDB web app serving both dashboards (**M5**), bonus modules (**B1–B3**), and `POST /api/ask` (**M6**). |
| `docs/` | Metric spec resolutions, data dictionary, architecture diagrams, and AI evaluation report. |
| `report/` | 2-page Executive Readout & CFO Memo PDF (**M7**). |

---

## Dataset Setup (Reproduce Locally)

Raw CSV files (`orders.csv` ~75 MB, `ad_clicks.csv` ~52 MB) are intentionally excluded from Git via `.gitignore` to stay well under GitHub's large-file limits. To download and extract them locally:

```bash
curl -L -o tomato_ads_v1.zip https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797832535136-tomato_ads_v1.zip
unzip -o tomato_ads_v1.zip -d data/raw/
```

---

## Planned Deliverables Checklist

- [ ] **M1** — Star schema / dbt-style models, automated data quality tests, data dictionary & `metric_spec.md` resolutions
- [ ] **M2** — Verified SQL queries & answer table for all 15 business questions
- [ ] **M3** — Staggered-rollout incrementality analysis (DiD / TWFE, parallel trends checks, confidence intervals vs. naive ROAS)
- [ ] **M4** — Week-21 Kolkata GMV decomposition, root-cause isolation & impact sizing
- [ ] **M5** — Dual zero-login dashboards (Ads Team Console & Restaurant-Facing Portal)
- [ ] **M6** — Read-only text-to-SQL AI analyst (`POST /api/ask`) on YAML semantic layer + 20-question eval report
- [ ] **M7** — 2-page Executive Readout PDF (Page 1: CFO Memo, Page 2: Evidence & Pricing/Targeting Plan)
- [ ] **Bonus** — Budget Optimiser, GMV/Spend Forecast with Uncertainty Intervals & Automated Anomaly Alerts
