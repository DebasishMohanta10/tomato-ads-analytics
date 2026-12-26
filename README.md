# Tomato Ads Analytics — Is Restaurant Advertising Actually Incremental?

**AccioJob India AI Open · Round 2 · Data Analyst (Gen AI) — Scale Track**  
End-to-end, zero-dependency (**Python 3.13 stdlib + SQLite 3.46 + vanilla interactive SVG**) analytics platform auditing 1.65M production rows (`2026-04-06` to `2026-10-04` IST, 9 cities, 1,080 restaurants).

---

## Executive Findings

1. **Sales's "3× ROAS" claim is real arithmetically — and misleading causally.** Under 24h last-touch same-restaurant delivered `items_value_inr` attribution, Boost yields **`3.1243×` ROAS** (`₹24,289,200 ÷ ₹7,774,394.02`). Across **4 clean staggered-rollout causal estimators**, true **incremental ROAS (iROAS) is `0.31×–0.69×`** (`TWFE: 0.693×`, `95% CI [0.528, 0.858]`) — **`78%–87%` of attributed orders were organic**.
2. **Naive DiD fails Parallel Trends (`p = 0.00033`).** Wave 2 future adopters grew `+0.1128 ord/wk²` pre-launch vs `+0.0019` for never-adopters, biasing naive DiD upward (`0.86×–1.22×`). Using Wave 1 vs. *not-yet-treated* Wave 2 adopters restores parallel trends (`p = 0.656`).
3. **Week-21 Kolkata crash (`−₹396,176` / `−20.91%`) is an engineering bug, NOT rain.** Android **`7.4.0`** (Kolkata only, `Aug 24–29`) drove **UPI `payment_failed` to `64.47%` (`606 / 940`)** vs `1.24%` on `7.3.5` and `1.92%` after the `7.4.1` hotfix (`Aug 30`), explaining **`85.95%`** of the log-additive drop (`₹326,960–₹338,577` direct loss). Rain (`240.7 mm`) is a red herring (`+0.4697 ord/mm`, `p = 0.0032`).
4. **Conversion ≠ Incrementality paradox.** `Pizza` (`5.97%`) and `Street Food` (`5.75%`) convert best yet yield `−0.01×` / `−0.05×` iROAS, while `Healthy` (`0.88×`), `Chinese` (`0.81×`), `Biryani` (`0.75×`), and `[3.8, 4.2)` discovery restaurants (`0.62×`) deliver the strongest lift.

---

## Completed Deliverables & Verification Scorecard (`130 / 130` Scope)

| Milestone | Pts | Key Artifacts | Verified Status |
|---|---:|---|---|
| **M1 — Data Models & Tests** | 12 | [`models/build_warehouse.py`](models/build_warehouse.py), [`models/schema.yml`](models/schema.yml), [`docs/data_dictionary.md`](docs/data_dictionary.md), [`docs/metric_spec_resolutions.md`](docs/metric_spec_resolutions.md) | **`87/87` ERROR tests PASS** + 4 observability warnings ([report](docs/data_quality_test_report.md)) |
| **M2 — 15 Business Questions** | 15 | [`analysis/sql/q01.sql`](analysis/sql/q01.sql)..`q15.sql`, [`analysis/q01_q15_answers.md`](analysis/q01_q15_answers.md) | **`15/15` SQL parity assertions PASS** |
| **M3 — Incrementality** | 20 | [`analysis/run_m3_incrementality.py`](analysis/run_m3_incrementality.py), [`analysis/m3_incrementality_report.md`](analysis/m3_incrementality_report.md) | **4 clean estimators + 1,000-draw bootstrap CI + EB shrinkage** |
| **M4 — Week-21 Root Cause** | 15 | [`analysis/run_m4_week21_root_cause.py`](analysis/run_m4_week21_root_cause.py), [`analysis/m4_week21_root_cause_report.md`](analysis/m4_week21_root_cause_report.md) | **`85.95%` completion decomposition + rain refutation** |
| **M5 — Dual Dashboards** | 10 | [`streamlit_app.py`](streamlit_app.py) (Streamlit Cloud) + [`app/server.py`](app/server.py) & [`app/static/`](app/static/) | **Zero-login, interactive filters, `22/22` live HTTP tests PASS** |
| **M6 — AI Analyst (`/api/ask`)** | 18 | [`semantic/metrics.yaml`](semantic/metrics.yaml), [`semantic/guardrails.py`](semantic/guardrails.py), [`semantic/text_to_sql.py`](semantic/text_to_sql.py), [`docs/ai_eval_report.md`](docs/ai_eval_report.md) | **`20/20` official eval + `10/10` stress + `5/5` C-authorizer blocks** |
| **M7 — 2-Page Readout & CFO Memo** | 10 | [`report/Tomato_Ads_Executive_Readout.pdf`](report/Tomato_Ads_Executive_Readout.pdf), [`report/executive_readout.html`](report/executive_readout.html), [`report/executive_readout.md`](report/executive_readout.md) | **Strictly 2 A4 pages (`%PDF-1.4`, `/Count 2`)** |
| **Bonus (+30)** | +30 | [`analysis/run_bonus_modules.py`](analysis/run_bonus_modules.py), [`analysis/bonus_modules_report.md`](analysis/bonus_modules_report.md) | Optimiser **`+2.03%`** · Forecast **`1.37%` MAPE** · P0 alerts **`2026-08-24`** |

