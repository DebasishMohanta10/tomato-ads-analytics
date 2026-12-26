# Deployment & Submission Guide (India AI Open · Round 2)

**Deadline:** `Sun 27 Dec 2026, 11:59 PM IST` (keep live link running until **`31 Jan 2027`**).

---

## Option A — Deploy on Render (Recommended · Free Docker Tier · ~5 min)

1. Push your latest commits to your **public** GitHub repository (`git push`).
2. Go to [render.com](https://render.com) → **New +** → **Blueprint** (or **Web Service**).
3. Select your `tomato-ads-analytics` GitHub repository.
   - Render auto-detects [`render.yaml`](../render.yaml) and [`Dockerfile`](../Dockerfile).
   - *(Optional)* Add `GEMINI_API_KEY` or `OPENAI_API_KEY` in Environment Variables to enable Tier-2 live LLM SQL fallback for completely unseen phrasing. Tier 1 works 100% deterministically with **zero** API keys!
4. Click **Apply / Deploy**. During build, Docker automatically downloads the dataset zip, builds the compact read-only SQLite mart DB (`--compact`), runs **`87/87` data tests**, computes M2–M4 + Bonus outputs, purges raw CSVs, and starts `app/server.py` on `$PORT`.
5. Wait until `/health` returns `200 OK` (`{"status": "ok", "db_ready": true, "eval_20": "20/20"}`).

## Option B — Deploy on Railway (Alternative · ~3 min)

1. Go to [railway.app](https://railway.app) → **New Project** → **Deploy from GitHub repo**.
2. Railway automatically builds from [`Dockerfile`](../Dockerfile) and exposes your public HTTPS URL under **Settings → Networking → Generate Domain**.

---

## Post-Deploy Live Smoke Test (Replace `<LIVE_URL>`)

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
2. **Live Dashboard Link:** `https://<LIVE_URL>` *(opens in Incognito without login; serves both dashboards + `/api/ask`!)*
3. **Report Link (PDF):** Upload [`report/Tomato_Ads_Executive_Readout.pdf`](../report/Tomato_Ads_Executive_Readout.pdf) to Google Drive with **"Anyone with the link → Viewer"**, OR submit `https://<LIVE_URL>/report/pdf`!
4. **3-Line Summary (`516 / 600` chars):**

> Built an end-to-end Tomato Ads analytics suite on DuckDB/SQLite (star schema, 87 automated tests, 9 production anomalies resolved) answering all 15 questions and proving Boost’s true incremental ROAS is 0.40x–0.69x vs Sales’s 3.12x last-touch claim using staggered-rollout DiD/TWFE. Isolated Kolkata’s Wk-21 dip (-₹396K) to Android 7.4.0 UPI failures (64.5% fail rate; ₹327K–₹339K lost). Shipped dual dashboards, Budget Optimiser, forecast w/ CIs, anomaly alerts, 2-page CFO readout, and a read-only `/api/ask` AI analyst.

*(Quick tip: swap `"DuckDB/SQLite"` to `"SQLite"` so it reads `"on SQLite (star schema, 87 automated tests, ...)"` — exact match to the implemented stack!)*
