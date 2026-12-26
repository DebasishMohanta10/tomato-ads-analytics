#!/usr/bin/env python3
"""Shared pure-Python data layer for the Tomato Ads Streamlit Cloud dashboard.

Handles:
  - Cold-start warehouse bootstrapping (checks local repo DB -> /tmp DB -> downloads zip & builds --compact)
  - Read-only SQLite queries for Ads Team Console & Restaurant Portal (zero write privileges)
  - Static JSON & 2-page PDF artifact loading
  - Live KKT Budget Optimiser & Anomaly Alert filtering
"""

from __future__ import annotations

import json
import os
import shutil
import sqlite3
import sys
import urllib.request
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from analysis.run_bonus_modules import optimize_budget  # noqa: E402
from models.build_warehouse import build_warehouse  # noqa: E402

DATASET_URL = "https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797832535136-tomato_ads_v1.zip"
LOCAL_DB = REPO_ROOT / "data" / "processed" / "tomato_ads.db"
TMP_ROOT = Path("/tmp/tomato_ads")
TMP_DB = TMP_ROOT / "tomato_ads.db"
OUT_DIR = REPO_ROOT / "analysis" / "outputs"
REPORT_DIR = REPO_ROOT / "report"
SQL_DIR = REPO_ROOT / "analysis" / "sql"
PDF_PATH = REPORT_DIR / "Tomato_Ads_Executive_Readout.pdf"


def _load_json(name: str) -> dict:
    p = OUT_DIR / name
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return {}


def _is_valid_warehouse(db_path: Path) -> bool:
    if not db_path.exists() or db_path.stat().st_size == 0:
        return False
    try:
        conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        try:
            cnt = conn.execute("SELECT COUNT(*) FROM dim_restaurant").fetchone()[0]
            return cnt > 0
        finally:
            conn.close()
    except sqlite3.Error:
        return False


def ensure_warehouse() -> Path:
    """Return a ready read-only SQLite warehouse path, building in /tmp if needed (cloud cold start)."""
    env_db = os.environ.get("TOMATO_DB_PATH")
    if env_db:
        p = Path(env_db)
        if _is_valid_warehouse(p):
            return p

    if _is_valid_warehouse(LOCAL_DB):
        return LOCAL_DB

    if _is_valid_warehouse(TMP_DB):
        return TMP_DB

    TMP_ROOT.mkdir(parents=True, exist_ok=True)
    zip_path = TMP_ROOT / "tomato_ads_v1.zip"
    raw_dir = TMP_ROOT / "raw"
    try:
        urllib.request.urlretrieve(DATASET_URL, str(zip_path))
        if raw_dir.exists():
            shutil.rmtree(raw_dir)
        raw_dir.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(zip_path, "r") as zf:
            zf.extractall(raw_dir)
        # Handle zip files that wrap CSVs in a single subdirectory
        if not (raw_dir / "orders.csv").exists():
            matches = list(raw_dir.rglob("orders.csv"))
            if matches:
                raw_dir = matches[0].parent
        build_warehouse(raw_dir, TMP_DB, compact=True)
    finally:
        if zip_path.exists():
            zip_path.unlink(missing_ok=True)
        extract_root = TMP_ROOT / "raw"
        if extract_root.exists():
            shutil.rmtree(extract_root, ignore_errors=True)

    return TMP_DB