---

## Live Architecture

```mermaid
flowchart LR
  U["Browser / Automated Grader<br/>(Zero Login)"] --> S["app/server.py<br/>ThreadingHTTPServer + CORS"]
  S --> UI["app/static/ (6-Tab SVG UI)<br/>Ads Console | Restaurant Portal | AI Analyst"]
  S --> R["/report & /report/pdf<br/>2-Page CFO Memo"]
  S -->|"POST /api/ask"| AI["semantic/text_to_sql.py<br/>metrics.yaml + Optional LLM"]
  AI --> G["semantic/guardrails.py<br/>Intent + SQL Allowlist + C set_authorizer"]
  G --> DB[("SQLite 3.46 (mode=ro)<br/>tomato_ads.db")]
  S --> DB
```

---

## Quickstart (Reproduce Everything Locally)

```bash
# 1. Download & extract dataset (raw CSVs are gitignored due to 75 MB / 52 MB size)
curl -L -o tomato_ads_v1.zip https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797832535136-tomato_ads_v1.zip
unzip -o tomato_ads_v1.zip -d data/raw/

# 2. Build warehouse, verify all tests, run M2-M4 + Bonus + regenerate PDF
python3 models/build_warehouse.py
python3 tests/run_data_tests.py
python3 analysis/run_15_questions.py
python3 analysis/run_m3_incrementality.py
python3 analysis/run_m4_week21_root_cause.py
python3 analysis/run_bonus_modules.py
python3 semantic/eval_ai_analyst.py
python3 report/generate_pdf.py
python3 tests/test_live_api.py

# 3a. Launch Streamlit Cloud Dashboard locally (matches share.streamlit.io)
pip install -r requirements.txt
streamlit run streamlit_app.py

# 3b. Or launch zero-dependency HTTP server + raw POST /api/ask API (http://localhost:8000)
python3 app/server.py
```

---

## Automated Test Hook Contract (`POST /api/ask`)

```bash
curl -X POST http://localhost:8000/api/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "What is the ROAS of Boost the way sales measures it?"}'
```

Returns JSON with exact required keys:
```json
{
  "answer": "Boost ROAS as measured by Sales (24h, same-restaurant, last-touch delivered items_value_inr) is 3.1243x ...",
  "value": 3.1243,
  "sql": "...",
  "chart": { "type": "bar", "title": "...", "x": [...], "y": [...] },
  "status": "ok",
  "engine": "semantic_tier1",
  "latency_ms": 84.9
}
```
- **Writes / prompt injections** → `status: "refused"`, `value: null`, `sql: null`
- **Ambiguous prompts** (e.g., *"What was Boost ROAS?"*, *"Who is the best restaurant?"*) → `status: "clarify"`, `value: null`, `sql: null`

---

## Guides
- **Deployment & Portal Submission:** [`docs/deployment_and_submission_guide.md`](docs/deployment_and_submission_guide.md)
- **20-Minute AI Walkthrough Prep:** [`docs/walkthrough_prep.md`](docs/walkthrough_prep.md)
