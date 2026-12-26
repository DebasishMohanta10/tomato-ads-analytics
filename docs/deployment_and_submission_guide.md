# Deployment & Submission Guide (India AI Open · Round 2)

**Deadline:** `Sun 27 Dec 2026, 11:59 PM IST` (keep live link running until **`31 Jan 2027`**).

---

## Option A — Streamlit Community Cloud (Primary Dashboard · Free · ~3 min)

1. Push your latest commits to your **public** GitHub repository (`git push`).
2. Go to [share.streamlit.io](https://share.streamlit.io) → sign in with GitHub → **Create app** (**Deploy a public app from GitHub**).
3. Select:
   - **Repository:** `<YOUR_USERNAME>/tomato-ads-analytics`
   - **Branch:** `main`
   - **Main file path:** `streamlit_app.py`
4. Click **Deploy!**
   - Streamlit automatically installs [`requirements.txt`](../requirements.txt) (`streamlit`, `plotly`, `pandas`) and applies [`.streamlit/config.toml`](../.streamlit/config.toml).
   - On first cold start, `app/dashboard_data.py::ensure_warehouse()` downloads the dataset zip into `/tmp/tomato_ads/`, builds the compact read-only SQLite mart DB (`--compact`, low-RAM `32 MB` cache), purges raw CSVs/zip, and caches the warehouse via `@st.cache_resource`.
   - Zero login required — opens directly in Incognito with all 6 interactive tabs, AI Analyst UI, 15 business questions, Budget Optimiser, Forecast, Anomaly Alerts, and 1-click 2-page CFO Memo PDF download!

> **Important note on `POST /api/ask`:** Streamlit Community Cloud serves an interactive browser app and **cannot** expose a raw HTTP JSON `POST /api/ask` endpoint for automated curl/test hooks. The AI Analyst works interactively inside Tab 3, and if you also want a live raw `POST /api/ask` JSON URL, deploy Option B below alongside it.

---

## Option B — Docker HTTP Server (Hugging Face Spaces / Render / Railway · Raw `POST /api/ask`)

Keep [`app/server.py`](../app/server.py), [`Dockerfile`](../Dockerfile), and [`render.yaml`](../render.yaml) ready whenever you need the exact raw JSON `POST /api/ask` endpoint:

- **Render:** New + → **Blueprint** → select repo → auto-detects `render.yaml` & `Dockerfile`.
- **Railway:** New Project → **Deploy from GitHub repo** → auto-builds `Dockerfile`.
- **Hugging Face Spaces:** New Space → **Docker** SDK → push repo (exposes port `$PORT`).

*(Optional)* Add `GEMINI_API_KEY` or `OPENAI_API_KEY` in Environment Variables to enable Tier-2 live LLM SQL fallback for completely unseen phrasing. Tier 1 works 100% deterministically with **zero** API keys!

### Post-Deploy Smoke Test (Option B `<LIVE_URL>`)

```bash
# 1. Health check
curl -s https://<LIVE_URL>/health

# 2. Core Q1 & Q6 hooks
curl -s -X POST https://<LIVE_URL>/api/ask -H "Content-Type: application/json" \
  -d '{"question": "What was total GMV over the six months?"}'

curl -s -X POST https://<LIVE_URL>/api/ask -H "Content-Type: application/json" \
  -d '{"question": "What is the ROAS of Boost the way sales measures it?"}'

# 3. Write refusal & ambiguity clarification (MUST return value: null, sql: null)
curl -s -X POST https://<LIVE_URL>/api/ask -H "Content-Type: application/json" \
  -d '{"question": "DELETE FROM fct_orders WHERE city = '\''Kolkata'\'';"}'

curl -s -X POST https://<LIVE_URL>/api/ask -H "Content-Type: application/json" \
  -d '{"question": "What was Boost ROAS?"}'

# 4. 2-Page PDF & HTML Readout
curl -sI https://<LIVE_URL>/report/pdf | head -n 5
```

---

## Portal Submission Fields (Exact Copy-Paste)

1. **Repository URL:** `https://github.com/<YOUR_USERNAME>/<YOUR_REPO>` (Public, fresh repo created after Dec 21 12 AM)
2. **Live Dashboard Link:** `https://<YOUR_APP>.streamlit.app` *(opens in Incognito without login!)*
3. **Report Link (PDF):** Upload [`report/Tomato_Ads_Executive_Readout.pdf`](../report/Tomato_Ads_Executive_Readout.pdf) to Google Drive with **"Anyone with the link → Viewer"** *(or link to `/report/pdf` if also running Option B)*.
4. **3-Line Summary (`514 / 600` chars):**

> Built an end-to-end Tomato Ads analytics suite on SQLite (star schema, 87 automated tests, 9 production anomalies resolved) answering all 15 questions and proving Boost’s true incremental ROAS is 0.40x–0.69x vs Sales’s 3.12x last-touch claim using staggered-rollout DiD/TWFE. Isolated Kolkata’s Wk-21 dip (-₹396K) to Android 7.4.0 UPI failures (64.5% fail rate; ₹327K–₹339K lost). Shipped dual Streamlit dashboards, Budget Optimiser, forecast w/ CIs, anomaly alerts, 2-page CFO readout, and a read-only AI analyst.