def _ro_conn(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    conn.execute("PRAGMA query_only = ON;")
    conn.execute("PRAGMA cache_size = -16000;")
    return conn


def load_static_outputs() -> dict:
    """Load precomputed verified M2-M4, M6, Bonus JSON artifacts and the 2-page PDF bytes."""
    sql_files: dict[str, str] = {}
    for i in range(1, 16):
        key = f"q{i:02d}"
        p = SQL_DIR / f"{key}.sql"
        if p.exists():
            sql_files[key] = p.read_text(encoding="utf-8")

    return {
        "m3": _load_json("m3_incrementality.json"),
        "m4": _load_json("m4_week21_root_cause.json"),
        "q15": _load_json("q01_q15_results.json"),
        "m6_eval": _load_json("m6_eval_results.json"),
        "bonus": _load_json("bonus_modules.json"),
        "sql_files": sql_files,
        "pdf_bytes": PDF_PATH.read_bytes() if PDF_PATH.exists() else b"",
    }


def query_ads_console(
    db_path: Path,
    city: str = "ALL",
    wave: str = "ALL",
    cuisine: str = "ALL",
    objective: str = "ALL",
    exclude_kol_wk21: bool = False,
) -> dict:
    """Return filtered KPIs, weekly series, city CTR, cuisine paradox, ROAS benchmark, event study, and Wk-21 data."""
    m3_data = _load_json("m3_incrementality.json")
    m4_data = _load_json("m4_week21_root_cause.json")
    q15_data = _load_json("q01_q15_results.json")

    clauses_w, args_w = [], []
    if city != "ALL":
        clauses_w.append("city = ?")
        args_w.append(city)
    if wave in ("1", "2"):
        clauses_w.append("rollout_wave = ?")
        args_w.append(int(wave))
    if cuisine != "ALL":
        clauses_w.append("cuisine = ?")
        args_w.append(cuisine)
    if exclude_kol_wk21:
        clauses_w.append("is_kolkata_wk21 = 0")
    where_w = ("WHERE " + " AND ".join(clauses_w)) if clauses_w else ""

    clauses_c, args_c = [], []
    if city != "ALL":
        clauses_c.append("city = ?")
        args_c.append(city)
    if wave in ("1", "2"):
        clauses_c.append("rollout_wave = ?")
        args_c.append(int(wave))
    if cuisine != "ALL":
        clauses_c.append("cuisine = ?")
        args_c.append(cuisine)
    if objective != "ALL":
        clauses_c.append("objective = ?")
        args_c.append(objective)
    if exclude_kol_wk21:
        clauses_c.append("NOT (city = 'Kolkata' AND dataset_week = 21)")
    where_c = ("WHERE " + " AND ".join(clauses_c)) if clauses_c else ""

    conn = _ro_conn(db_path)
    try:
        wk_gmv, wk_ord = conn.execute(
            f"SELECT COALESCE(ROUND(SUM(gmv_items_inr), 2), 0), COALESCE(SUM(delivered_orders), 0) FROM mart_restaurant_weekly {where_w}",
            args_w,
        ).fetchone()
        weekly_rows = conn.execute(
            f"""
            SELECT dataset_week,
                   ROUND(SUM(gmv_items_inr), 0) AS gmv_inr,
                   ROUND(SUM(ad_spend_inr), 0) AS spend_inr,
                   SUM(delivered_orders) AS orders
            FROM mart_restaurant_weekly {where_w}
            GROUP BY dataset_week ORDER BY dataset_week
            """,
            args_w,
        ).fetchall()

        impr, view_impr, clicks, spend, ov105, excess = conn.execute(
            f"""
            SELECT COALESCE(SUM(impressions), 0),
                   COALESCE(SUM(viewable_impressions), 0),
                   COALESCE(SUM(clicks), 0),
                   COALESCE(ROUND(SUM(spend_inr), 2), 0),
                   COALESCE(SUM(is_overspend_gt105), 0),
                   COALESCE(ROUND(SUM(CASE WHEN is_overspend_gt105=1 THEN excess_spend_inr ELSE 0 END), 2), 0)
            FROM fct_campaign_daily {where_c}
            """,
            args_c,
        ).fetchone()

        attr_clauses = ["b.is_last_touch_24h = 1", "b.is_delivered = 1"]
        attr_args = []
        if city != "ALL":
            attr_clauses.append("b.city = ?")
            attr_args.append(city)
        if cuisine != "ALL":
            attr_clauses.append("r.cuisine = ?")
            attr_args.append(cuisine)
        if wave in ("1", "2"):
            attr_clauses.append("r.rollout_wave = ?")
            attr_args.append(int(wave))
        if objective != "ALL":
            attr_clauses.append("r.objective = ?")
            attr_args.append(objective)
        if exclude_kol_wk21:
            attr_clauses.append("NOT (b.city = 'Kolkata' AND substr(b.order_ts, 1, 10) BETWEEN '2026-08-24' AND '2026-08-30')")
        attr_gmv = conn.execute(
            f"""
            SELECT COALESCE(ROUND(SUM(b.items_value_inr), 2), 0)
            FROM bridge_click_attribution b
            JOIN dim_restaurant r ON r.restaurant_id = b.restaurant_id
            WHERE {' AND '.join(attr_clauses)}
            """,
            attr_args,
        ).fetchone()[0]

        city_ctr = conn.execute(
            f"""
            SELECT city, SUM(clicks), SUM(impressions),
                   ROUND(SUM(clicks)*100.0/NULLIF(SUM(impressions),0), 3) AS ctr_pct,
                   ROUND(SUM(spend_inr), 0) AS spend_inr
            FROM fct_campaign_daily {where_c}
            GROUP BY city ORDER BY ctr_pct DESC
            """,
            args_c,
        ).fetchall()
    finally:
        conn.close()

    q08_rows = q15_data.get("queries", {}).get("q08", {}).get("rows", [])
    conv_map = {r["cuisine"]: r["conv_24h_deliv_pct"] for r in q08_rows}
    cuis_iroas = [
        {
            "cuisine": s["segment"],
            "conv_24h_pct": conv_map.get(s["segment"], 0.0),
            "iroas": s["iroas"],
            "eb_iroas": s["eb_shrunk_iroas"],
            "spend_inr": s["spend_inr"],
        }
        for s in m3_data.get("heterogeneity", {}).get("cuisine", [])
    ]

    return {
        "filters": {
            "city": city,
            "wave": wave,
            "cuisine": cuisine,
            "objective": objective,
            "exclude_kol_wk21": exclude_kol_wk21,
        },
        "kpis": {
            "total_gmv_inr": wk_gmv,
            "delivered_orders": wk_ord,
            "total_spend_inr": spend,
            "impressions": impr,
            "viewable_impressions": view_impr,
            "clicks": clicks,
            "ctr_served_pct": round(clicks * 100.0 / impr, 4) if impr else 0.0,
            "ctr_viewable_pct": round(clicks * 100.0 / view_impr, 4) if view_impr else 0.0,
            "attributed_gmv_24h_inr": attr_gmv,
            "sales_roas_24h": round(attr_gmv / spend, 4) if spend else 0.0,
            "causal_twfe_iroas": m3_data.get("twfe_adopters_only", {}).get("iroas", 0.693),
            "causal_w1_w2_iroas": m3_data.get("did_estimators", {}).get("w1_ad_vs_w2_ad_wk9_16", {}).get("iroas", 0.4018),
            "overspend_days_gt105": ov105,
            "overspend_excess_inr": excess,
        },
        "weekly_series": [{"week": r[0], "gmv_inr": r[1], "spend_inr": r[2], "orders": r[3]} for r in weekly_rows],
        "city_ctr": [{"city": r[0], "clicks": r[1], "impressions": r[2], "ctr_pct": r[3], "spend_inr": r[4]} for r in city_ctr],
        "cuisine_paradox": cuis_iroas,
        "roas_comparison": [
            {"label": "Sales 24h", "iroas": m3_data["sales_benchmark_24h"]["roas"], "lo": None, "hi": None, "kind": "sales"},
            {
                "label": "Naive W2 DiD*",
                "iroas": m3_data["did_estimators"]["naive_w2_ad_vs_w2_na_no_kol"]["iroas"],
                "lo": m3_data["did_estimators"]["naive_w2_ad_vs_w2_na_no_kol"]["iroas_ci95"][0],
                "hi": m3_data["did_estimators"]["naive_w2_ad_vs_w2_na_no_kol"]["iroas_ci95"][1],
                "kind": "biased",
            },
            {
                "label": "TWFE (Clean)",
                "iroas": m3_data["twfe_adopters_only"]["iroas"],
                "lo": m3_data["twfe_adopters_only"]["ci95"][0],
                "hi": m3_data["twfe_adopters_only"]["ci95"][1],
                "kind": "clean",
            },
            {
                "label": "Reverse W2 DiD",
                "iroas": m3_data["did_estimators"]["w2_act_vs_w1_act_reverse"]["iroas"],
                "lo": m3_data["did_estimators"]["w2_act_vs_w1_act_reverse"]["iroas_ci95"][0],
                "hi": m3_data["did_estimators"]["w2_act_vs_w1_act_reverse"]["iroas_ci95"][1],
                "kind": "clean",
            },
            {
                "label": "Market ITT",
                "iroas": m3_data["did_estimators"]["w1_all_vs_w2_all_itt"]["iroas"],
                "lo": m3_data["did_estimators"]["w1_all_vs_w2_all_itt"]["iroas_ci95"][0],
                "hi": m3_data["did_estimators"]["w1_all_vs_w2_all_itt"]["iroas_ci95"][1],
                "kind": "clean",
            },
            {
                "label": "W1 vs W2 DiD",
                "iroas": m3_data["did_estimators"]["w1_ad_vs_w2_ad_wk9_16"]["iroas"],
                "lo": m3_data["did_estimators"]["w1_ad_vs_w2_ad_wk9_16"]["iroas_ci95"][0],
                "hi": m3_data["did_estimators"]["w1_ad_vs_w2_ad_wk9_16"]["iroas_ci95"][1],
                "kind": "clean",
            },
        ],
        "event_study": m3_data.get("event_study", []),
        "week21_kolkata": {
            "decomposition": m4_data.get("log_additive_decomposition", {}),
            "payment_matrix": m4_data.get("android_version_payment_matrix_wk21", {}),
            "daily": m4_data.get("kolkata_daily_aug21_sep01", []),
            "impact": m4_data.get("direct_impact_sizing", {}),
            "city_bridge": m4_data.get("all_india_city_bridge", []),
        },
    }


def query_restaurants(db_path: Path) -> list[dict]:
    """Return all 411 Boost restaurants ordered by total spend descending."""
    conn = _ro_conn(db_path)
    try:
        rows = conn.execute(
            """
            SELECT r.restaurant_id, r.name, r.city, r.cuisine, r.rating, r.objective,
                   r.daily_budget_inr, r.campaign_ended_early,
                   ROUND(SUM(cd.spend_inr), 2) AS total_spend,
                   SUM(cd.clicks) AS total_clicks,
                   SUM(cd.is_overspend_gt105) AS ov_days
            FROM dim_restaurant r
            JOIN fct_campaign_daily cd ON cd.restaurant_id = r.restaurant_id
            WHERE r.ever_ran_boost = 1
            GROUP BY r.restaurant_id, r.name, r.city, r.cuisine, r.rating, r.objective, r.daily_budget_inr, r.campaign_ended_early
            ORDER BY total_spend DESC
            """
        ).fetchall()
    finally:
        conn.close()
    return [
        {
            "restaurant_id": r[0],
            "name": r[1],
            "city": r[2],
            "cuisine": r[3],
            "rating": r[4],
            "objective": r[5],
            "daily_budget_inr": r[6],
            "ended_early": bool(r[7]),
            "total_spend_inr": r[8],
            "total_clicks": r[9],
            "overspend_days_gt105": r[10],
        }
        for r in rows
    ]


def query_restaurant_detail(db_path: Path, rest_id: str) -> dict | None:
    """Return restaurant-facing transparent scorecard with EB-shrunk iROAS, break-even CPC, and over-billing credit."""
    m3_data = _load_json("m3_incrementality.json")
    conn = _ro_conn(db_path)
    try:
        meta = conn.execute(
            """
            SELECT restaurant_id, name, city, cuisine, rating, rating_tier, rollout_wave,
                   campaign_id, campaign_start_date, campaign_end_date, objective,
                   daily_budget_inr, cpc_bid_inr, campaign_ended_early
            FROM dim_restaurant
            WHERE restaurant_id = ? AND ever_ran_boost = 1
            """,
            (rest_id.strip().upper(),),
        ).fetchone()
        if not meta:
            return None

        city, cuisine, rating_tier = meta[2], meta[3], meta[5]
        agg = conn.execute(
            """
            SELECT SUM(impressions), SUM(viewable_impressions), SUM(clicks),
                   ROUND(SUM(spend_inr), 2), SUM(is_overspend_gt105),
                   ROUND(SUM(CASE WHEN is_overspend_gt105=1 THEN excess_spend_inr ELSE 0 END), 2)
            FROM fct_campaign_daily
            WHERE restaurant_id = ?
            """,
            (meta[0],),
        ).fetchone()
        impr, v_impr, clicks, spend, ov_days, ov_excess = agg
        ctr_pct = round(clicks * 100.0 / impr, 4) if impr else 0.0
        avg_cpc = round(spend / clicks, 2) if clicks else 0.0

        peer_ctrs = [
            r[0]
            for r in conn.execute(
                """
                SELECT SUM(cd.clicks) * 100.0 / NULLIF(SUM(cd.impressions), 0) AS ctr
                FROM fct_campaign_daily cd
                JOIN dim_restaurant r ON r.restaurant_id = cd.restaurant_id
                WHERE r.city = ? AND r.cuisine = ?
                GROUP BY cd.restaurant_id
                ORDER BY ctr
                """,
                (city, cuisine),
            ).fetchall()
            if r[0] is not None
        ]
        peer_median_ctr = round(peer_ctrs[len(peer_ctrs) // 2], 4) if peer_ctrs else ctr_pct

        attr = conn.execute(
            """
            SELECT COUNT(*), ROUND(COALESCE(SUM(items_value_inr), 0), 2),
                   SUM(is_new_to_restaurant_order)
            FROM bridge_click_attribution
            WHERE restaurant_id = ? AND is_last_touch_24h = 1 AND is_delivered = 1
            """,
            (meta[0],),
        ).fetchone()
        attr_ord, attr_gmv, new_ord = attr
        new_share_pct = round(new_ord * 100.0 / attr_ord, 1) if attr_ord else 0.0

        cuis_eb = {s["segment"]: s["eb_shrunk_iroas"] for s in m3_data.get("heterogeneity", {}).get("cuisine", [])}
        rt_eb = {s["segment"]: s["eb_shrunk_iroas"] for s in m3_data.get("heterogeneity", {}).get("rating_tier", [])}
        est_iroas = round(0.5 * cuis_eb.get(cuisine, 0.402) + 0.5 * rt_eb.get(rating_tier, 0.402), 3)
        est_inc_gmv = round(spend * est_iroas, 2)
        avg_ov = (attr_gmv / attr_ord) if attr_ord else 574.0
        est_inc_orders = int(round(est_inc_gmv / avg_ov))
        breakeven_cpc = round(avg_cpc * est_iroas, 2) if avg_cpc > 0 else 0.0

        weekly = conn.execute(
            """
            SELECT dataset_week, delivered_orders, ROUND(gmv_items_inr, 0), ROUND(ad_spend_inr, 0), is_campaign_active
            FROM mart_restaurant_weekly
            WHERE restaurant_id = ?
            ORDER BY dataset_week
            """,
            (meta[0],),
        ).fetchall()
    finally:
        conn.close()

    return {
        "profile": {
            "restaurant_id": meta[0],
            "name": meta[1],
            "city": city,
            "cuisine": cuisine,
            "rating": meta[4],
            "rating_tier": rating_tier,
            "rollout_wave": meta[6],
            "campaign_id": meta[7],
            "start_date": meta[8],
            "end_date": meta[9],
            "objective": meta[10],
            "daily_budget_inr": meta[11],
            "cpc_bid_inr": meta[12],
            "ended_early": bool(meta[13]),
        },
        "metrics": {
            "impressions": impr,
            "viewable_impressions": v_impr,
            "clicks": clicks,
            "spend_inr": spend,
            "avg_cpc_inr": avg_cpc,
            "ctr_served_pct": ctr_pct,
            "peer_median_ctr_pct": peer_median_ctr,
            "attributed_orders_24h": attr_ord,
            "attributed_gmv_24h_inr": attr_gmv,
            "sales_roas_24h": round(attr_gmv / spend, 2) if spend else 0.0,
            "new_to_restaurant_orders": new_ord,
            "new_to_restaurant_pct": new_share_pct,
            "est_segment_iroas": est_iroas,
            "est_incremental_gmv_inr": est_inc_gmv,
            "est_incremental_orders": est_inc_orders,
            "breakeven_cpc_inr": breakeven_cpc,
            "overspend_days_gt105": ov_days,
            "credit_eligible_overage_inr": ov_excess,
        },
        "weekly": [{"week": r[0], "orders": r[1], "gmv_inr": r[2], "spend_inr": r[3], "active": bool(r[4])} for r in weekly],
    }


def run_budget_optimiser(dimension: str = "cuisine", budget: float = 7774394.02, max_shift: float = 0.5) -> dict:
    """Run live KKT budget optimiser across cuisine or rating segments."""
    bonus_data = _load_json("bonus_modules.json")
    max_shift_clamped = min(0.9, max(0.05, float(max_shift)))
    budget_clamped = min(50_000_000.0, max(100_000.0, float(budget)))
    dim = "rating" if dimension == "rating" else "cuisine"
    segs = (
        bonus_data["budget_optimiser"]["rating_segments"]
        if dim == "rating"
        else bonus_data["budget_optimiser"]["cuisine_segments"]
    )
    return {"dimension": dim, **optimize_budget(segs, budget_clamped, max_shift=max_shift_clamped)}


def get_alerts(severity: str = "ALL") -> dict:
    """Return anomaly alert summary and optionally severity-filtered alert list."""
    bonus_data = _load_json("bonus_modules.json")
    sev = severity.upper()
    alerts = bonus_data.get("anomaly_alerts", {}).get("alerts", [])
    if sev in ("P0", "P1", "P2"):
        alerts = [a for a in alerts if a["severity"] == sev]
    return {"summary": bonus_data.get("anomaly_alerts", {}).get("summary", {}), "alerts": alerts}
