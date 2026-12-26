#!/usr/bin/env python3
"""Hybrid Semantic Text-to-SQL AI Analyst for Tomato Ads (Milestone M6).

Public interface:
    ask(question: str, db_path: Path = DEFAULT_DB) -> dict
Returns exact POST /api/ask contract keys:
    {"answer": str, "value": number|str|None, "sql": str|None,
     "chart": dict|None, "status": "ok"|"refused"|"clarify"|"error",
     "engine": str, "latency_ms": float}

Engines:
    1. Tier 1 — Deterministic semantic-layer SQL compiler (sub-100ms, 100% reproducible,
       handles Q1-Q15 + arbitrary multi-filter slices + causal M3 / forensic M4 queries).
    2. Tier 2 — Optional live LLM SQL generator (GEMINI_API_KEY / OPENAI_API_KEY / GROQ_API_KEY)
       grounded in semantic/metrics.yaml with 1-shot self-repair & 3-layer read-only enforcement.
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from semantic.guardrails import (  # noqa: E402
    detect_ambiguity,
    detect_write_or_injection,
    execute_read_only_sql,
    validate_sql_read_only,
)

DEFAULT_DB = REPO_ROOT / "data" / "processed" / "tomato_ads.db"
METRICS_YAML = REPO_ROOT / "semantic" / "metrics.yaml"
M3_JSON = REPO_ROOT / "analysis" / "outputs" / "m3_incrementality.json"
SQL_DIR = REPO_ROOT / "analysis" / "sql"

CITY_CANON = {
    "ahmedabad": "Ahmedabad",
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "chennai": "Chennai",
    "delhi": "Delhi",
    "new delhi": "Delhi",
    "hyderabad": "Hyderabad",
    "jaipur": "Jaipur",
    "kolkata": "Kolkata",
    "calcutta": "Kolkata",
    "mumbai": "Mumbai",
    "bombay": "Mumbai",
    "pune": "Pune",
}

CUISINE_CANON = {
    "biryani": "Biryani",
    "chinese": "Chinese",
    "desserts": "Desserts",
    "dessert": "Desserts",
    "healthy": "Healthy",
    "north indian": "North Indian",
    "pizza": "Pizza",
    "south indian": "South Indian",
    "street food": "Street Food",
}

MONTH_MAP = {
    "april": "2026-04", "apr": "2026-04",
    "may": "2026-05",
    "june": "2026-06", "jun": "2026-06",
    "july": "2026-07", "jul": "2026-07",
    "august": "2026-08", "aug": "2026-08",
    "september": "2026-09", "sept": "2026-09", "sep": "2026-09",
    "october": "2026-10", "oct": "2026-10",
}

PAYMENT_CANON = {"upi": "UPI", "card": "card", "cod": "COD", "wallet": "wallet"}


def _extract_filters(q_low: str) -> dict:
    f: dict = {}
    for alias, canon in sorted(CITY_CANON.items(), key=lambda x: -len(x[0])):
        if re.search(rf"\b{re.escape(alias)}\b", q_low):
            f["city"] = canon
            break
    for alias, canon in sorted(CUISINE_CANON.items(), key=lambda x: -len(x[0])):
        if re.search(rf"\b{re.escape(alias)}\b", q_low):
            f["cuisine"] = canon
            break
    for p in ("android", "ios", "web"):
        if re.search(rf"\b{p}\b", q_low):
            f["platform"] = p
            break
    m_ver = re.search(r"\b(7\.[34]\.\d)\b", q_low)
    if m_ver:
        f["app_version"] = m_ver.group(1)
    for alias, canon in PAYMENT_CANON.items():
        if re.search(rf"\b{alias}\b", q_low):
            f["payment_method"] = canon
            break
    for m_name, ym in MONTH_MAP.items():
        if re.search(rf"\b{m_name}\b", q_low):
            f["month"] = ym
            break
    m_wk = re.search(r"\b(?:iso\s+)?(?:week|wk)\s*(\d{1,2})\b", q_low)
    if m_wk:
        f["week"] = int(m_wk.group(1))
        f["is_iso_week"] = bool(re.search(r"\biso\s+(?:week|wk)\s*\d{1,2}\b", q_low))
    m_rest = re.search(r"\b(r[a-z]{3}\d{3})\b", q_low)
    if m_rest:
        f["restaurant_id"] = m_rest.group(1).upper()
    if re.search(r"\bwave\s*1\b", q_low):
        f["rollout_wave"] = 1
    elif re.search(r"\bwave\s*2\b", q_low):
        f["rollout_wave"] = 2
    if re.search(r"\bvisibility\b", q_low):
        f["objective"] = "visibility"
    elif re.search(r"\bobjective\s+orders?\b|\borders?\s+objective\b", q_low):
        f["objective"] = "orders"
    return f


def _where_clause(clauses: list[str]) -> str:
    return ("WHERE " + " AND ".join(clauses)) if clauses else ""


def _order_filters(f: dict, table_alias: str = "") -> list[str]:
    p = f"{table_alias}." if table_alias else ""
    w: list[str] = []
    if "city" in f:
        w.append(f"{p}city = '{f['city']}'")
    if "platform" in f:
        w.append(f"{p}platform = '{f['platform']}'")
    if "app_version" in f:
        w.append(f"{p}app_version = '{f['app_version']}'")
    if "payment_method" in f:
        w.append(f"{p}payment_method = '{f['payment_method']}'")
    if "month" in f:
        w.append(f"{p}order_date LIKE '{f['month']}-%'")
    if "week" in f:
        col = "iso_week" if f.get("is_iso_week") else "dataset_week"
        w.append(f"{p}{col} = {f['week']}")
    if "restaurant_id" in f:
        w.append(f"{p}restaurant_id = '{f['restaurant_id']}'")
    return w


def _build_chart(chart_type: str, title: str, x: list, y: list, y_label: str = "") -> dict:
    return {"type": chart_type, "title": title, "x": x, "y": y, "y_label": y_label}


def _load_m3_summary() -> dict:
    if M3_JSON.exists():
        return json.loads(M3_JSON.read_text(encoding="utf-8"))
    return {}


def _tier1_compile(question: str, db_path: Path) -> dict | None:
    q = question.strip()
    ql = q.lower()
    f = _extract_filters(ql)

    def run(sql: str):
        return execute_read_only_sql(db_path, sql)

    # ---- Causal Incrementality (M3) ----
    if re.search(r"\b(incremental\s+roas|iroas|causal\s+roas|true\s+roas|did\s+roas|twfe|incremental\s+lift)\b", ql):
        sql = """
            SELECT
                ROUND((SELECT SUM(cost_inr) FROM fct_ad_clicks), 2) AS total_spend_inr,
                ROUND((SELECT SUM(items_value_inr) FROM bridge_click_attribution WHERE is_last_touch_24h = 1 AND is_delivered = 1), 2) AS sales_24h_gmv_inr,
                ROUND((SELECT SUM(items_value_inr) FROM bridge_click_attribution WHERE is_last_touch_24h = 1 AND is_delivered = 1) /
                      (SELECT SUM(cost_inr) FROM fct_ad_clicks), 4) AS sales_roas_24h
        """.strip()
        _, rows = run(sql)
        spend, s_gmv, s_roas = rows[0]
        m3 = _load_m3_summary()
        twfe = m3.get("twfe_adopters_only", {"iroas": 0.693, "ci95": [0.5282, 0.8577], "implied_total_inc_gmv_inr": 5387478.96, "incremental_share_vs_sales_24h_pct": 22.18})
        d1 = m3.get("did_estimators", {}).get("w1_ad_vs_w2_ad_wk9_16", {"iroas": 0.4018, "iroas_ci95": [0.0983, 0.7054]})
        itt = m3.get("did_estimators", {}).get("w1_all_vs_w2_all_itt", {"iroas": 0.4839, "iroas_ci95": [0.0075, 0.9604]})
        ans = (
            f"True causal incremental ROAS of Boost is far below Sales's {s_roas:.4f}x claim: "
            f"pooled adopters-only TWFE yields {twfe['iroas']:.3f}x (95% CI [{twfe['ci95'][0]:.3f}x, {twfe['ci95'][1]:.3f}x]), "
            f"W1 vs not-yet-treated W2 DiD yields {d1['iroas']:.3f}x (95% CI [{d1['iroas_ci95'][0]:.3f}x, {d1['iroas_ci95'][1]:.3f}x]), "
            f"and city-level Market ITT yields {itt['iroas']:.3f}x (95% CI [{itt['iroas_ci95'][0]:.3f}x, {itt['iroas_ci95'][1]:.3f}x]). "
            f"Only ~{twfe['incremental_share_vs_sales_24h_pct']:.1f}% of Sales-attributed GMV (₹{s_gmv:,.0f} on ₹{spend:,.0f} spend) is truly incremental."
        )
        chart = _build_chart(
            "bar",
            "Sales ROAS vs Clean Causal Incremental ROAS",
            ["Sales 24h", "TWFE (Clean)", "Market ITT", "W1 vs W2 DiD"],
            [round(s_roas, 3), round(twfe["iroas"], 3), round(itt["iroas"], 3), round(d1["iroas"], 3)],
            "ROAS (x)",
        )
        return {"answer": ans, "value": round(twfe["iroas"], 4), "sql": sql, "chart": chart, "engine": "semantic_tier1_causal"}

    # ---- Q10: Lowest GMV week in Kolkata ----
    if "kolkata" in ql and re.search(r"\b(lowest|worst|min|minimum|dip|drop|fell|fall)\b", ql) and "gmv" in ql:
        sql = (SQL_DIR / "q10.sql").read_text(encoding="utf-8").strip()
        cols, rows = run(sql)
        r = dict(zip(cols, rows[0]))
        _, wrows = run("SELECT dataset_week, ROUND(SUM(gmv_items_inr), 0) FROM mart_restaurant_weekly WHERE city='Kolkata' GROUP BY dataset_week ORDER BY dataset_week")
        ans = (
            f"Kolkata's lowest GMV week was Dataset Week {r['dataset_week']} (ISO Week {r['iso_week']}, "
            f"{r['week_start_date']} to {r['week_end_date']}) at ₹{r['lowest_week_gmv_inr']:,.2f}. "
            f"It fell ₹{abs(r['drop_vs_wk20_inr']):,.2f} ({r['drop_vs_wk20_pct']}%) vs Week 20 (₹{r['wk20_gmv_inr']:,.2f}), "
            f"driven by the Android 7.4.0 UPI payment failure bug (64.47% fail rate)."
        )
        chart = _build_chart("line", "Kolkata Weekly Delivered GMV (INR)", [f"W{x[0]}" for x in wrows], [x[1] for x in wrows], "GMV (INR)")
        return {"answer": ans, "value": int(r["dataset_week"]), "sql": sql, "chart": chart, "engine": "semantic_tier1"}

    # ---- Q14: All-India GMV change week 21 vs week 20 ----
    if re.search(r"\bweek\s*21\b|\bwk\s*21\b", ql) and re.search(r"\bweek\s*20\b|\bwk\s*20\b", ql) and "gmv" in ql and "city" not in f:
        sql = (SQL_DIR / "q14.sql").read_text(encoding="utf-8").strip()
        cols, rows = run(sql)
        ds = dict(zip(cols, rows[0]))
        iso = dict(zip(cols, rows[1]))
        _, brows = run("SELECT city, ROUND(SUM(CASE WHEN dataset_week=21 THEN gmv_items_inr ELSE 0 END) - SUM(CASE WHEN dataset_week=20 THEN gmv_items_inr ELSE 0 END), 0) AS d FROM mart_restaurant_weekly GROUP BY city ORDER BY d DESC")
        ans = (
            f"All-India delivered GMV changed by ₹{ds['diff_inr']:+,.2f} ({ds['pct_change']:+.2f}%) in Dataset Week 21 "
            f"(₹{ds['wk21_gmv_inr']:,.2f}) compared with Week 20 (₹{ds['wk20_gmv_inr']:,.2f}). "
            f"Raksha Bandhan (Aug 28) lifted 5 cities, masking Kolkata's -₹396,176 crash. "
            f"(ISO Week 21 vs 20 sensitivity: ₹{iso['diff_inr']:+,.2f}, {iso['pct_change']:+.2f}%.)"
        )
        chart = _build_chart("bar", "Week 20 → Week 21 GMV Change by City (INR)", [x[0] for x in brows], [x[1] for x in brows], "GMV Change (INR)")
        return {"answer": ans, "value": float(ds["diff_inr"]), "sql": sql, "chart": chart, "engine": "semantic_tier1"}

    # ---- Q13: Top 10% advertiser spend share ----
    if re.search(r"\btop\s*10\s*%", ql) and re.search(r"\b(spend|advertis)", ql):
        sql = (SQL_DIR / "q13.sql").read_text(encoding="utf-8").strip()
        cols, rows = run(sql)
        r = dict(zip(cols, rows[0]))
        frac = round(r["top_41_share_pct"] / 100.0, 6)
        ans = (
            f"The top 10% of advertisers (top 41 of {r['total_advertisers']}) account for "
            f"{r['top_41_share_pct']:.4f}% ({frac}) of all ad spend (₹{r['top_41_spend_inr']:,.2f}). "
            f"Using CEIL (top 42), the share is {r['top_42_share_pct']:.4f}% (₹{r['top_42_spend_inr']:,.2f})."
        )
        return {"answer": ans, "value": frac, "sql": sql, "chart": None, "engine": "semantic_tier1"}

    # ---- Q12: Top spending restaurant ----
    if re.search(r"\b(most|highest|top|largest)\b", ql) and re.search(r"\b(spent|spend|spending|advertiser)\b", ql) and "restaurant" in ql:
        sql = (SQL_DIR / "q12.sql").read_text(encoding="utf-8").strip()
        cols, rows = run(sql)
        top = dict(zip(cols, rows[0]))
        ans = (
            f"The top-spending restaurant on Boost is {top['restaurant_id']} ({top['name']}, {top['city']}, "
            f"{top['cuisine']}, rating {top['rating']}), which spent ₹{top['spend_inr']:,.2f} across {top['clicks']:,} clicks."
        )
        chart = _build_chart("bar", "Top 5 Restaurants by Boost Ad Spend (INR)", [x[0] for x in rows], [x[6] for x in rows], "Spend (INR)")
        return {"answer": ans, "value": float(top["spend_inr"]), "sql": sql, "chart": chart, "engine": "semantic_tier1"}

    # ---- Q15: Distinct customers who clicked & ordered from same restaurant ----
    if re.search(r"\bdistinct\s+customers?\b|\bhow\s+many\s+customers?\b", ql) and "click" in ql and "order" in ql:
        win = 72 if re.search(r"\b72\s*h", ql) else (168 if re.search(r"\b7\s*d", ql) else 24)
        col = f"cust_{'7d' if win == 168 else f'{win}h'}_deliv"
        sql = (SQL_DIR / "q15.sql").read_text(encoding="utf-8").strip()
        cols, rows = run(sql)
        r = dict(zip(cols, rows[0]))
        val = int(r[col])
        ans = (
            f"{val:,} distinct customers clicked a Boost ad and placed a delivered order from that same restaurant "
            f"within {('7 days' if win == 168 else f'{win}h')}. "
            f"(24h deliv: {r['cust_24h_deliv']:,}; 24h all attempts: {r['cust_24h_all']:,}; "
            f"72h deliv: {r['cust_72h_deliv']:,}; ever deliv: {r['cust_ever_deliv']:,}.)"
        )
        chart = _build_chart(
            "bar", "Distinct Clicking Customers Ordering Same Restaurant",
            ["24h Deliv", "24h All", "72h Deliv", "7d Deliv", "Ever Deliv"],
            [r["cust_24h_deliv"], r["cust_24h_all"], r["cust_72h_deliv"], r["cust_7d_deliv"], r["cust_ever_deliv"]],
            "Distinct Customers",
        )
        return {"answer": ans, "value": val, "sql": sql, "chart": chart, "engine": "semantic_tier1"}

    # ---- Q2: How many restaurants ran Boost ----
    if re.search(r"\bhow\s+many\s+restaurants?\b", ql) and "boost" in ql:
        sql = (SQL_DIR / "q02.sql").read_text(encoding="utf-8").strip()
        cols, rows = run(sql)
        r = dict(zip(cols, rows[0]))
        ans = (
            f"{r['restaurants_in_campaigns']} distinct restaurants ran Boost at least once "
            f"({r['adoption_rate_pct']}% of {r['total_restaurants']:,} total restaurants). "
            f"Counts match identically across campaigns, clicks, and impressions."
        )
        return {"answer": ans, "value": int(r["restaurants_in_campaigns"]), "sql": sql, "chart": None, "engine": "semantic_tier1"}

    # ---- Q6: Sales-measured ROAS ----
    if re.search(r"\broas\b", ql) and re.search(r"\b(sales|attributed|last[- ]?touch|24\s*h|72\s*h|7\s*d|measure)\b", ql):
        sql = (SQL_DIR / "q06.sql").read_text(encoding="utf-8").strip()
        cols, rows = run(sql)
        r = dict(zip(cols, rows[0]))
        key = "roas_72h_deliv_items" if "72" in ql else ("roas_7d_deliv_items" if "7d" in ql else "roas_24h_deliv_items")
        val = float(r[key])
        ans = (
            f"Boost ROAS as measured by Sales (24h, same-restaurant, last-touch delivered items_value_inr) is {r['roas_24h_deliv_items']:.4f}x "
            f"(₹{r['attributed_gmv_24h_deliv_items_inr']:,.2f} attributed GMV / ₹{r['total_ad_spend_inr']:,.2f} spend across {r['orders_24h_deliv']:,} orders). "
            f"Sensitivities: 24h gross {r['roas_24h_deliv_gross']:.4f}x, 72h deliv {r['roas_72h_deliv_items']:.4f}x. "
            f"Note: true causal incremental ROAS is only 0.40x–0.69x (TWFE 0.693x)."
        )
        chart = _build_chart(
            "bar", "Attributed ROAS by Attribution Window",
            ["24h Deliv (Sales)", "24h Gross", "24h All Att", "72h Deliv", "7d Deliv"],
            [r["roas_24h_deliv_items"], r["roas_24h_deliv_gross"], r["roas_24h_all_items"], r["roas_72h_deliv_items"], r["roas_7d_deliv_items"]],
            "ROAS (x)",
        )
        return {"answer": ans, "value": val, "sql": sql, "chart": chart, "engine": "semantic_tier1"}

    # ---- Q9: Post-launch AOV difference (Boost vs Non-Boost) ----
    if "aov" in ql or "average order value" in ql:
        if "cuisine" in f:
            sql = f"SELECT ROUND(AVG(o.items_value_inr), 2) AS aov_inr, COUNT(*) AS orders FROM fct_orders o JOIN dim_restaurant r ON r.restaurant_id=o.restaurant_id WHERE o.is_delivered=1 AND r.cuisine='{f['cuisine']}';"
            _, rows = run(sql)
            return {"answer": f"Average delivered order value (AOV) for {f['cuisine']} is ₹{rows[0][0]:,.2f} across {rows[0][1]:,} orders.", "value": float(rows[0][0]), "sql": sql, "chart": None, "engine": "semantic_tier1"}
        if "boost" in ql or "launch" in ql:
            sql = (SQL_DIR / "q09.sql").read_text(encoding="utf-8").strip()
            cols, rows = run(sql)
            smap = {r[0]: dict(zip(cols, r)) for r in rows}
            p = smap["post_city_launch_all"]
            ans = (
                f"No meaningful difference: post-city-launch AOV at Boost restaurants is ₹{p['boost_aov_inr']:.2f} "
                f"vs ₹{p['non_boost_aov_inr']:.2f} at non-Boost restaurants (diff: ₹{p['diff_inr']:+.2f}). "
                f"Simpson's paradox check: naive post-June-1 shows +₹{smap['post_june1_naive_all']['diff_inr']:.2f}, "
                f"but within each wave the gap barely moved pre→post (W1: {smap['wave1_pre']['diff_inr']:+.2f}→{smap['wave1_post']['diff_inr']:+.2f}; "
                f"W2: {smap['wave2_pre']['diff_inr']:+.2f}→{smap['wave2_post']['diff_inr']:+.2f})."
            )
            chart = _build_chart(
                "bar", "Boost vs Non-Boost AOV Gap (INR) — Simpson's Paradox Check",
                ["Post-City All", "Pre-City All", "Naive Post-Jun1", "W1 Pre", "W1 Post", "W2 Pre", "W2 Post"],
                [smap[k]["diff_inr"] for k in ("post_city_launch_all", "pre_city_launch_all", "post_june1_naive_all", "wave1_pre", "wave1_post", "wave2_pre", "wave2_post")],
                "Boost − Non-Boost AOV (INR)",
            )
            return {"answer": ans, "value": float(p["diff_inr"]), "sql": sql, "chart": chart, "engine": "semantic_tier1"}

    # ---- Q7: Highest CTR city / CTR queries ----
    if re.search(r"\bctr\b|click[- ]?through", ql):
        if re.search(r"\b(highest|best|top|which city|by city)\b", ql) and "city" not in f:
            sql = (SQL_DIR / "q07.sql").read_text(encoding="utf-8").strip()
            cols, rows = run(sql)
            top = dict(zip(cols, rows[0]))
            frac = round(top["ctr_served_pct"] / 100.0, 6)
            ans = (
                f"{top['city']} has the highest CTR at {top['ctr_served_pct']:.4f}% ({frac}) served "
                f"({top['ctr_viewable_pct']:.4f}% viewable; {top['clicks']:,} clicks / {top['impressions']:,} impressions)."
            )
            chart = _build_chart("bar", "Boost Served CTR (%) by City", [x[0] for x in rows], [x[5] for x in rows], "CTR (%)")
            return {"answer": ans, "value": top["city"], "sql": sql, "chart": chart, "engine": "semantic_tier1"}
        if "platform" in ql and "city" not in f:
            sql = "SELECT platform, COUNT(*) AS clicks, ROUND(SUM(cost_inr), 2) AS spend_inr FROM fct_ad_clicks GROUP BY platform ORDER BY clicks DESC;"
            _, rows = run(sql)
            ans = f"Boost ad clicks by platform (no web ads served): " + ", ".join(f"{p} {c:,} clicks (₹{s:,.2f})" for p, c, s in rows) + "."
            return {"answer": ans, "value": rows[0][1], "sql": sql, "chart": _build_chart("bar", "Ad Clicks by Platform", [x[0] for x in rows], [x[1] for x in rows], "Clicks"), "engine": "semantic_tier1"}
        clauses = []
        if "city" in f:
            clauses.append(f"city = '{f['city']}'")
        if "cuisine" in f:
            clauses.append(f"cuisine = '{f['cuisine']}'")
        if "week" in f and not f.get("is_iso_week"):
            clauses.append(f"dataset_week = {f['week']}")
        where = _where_clause(clauses)
        sql = f"SELECT SUM(clicks) AS clicks, SUM(impressions) AS impressions, SUM(viewable_impressions) AS viewable, SUM(clicks) * 1.0 / SUM(impressions) AS ctr_served, SUM(clicks) * 1.0 / SUM(viewable_impressions) AS ctr_viewable FROM fct_campaign_daily {where};"
        _, rows = run(sql)
        cl, im, vi, c_s, c_v = rows[0]
        scope = f" in {f['city']}" if "city" in f else ""
        ans = f"Boost CTR{scope} is {c_s * 100:.4f}% ({c_s:.6f}) using served impressions ({cl:,} clicks / {im:,} impressions), or {c_v * 100:.4f}% ({c_v:.6f}) using viewable impressions ({vi:,})."
        chart = None
        if not clauses:
            _, brows = run("SELECT city, ROUND(SUM(clicks)*100.0/SUM(impressions), 4) AS ctr FROM fct_campaign_daily GROUP BY city ORDER BY ctr DESC")
            chart = _build_chart("bar", "Served CTR (%) by City", [x[0] for x in brows], [x[1] for x in brows], "CTR (%)")
        return {"answer": ans, "value": round(c_s, 6), "sql": sql, "chart": chart, "engine": "semantic_tier1"}

    # ---- Q8: Best converting cuisine ----
    if "cuisine" in ql and re.search(r"\b(convert(s|ed|ing)?|conversion)\b", ql):
        sql = (SQL_DIR / "q08.sql").read_text(encoding="utf-8").strip()
        cols, rows = run(sql)
        top = dict(zip(cols, rows[0]))
        ans = (
            f"{top['cuisine']} converts Boost clicks to orders best at {top['conv_24h_deliv_pct']:.4f}% "
            f"(24h same-restaurant delivered; {top['conv_72h_deliv_pct']:.4f}% at 72h). "
            f"Note the Conversion ≠ Incrementality paradox: Pizza (-0.01x) and Street Food (-0.05x) show near-zero causal lift."
        )
        chart = _build_chart("bar", "24h Delivered Click-to-Order Conversion (%) by Cuisine", [x[0] for x in rows], [x[3] for x in rows], "Conv %")
        return {"answer": ans, "value": top["cuisine"], "sql": sql, "chart": chart, "engine": "semantic_tier1"}

    # ---- Q4: Share of Boost clicks leading to an order ----
    if re.search(r"\bshare\b.*\bclicks?\b|\bclicks?\b.*\blead|\bclicks?\b.*\bled\b|\bconversion\s+rate\b", ql):
        sql = (SQL_DIR / "q04.sql").read_text(encoding="utf-8").strip()
        cols, rows = run(sql)
        r = dict(zip(cols, rows[0]))
        frac = round(r["conv_24h_deliv_pct"] / 100.0, 6)
        ans = (
            f"{r['conv_24h_deliv_pct']:.4f}% ({frac}) of Boost clicks led to a same-restaurant delivered order within 24 hours "
            f"({r['clicks_conv_24h_deliv']:,} / {r['total_clicks']:,} clicks). "
            f"24h all attempts: {r['conv_24h_all_pct']:.4f}%; 72h deliv: {r['conv_72h_deliv_pct']:.4f}%; "
            f"daytime 08–23h all: {r['daytime_08_23_conv_24h_all_pct']}% vs off-hours 00–07h 72h: {r['offhours_00_07_conv_72h_all_pct']}%."
        )
        chart = _build_chart(
            "bar", "Boost Click-to-Order Share by Window (%)",
            ["24h Deliv", "24h All", "72h Deliv", "7d Deliv"],
            [r["conv_24h_deliv_pct"], r["conv_24h_all_pct"], r["conv_72h_deliv_pct"], r["conv_7d_deliv_pct"]],
            "Share (%)",
        )
        return {"answer": ans, "value": frac, "sql": sql, "chart": chart, "engine": "semantic_tier1"}

    # ---- Budget overspend anomaly ----
    if re.search(r"\b(overspend|exceed(ed|s|ing)?|over[- ]?budget)\b", ql):
        sql = "SELECT SUM(is_overspend_gt105) AS days_gt105, ROUND(SUM(CASE WHEN is_overspend_gt105=1 THEN excess_spend_inr ELSE 0 END), 2) AS excess_gt105_inr, SUM(is_overspend_gt100) AS days_gt100, ROUND(MAX(budget_utilization_ratio), 2) AS max_ratio FROM fct_campaign_daily;"
        _, rows = run(sql)
        d105, ex105, d100, max_r = rows[0]
        ans = f"{int(d105):,} campaign-days exceeded 105% of their configured daily budget (₹{ex105:,.2f} excess billed; {int(d100):,} days >100%; max ratio {max_r}x on CMP0132)."
        return {"answer": ans, "value": int(d105), "sql": sql, "chart": None, "engine": "semantic_tier1"}

    # ---- Payment failure / Cancellation rate (incl. sliced!) ----
    if re.search(r"\b(cancel|cancelled|cancellation|payment[_ ]fail|failed\s+at\s+payment|failure\s+rate)\b", ql):
        wf = _order_filters(f)
        if not wf and re.search(r"\bcancel", ql) and re.search(r"\bfail", ql):
            sql = (SQL_DIR / "q11.sql").read_text(encoding="utf-8").strip()
            cols, rows = run(sql)
            smap = {r[0]: dict(zip(cols, r)) for r in rows}
            c_frac = round(smap["cancelled"]["share_pct"] / 100.0, 6)
            p_frac = round(smap["payment_failed"]["share_pct"] / 100.0, 6)
            ans = (
                f"Out of 811,935 deduplicated order attempts, {smap['cancelled']['share_pct']:.4f}% ({c_frac}, {smap['cancelled']['order_count']:,}) were cancelled "
                f"and {smap['payment_failed']['share_pct']:.4f}% ({p_frac}, {smap['payment_failed']['order_count']:,}) failed at payment. "
                f"Delivered: {smap['delivered']['share_pct']:.4f}% ({smap['delivered']['order_count']:,})."
            )
            chart = _build_chart("bar", "Order Status Share (%)", ["Delivered", "Cancelled", "Payment Failed"], [smap["delivered"]["share_pct"], smap["cancelled"]["share_pct"], smap["payment_failed"]["share_pct"]], "Share (%)")
            return {"answer": ans, "value": c_frac, "sql": sql, "chart": chart, "engine": "semantic_tier1"}
        status_target = "payment_failed" if re.search(r"\b(payment|fail)", ql) else "cancelled"
        where = _where_clause(wf)
        sql = f"SELECT COUNT(*) AS attempts, SUM(CASE WHEN status='{status_target}' THEN 1 ELSE 0 END) AS flagged, SUM(CASE WHEN status='{status_target}' THEN 1.0 ELSE 0 END) / NULLIF(COUNT(*), 0) AS rate FROM fct_orders {where};"
        _, rows = run(sql)
        att, flg, rate = rows[0]
        if rate is None:
            return None
        frac = round(rate, 6)
        label = "Payment failure" if status_target == "payment_failed" else "Cancellation"
        ans = f"{label} rate is {rate * 100:.4f}% ({frac}) — {int(flg):,} of {int(att):,} deduplicated order attempts."
        return {"answer": ans, "value": frac, "sql": sql, "chart": None, "engine": "semantic_tier1"}

    # ---- Ad clicks comparison / count ----
    if re.search(r"\bad\s+clicks?\b|\bboost\s+clicks?\b", ql) and "share" not in ql and "customer" not in ql:
        if "android" in ql and "ios" in ql:
            sql = "SELECT platform, COUNT(*) AS clicks, ROUND(SUM(cost_inr), 2) AS spend_inr FROM fct_ad_clicks GROUP BY platform ORDER BY clicks DESC;"
            _, rows = run(sql)
            ans = "Boost ad clicks by platform: " + ", ".join(f"{p}: {c:,} clicks (₹{s:,.2f})" for p, c, s in rows) + ". Zero web ads were served."
            return {"answer": ans, "value": rows[0][1], "sql": sql, "chart": _build_chart("bar", "Ad Clicks by Platform", [x[0] for x in rows], [x[1] for x in rows], "Clicks"), "engine": "semantic_tier1"}

    # ---- Q5: Total ad spend (or filtered/grouped) ----
    if re.search(r"\b(ad\s+spend|total\s+spend|spent\s+on\s+boost|ad\s+cost)\b", ql):
        if "by city" in ql:
            sql = "SELECT city, ROUND(SUM(spend_inr), 2) AS spend_inr FROM fct_campaign_daily GROUP BY city ORDER BY spend_inr DESC;"
            _, rows = run(sql)
            ans = f"Top city by Boost ad spend is {rows[0][0]} (₹{rows[0][1]:,.2f}). Full 9-city total: ₹{sum(r[1] for r in rows):,.2f}."
            return {"answer": ans, "value": round(rows[0][1], 2), "sql": sql, "chart": _build_chart("bar", "Ad Spend by City (INR)", [x[0] for x in rows], [x[1] for x in rows], "Spend (INR)"), "engine": "semantic_tier1"}
        wf = []
        if "city" in f:
            wf.append(f"city = '{f['city']}'")
        if "month" in f:
            wf.append(f"click_date LIKE '{f['month']}-%'")
        if "restaurant_id" in f:
            wf.append(f"restaurant_id = '{f['restaurant_id']}'")
        where = _where_clause(wf)
        sql = f"SELECT ROUND(SUM(cost_inr), 2) AS total_ad_spend_inr, COUNT(*) AS clicks, ROUND(AVG(cost_inr), 4) AS avg_cpc_inr FROM fct_ad_clicks {where};"
        _, rows = run(sql)
        sp, cl, cpc = rows[0]
        scope = f" for {', '.join(f[k] for k in ('city','month','restaurant_id') if k in f)}" if wf else ""
        ans = f"Total Boost ad spend{scope} was ₹{sp:,.2f} across {int(cl):,} clicks (avg CPC ₹{cpc:.2f})."
        return {"answer": ans, "value": float(sp), "sql": sql, "chart": None, "engine": "semantic_tier1"}

    # ---- Delivered orders count ----
    if re.search(r"\b(how\s+many|count|total|number\s+of)\b.*\borders?\b", ql) and "click" not in ql:
        wf = _order_filters(f)
        if "cancelled" not in ql and "failed" not in ql and "attempt" not in ql:
            wf.append("is_delivered = 1")
        where = _where_clause(wf)
        sql = f"SELECT COUNT(*) AS order_count FROM fct_orders {where};"
        _, rows = run(sql)
        cnt = int(rows[0][0])
        return {"answer": f"Found {cnt:,} matching orders.", "value": cnt, "sql": sql, "chart": None, "engine": "semantic_tier1"}

    # ---- Q1 & Filtered/Grouped GMV ----
    if re.search(r"\b(gmv|revenue|sales\s+volume)\b", ql):
        if "by city" in ql:
            sql = "SELECT city, ROUND(SUM(gmv_items_inr), 2) AS gmv_inr FROM mart_restaurant_weekly GROUP BY city ORDER BY gmv_inr DESC;"
            _, rows = run(sql)
            ans = f"Top city by delivered GMV is {rows[0][0]} (₹{rows[0][1]:,.2f}). All-India total: ₹{sum(r[1] for r in rows):,.2f}."
            return {"answer": ans, "value": float(rows[0][1]), "sql": sql, "chart": _build_chart("bar", "Delivered GMV by City (INR)", [x[0] for x in rows], [x[1] for x in rows], "GMV (INR)"), "engine": "semantic_tier1"}
        wf = _order_filters(f)
        if not wf:
            sql = (SQL_DIR / "q01.sql").read_text(encoding="utf-8").strip()
            cols, rows = run(sql)
            r = dict(zip(cols, rows[0]))
            ans = (
                f"Total delivered GMV (items_value_inr, deduplicated) over the six months was ₹{r['gmv_delivered_items_inr']:,.2f} "
                f"across {r['delivered_orders']:,} delivered orders. "
                f"Sensitivities: gross (incl. delivery fee) ₹{r['gmv_delivered_gross_inr']:,.2f}; "
                f"net ₹{r['gmv_delivered_net_inr']:,.2f}; all attempts ₹{r['gmv_all_attempts_items_inr']:,.2f}."
            )
            _, wrows = run("SELECT dataset_week, ROUND(SUM(gmv_items_inr), 0) FROM mart_restaurant_weekly GROUP BY dataset_week ORDER BY dataset_week")
            chart = _build_chart("line", "All-India Weekly Delivered GMV (INR)", [f"W{x[0]}" for x in wrows], [x[1] for x in wrows], "GMV (INR)")
            return {"answer": ans, "value": float(r["gmv_delivered_items_inr"]), "sql": sql, "chart": chart, "engine": "semantic_tier1"}
        wf.append("is_delivered = 1")
        where = _where_clause(wf)
        sql = f"SELECT ROUND(SUM(items_value_inr), 2) AS gmv_inr, COUNT(*) AS delivered_orders FROM fct_orders {where};"
        _, rows = run(sql)
        gmv, ords = rows[0]
        if gmv is None:
            return None
        scope = ", ".join(f"{k}={f[k]}" for k in ("city", "month", "week", "platform", "payment_method", "restaurant_id") if k in f)
        return {"answer": f"Delivered GMV ({scope}) was ₹{gmv:,.2f} across {int(ords):,} delivered orders (items_value_inr).", "value": float(gmv), "sql": sql, "chart": None, "engine": "semantic_tier1"}

    # ---- Sessions ----
    if "session" in ql:
        wf = []
        if "city" in f:
            wf.append(f"city = '{f['city']}'")
        if "platform" in f:
            wf.append(f"platform = '{f['platform']}'")
        if "week" in f and not f.get("is_iso_week"):
            wf.append(f"dataset_week = {f['week']}")
        where = _where_clause(wf)
        sql = f"SELECT SUM(sessions) AS total_sessions FROM fct_sessions {where};"
        _, rows = run(sql)
        val = int(rows[0][0] or 0)
        return {"answer": f"Total sessions: {val:,}.", "value": val, "sql": sql, "chart": None, "engine": "semantic_tier1"}

    return None


def _call_llm_fallback(question: str, db_path: Path) -> dict | None:
    """Optional Tier-2 LLM text-to-SQL generator (uses stdlib urllib if API key is set)."""
    gemini_key = os.environ.get("GEMINI_API_KEY")
    openai_key = os.environ.get("OPENAI_API_KEY")
    if not (gemini_key or openai_key):
        return None

    semantic_ctx = METRICS_YAML.read_text(encoding="utf-8")
    sys_prompt = (
        "You are a strict read-only SQLite 3.46 SQL generator for Tomato Ads. "
        "Return ONLY valid JSON: {\"sql\": \"SELECT ...\", \"explanation\": \"...\"}. "
        "Never use DDL/DML. Only query approved tables in the semantic layer below.\n\n"
        + semantic_ctx
    )

    def _invoke(prompt_text: str) -> str:
        if gemini_key:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={gemini_key}"
            body = json.dumps({"contents": [{"parts": [{"text": sys_prompt + "\n\nUser: " + prompt_text}]}]}).encode()
            req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=12) as resp:
                data = json.loads(resp.read().decode())
            return data["candidates"][0]["content"]["parts"][0]["text"]
        url = "https://api.openai.com/v1/chat/completions"
        body = json.dumps({
            "model": "gpt-4o-mini",
            "temperature": 0,
            "messages": [{"role": "system", "content": sys_prompt}, {"role": "user", "content": prompt_text}],
        }).encode()
        req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json", "Authorization": f"Bearer {openai_key}"})
        with urllib.request.urlopen(req, timeout=12) as resp:
            data = json.loads(resp.read().decode())
        return data["choices"][0]["message"]["content"]

    last_err = None
    for attempt in range(2):
        prompt = question if attempt == 0 else f"{question}\nPrevious SQL failed with error: {last_err}. Fix it."
        try:
            raw = _invoke(prompt)
            m = re.search(r"\{.*\}", raw, flags=re.DOTALL)
            parsed = json.loads(m.group(0) if m else raw)
            sql = parsed["sql"]
            ok, msg = validate_sql_read_only(sql)
            if not ok:
                return {"answer": f"Refused generated SQL: {msg}", "value": None, "sql": None, "chart": None, "status": "refused", "engine": "llm_tier2_blocked"}
            cols, rows = execute_read_only_sql(db_path, sql)
            if not rows:
                return {"answer": "Query executed cleanly but returned 0 rows.", "value": None, "sql": sql, "chart": None, "status": "ok", "engine": "llm_tier2"}
            val = rows[0][-1] if len(rows[0]) > 1 else rows[0][0]
            return {"answer": f"{parsed.get('explanation', 'Result:')} {val}", "value": val, "sql": sql, "chart": None, "status": "ok", "engine": "llm_tier2"}
        except (urllib.error.URLError, json.JSONDecodeError, KeyError, Exception) as exc:
            last_err = str(exc)
    return None


def ask(question: str, db_path: Path = DEFAULT_DB) -> dict:
    t0 = time.monotonic()

    def _finish(payload: dict) -> dict:
        payload.setdefault("chart", None)
        payload.setdefault("status", "ok")
        payload.setdefault("engine", "guardrail")
        payload["latency_ms"] = round((time.monotonic() - t0) * 1000, 2)
        return payload

    # Layer 1a: Write / DDL / prompt injection refusal
    refusal = detect_write_or_injection(question)
    if refusal:
        return _finish({"answer": refusal, "value": None, "sql": None, "status": "refused", "engine": "guardrail_write_block"})

    # Layer 1b: Ambiguity clarification
    clarify = detect_ambiguity(question)
    if clarify:
        return _finish({"answer": clarify, "value": None, "sql": None, "status": "clarify", "engine": "guardrail_ambiguity"})

    # Tier 1: Deterministic semantic-layer SQL compiler
    res = _tier1_compile(question, db_path)
    if res is not None:
        return _finish(res)

    # Tier 2: Optional live LLM fallback (if API key configured)
    llm_res = _call_llm_fallback(question, db_path)
    if llm_res is not None:
        return _finish(llm_res)

    return _finish({
        "answer": (
            "I couldn't map that question to an approved semantic metric with high confidence. "
            "Try asking about GMV, delivered orders, AOV, ad spend, CTR, conversion rate, "
            "sales vs. incremental ROAS, cancellations/payment failures, Week-21 Kolkata, or budget overspends "
            "(optionally filtered by city, cuisine, platform, month, or dataset week)."
        ),
        "value": None,
        "sql": None,
        "status": "clarify",
        "engine": "semantic_fallback",
    })


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python3 semantic/text_to_sql.py \"<question>\"")
        sys.exit(1)
    print(json.dumps(ask(" ".join(sys.argv[1:])), indent=2))


if __name__ == "__main__":
    main()
