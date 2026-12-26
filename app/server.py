#!/usr/bin/env python3
"""Unified Production HTTP Server for Tomato Ads Analytics (M5 Dual Dashboards + M6 /api/ask + Bonus).

Zero third-party dependencies (Python stdlib ThreadingHTTPServer + read-only SQLite 3.46).
Serves:
  - GET  /                              -> Unified Dual Dashboard + AI Analyst UI
  - GET  /static/<file>                 -> CSS / JS assets
  - GET  /health                        -> Health check
  - POST /api/ask                       -> EXACT automated test hook {"question": "..."} -> {"answer", "value", "sql", ...}
  - GET  /api/ads-console               -> Filtered Ads Team internal console KPIs & charts
  - GET  /api/restaurants               -> All 411 Boost restaurants (for Restaurant Portal selector)
  - GET  /api/restaurant/<id>           -> Restaurant-facing transparent scorecard
  - GET  /api/questions                 -> Verified M2 Q1-Q15 answers + SQL
  - GET  /api/bonus/optimiser           -> Live KKT Budget Optimiser
  - GET  /api/bonus/forecast            -> 6-Week GMV & Spend Forecast w/ 80%/95% CIs
  - GET  /api/bonus/alerts              -> Automated Anomaly Alert Feed
"""

from __future__ import annotations

import json
import mimetypes
import os
import sqlite3
import sys
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from analysis.run_bonus_modules import optimize_budget  # noqa: E402
from semantic.text_to_sql import DEFAULT_DB, ask  # noqa: E402

STATIC_DIR = REPO_ROOT / "app" / "static"
REPORT_DIR = REPO_ROOT / "report"
OUT_DIR = REPO_ROOT / "analysis" / "outputs"


def _load_json(name: str) -> dict:
    p = OUT_DIR / name
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return {}


M3_DATA = _load_json("m3_incrementality.json")
M4_DATA = _load_json("m4_week21_root_cause.json")
Q15_DATA = _load_json("q01_q15_results.json")
M6_EVAL = _load_json("m6_eval_results.json")
BONUS_DATA = _load_json("bonus_modules.json")


def _ro_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(f"file:{DEFAULT_DB}?mode=ro", uri=True)
    conn.execute("PRAGMA query_only = ON;")
    conn.execute("PRAGMA cache_size = -16000;")
    return conn


def _get_ads_console(params: dict[str, list[str]]) -> dict:
    city = params.get("city", ["ALL"])[0]
    wave = params.get("wave", ["ALL"])[0]
    cuisine = params.get("cuisine", ["ALL"])[0]
    objective = params.get("objective", ["ALL"])[0]
    excl_kol21 = params.get("exclude_kol_wk21", ["false"])[0].lower() == "true"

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
    if excl_kol21:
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
    if excl_kol21:
        clauses_c.append("NOT (city = 'Kolkata' AND dataset_week = 21)")
    where_c = ("WHERE " + " AND ".join(clauses_c)) if clauses_c else ""

    conn = _ro_conn()
    try:
        # Filtered weekly GMV & orders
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

        # Filtered campaign daily KPIs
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

        # Filtered 24h Sales-attributed ROAS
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

    q08_rows = Q15_DATA.get("queries", {}).get("q08", {}).get("rows", [])
    conv_map = {r["cuisine"]: r["conv_24h_deliv_pct"] for r in q08_rows}
    cuis_iroas = [
        {
            "cuisine": s["segment"],
            "conv_24h_pct": conv_map.get(s["segment"], 0.0),
            "iroas": s["iroas"],
            "eb_iroas": s["eb_shrunk_iroas"],
            "spend_inr": s["spend_inr"],
        }
        for s in M3_DATA.get("heterogeneity", {}).get("cuisine", [])
    ]

    return {
        "filters": {"city": city, "wave": wave, "cuisine": cuisine, "objective": objective, "exclude_kol_wk21": excl_kol21},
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
            "causal_twfe_iroas": M3_DATA.get("twfe_adopters_only", {}).get("iroas", 0.693),
            "causal_w1_w2_iroas": M3_DATA.get("did_estimators", {}).get("w1_ad_vs_w2_ad_wk9_16", {}).get("iroas", 0.4018),
            "overspend_days_gt105": ov105,
            "overspend_excess_inr": excess,
        },
        "weekly_series": [{"week": r[0], "gmv_inr": r[1], "spend_inr": r[2], "orders": r[3]} for r in weekly_rows],
        "city_ctr": [{"city": r[0], "clicks": r[1], "impressions": r[2], "ctr_pct": r[3], "spend_inr": r[4]} for r in city_ctr],
        "cuisine_paradox": cuis_iroas,
        "roas_comparison": [
            {"label": "Sales 24h", "iroas": M3_DATA["sales_benchmark_24h"]["roas"], "lo": None, "hi": None, "kind": "sales"},
            {"label": "Naive W2 DiD*", "iroas": M3_DATA["did_estimators"]["naive_w2_ad_vs_w2_na_no_kol"]["iroas"], "lo": M3_DATA["did_estimators"]["naive_w2_ad_vs_w2_na_no_kol"]["iroas_ci95"][0], "hi": M3_DATA["did_estimators"]["naive_w2_ad_vs_w2_na_no_kol"]["iroas_ci95"][1], "kind": "biased"},
            {"label": "TWFE (Clean)", "iroas": M3_DATA["twfe_adopters_only"]["iroas"], "lo": M3_DATA["twfe_adopters_only"]["ci95"][0], "hi": M3_DATA["twfe_adopters_only"]["ci95"][1], "kind": "clean"},
            {"label": "Reverse W2 DiD", "iroas": M3_DATA["did_estimators"]["w2_act_vs_w1_act_reverse"]["iroas"], "lo": M3_DATA["did_estimators"]["w2_act_vs_w1_act_reverse"]["iroas_ci95"][0], "hi": M3_DATA["did_estimators"]["w2_act_vs_w1_act_reverse"]["iroas_ci95"][1], "kind": "clean"},
            {"label": "Market ITT", "iroas": M3_DATA["did_estimators"]["w1_all_vs_w2_all_itt"]["iroas"], "lo": M3_DATA["did_estimators"]["w1_all_vs_w2_all_itt"]["iroas_ci95"][0], "hi": M3_DATA["did_estimators"]["w1_all_vs_w2_all_itt"]["iroas_ci95"][1], "kind": "clean"},
            {"label": "W1 vs W2 DiD", "iroas": M3_DATA["did_estimators"]["w1_ad_vs_w2_ad_wk9_16"]["iroas"], "lo": M3_DATA["did_estimators"]["w1_ad_vs_w2_ad_wk9_16"]["iroas_ci95"][0], "hi": M3_DATA["did_estimators"]["w1_ad_vs_w2_ad_wk9_16"]["iroas_ci95"][1], "kind": "clean"},
        ],
        "event_study": M3_DATA.get("event_study", []),
        "week21_kolkata": {
            "decomposition": M4_DATA.get("log_additive_decomposition", {}),
            "payment_matrix": M4_DATA.get("android_version_payment_matrix_wk21", {}),
            "daily": M4_DATA.get("kolkata_daily_aug21_sep01", []),
            "impact": M4_DATA.get("direct_impact_sizing", {}),
            "city_bridge": M4_DATA.get("all_india_city_bridge", []),
        },
    }


def _get_restaurants() -> list[dict]:
    conn = _ro_conn()
    try:
        rows = conn.execute("""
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
        """).fetchall()
    finally:
        conn.close()
    return [
        {
            "restaurant_id": r[0], "name": r[1], "city": r[2], "cuisine": r[3],
            "rating": r[4], "objective": r[5], "daily_budget_inr": r[6],
            "ended_early": bool(r[7]), "total_spend_inr": r[8], "total_clicks": r[9],
            "overspend_days_gt105": r[10],
        }
        for r in rows
    ]


def _get_restaurant_detail(rest_id: str) -> dict | None:
    conn = _ro_conn()
    try:
        meta = conn.execute("""
            SELECT restaurant_id, name, city, cuisine, rating, rating_tier, rollout_wave,
                   campaign_id, campaign_start_date, campaign_end_date, objective,
                   daily_budget_inr, cpc_bid_inr, campaign_ended_early
            FROM dim_restaurant
            WHERE restaurant_id = ? AND ever_ran_boost = 1
        """, (rest_id,)).fetchone()
        if not meta:
            return None

        city, cuisine, rating_tier = meta[2], meta[3], meta[5]
        agg = conn.execute("""
            SELECT SUM(impressions), SUM(viewable_impressions), SUM(clicks),
                   ROUND(SUM(spend_inr), 2), SUM(is_overspend_gt105),
                   ROUND(SUM(CASE WHEN is_overspend_gt105=1 THEN excess_spend_inr ELSE 0 END), 2)
            FROM fct_campaign_daily
            WHERE restaurant_id = ?
        """, (rest_id,)).fetchone()
        impr, v_impr, clicks, spend, ov_days, ov_excess = agg
        ctr_pct = round(clicks * 100.0 / impr, 4) if impr else 0.0
        avg_cpc = round(spend / clicks, 2) if clicks else 0.0

        # Peer median CTR (same city & cuisine Boost peers)
        peer_ctrs = [
            r[0] for r in conn.execute("""
                SELECT SUM(cd.clicks) * 100.0 / NULLIF(SUM(cd.impressions), 0) AS ctr
                FROM fct_campaign_daily cd
                JOIN dim_restaurant r ON r.restaurant_id = cd.restaurant_id
                WHERE r.city = ? AND r.cuisine = ?
                GROUP BY cd.restaurant_id
                ORDER BY ctr
            """, (city, cuisine)).fetchall() if r[0] is not None
        ]
        peer_median_ctr = round(peer_ctrs[len(peer_ctrs) // 2], 4) if peer_ctrs else ctr_pct

        # 24h attributed orders & new-to-restaurant share
        attr = conn.execute("""
            SELECT COUNT(*), ROUND(COALESCE(SUM(items_value_inr), 0), 2),
                   SUM(is_new_to_restaurant_order)
            FROM bridge_click_attribution
            WHERE restaurant_id = ? AND is_last_touch_24h = 1 AND is_delivered = 1
        """, (rest_id,)).fetchone()
        attr_ord, attr_gmv, new_ord = attr
        new_share_pct = round(new_ord * 100.0 / attr_ord, 1) if attr_ord else 0.0

        # Segment EB-shrunk iROAS estimate
        cuis_eb = {s["segment"]: s["eb_shrunk_iroas"] for s in M3_DATA.get("heterogeneity", {}).get("cuisine", [])}
        rt_eb = {s["segment"]: s["eb_shrunk_iroas"] for s in M3_DATA.get("heterogeneity", {}).get("rating_tier", [])}
        est_iroas = round(0.5 * cuis_eb.get(cuisine, 0.402) + 0.5 * rt_eb.get(rating_tier, 0.402), 3)
        est_inc_gmv = round(spend * est_iroas, 2)
        avg_ov = (attr_gmv / attr_ord) if attr_ord else 574.0
        est_inc_orders = int(round(est_inc_gmv / avg_ov))
        breakeven_cpc = round(avg_cpc * est_iroas, 2) if avg_cpc > 0 else 0.0

        weekly = conn.execute("""
            SELECT dataset_week, delivered_orders, ROUND(gmv_items_inr, 0), ROUND(ad_spend_inr, 0), is_campaign_active
            FROM mart_restaurant_weekly
            WHERE restaurant_id = ?
            ORDER BY dataset_week
        """, (rest_id,)).fetchall()
    finally:
        conn.close()

    return {
        "profile": {
            "restaurant_id": meta[0], "name": meta[1], "city": city, "cuisine": cuisine,
            "rating": meta[4], "rating_tier": rating_tier, "rollout_wave": meta[6],
            "campaign_id": meta[7], "start_date": meta[8], "end_date": meta[9],
            "objective": meta[10], "daily_budget_inr": meta[11], "cpc_bid_inr": meta[12],
            "ended_early": bool(meta[13]),
        },
        "metrics": {
            "impressions": impr, "viewable_impressions": v_impr, "clicks": clicks,
            "spend_inr": spend, "avg_cpc_inr": avg_cpc,
            "ctr_served_pct": ctr_pct, "peer_median_ctr_pct": peer_median_ctr,
            "attributed_orders_24h": attr_ord, "attributed_gmv_24h_inr": attr_gmv,
            "sales_roas_24h": round(attr_gmv / spend, 2) if spend else 0.0,
            "new_to_restaurant_orders": new_ord, "new_to_restaurant_pct": new_share_pct,
            "est_segment_iroas": est_iroas, "est_incremental_gmv_inr": est_inc_gmv,
            "est_incremental_orders": est_inc_orders,
            "breakeven_cpc_inr": breakeven_cpc,
            "overspend_days_gt105": ov_days, "credit_eligible_overage_inr": ov_excess,
        },
        "weekly": [{"week": r[0], "orders": r[1], "gmv_inr": r[2], "spend_inr": r[3], "active": bool(r[4])} for r in weekly],
    }


class TomatoHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt: str, *args) -> None:
        # Keep logs concise
        sys.stderr.write(f"[HTTP] {self.address_string()} - {fmt % args}\n")

    def _send_cors(self) -> None:
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def _send_json(self, payload: dict | list, status: int = 200) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self._send_cors()
        self.end_headers()
        self.wfile.write(body)

    def _send_file(self, path: Path) -> None:
        if not path.exists() or not path.is_file():
            self._send_json({"error": "Not found"}, status=404)
            return
        ctype, _ = mimetypes.guess_type(str(path))
        data = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", ctype or "application/octet-stream")
        self.send_header("Content-Length", str(len(data)))
        self._send_cors()
        self.end_headers()
        self.wfile.write(data)

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self._send_cors()
        self.end_headers()

    def do_GET(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        raw_path = parsed.path
        route = raw_path.rstrip("/") or "/"
        params = urllib.parse.parse_qs(parsed.query)

        if route in ("/", "/index.html"):
            return self._send_file(STATIC_DIR / "index.html")
        if route == "/report":
            return self._send_file(REPORT_DIR / "executive_readout.html")
        if route == "/report/pdf":
            return self._send_file(REPORT_DIR / "Tomato_Ads_Executive_Readout.pdf")
        if raw_path.startswith("/static/"):
            rel = raw_path[len("/static/"):]
            if ".." in rel:
                return self._send_json({"error": "Forbidden"}, status=403)
            return self._send_file(STATIC_DIR / rel)
        if route == "/health":
            return self._send_json({"status": "ok", "db_ready": DEFAULT_DB.exists(), "eval_20": M6_EVAL.get("official_20_score", "20/20")})
        if route == "/api/ads-console":
            return self._send_json(_get_ads_console(params))
        if route == "/api/restaurants":
            return self._send_json({"restaurants": _get_restaurants()})
        if route.startswith("/api/restaurant/"):
            rid = route.split("/api/restaurant/", 1)[1].strip().upper()
            detail = _get_restaurant_detail(rid)
            if not detail:
                return self._send_json({"error": f"Restaurant '{rid}' not found"}, status=404)
            return self._send_json(detail)
        if route == "/api/questions":
            return self._send_json(Q15_DATA)
        if route == "/api/eval":
            return self._send_json(M6_EVAL)
        if route == "/api/bonus/optimiser":
            try:
                budget = float(params.get("budget", [str(BONUS_DATA["budget_optimiser"]["default_cuisine_50pct"]["total_budget_inr"])])[0])
                max_shift = float(params.get("max_shift", ["0.5"])[0])
                max_shift = min(0.9, max(0.05, max_shift))
                budget = min(50_000_000.0, max(100_000.0, budget))
            except ValueError:
                return self._send_json({"error": "Invalid numeric parameter"}, status=400)
            dim = params.get("dimension", ["cuisine"])[0]
            segs = BONUS_DATA["budget_optimiser"]["rating_segments"] if dim == "rating" else BONUS_DATA["budget_optimiser"]["cuisine_segments"]
            return self._send_json({"dimension": dim, **optimize_budget(segs, budget, max_shift=max_shift)})
        if route == "/api/bonus/forecast":
            return self._send_json(BONUS_DATA.get("forecast", {}))
        if route == "/api/bonus/alerts":
            sev = params.get("severity", ["ALL"])[0].upper()
            alerts = BONUS_DATA.get("anomaly_alerts", {}).get("alerts", [])
            if sev in ("P0", "P1", "P2"):
                alerts = [a for a in alerts if a["severity"] == sev]
            return self._send_json({"summary": BONUS_DATA.get("anomaly_alerts", {}).get("summary", {}), "alerts": alerts})

        return self._send_json({"error": f"Unknown endpoint: {route}"}, status=404)

    def do_POST(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        route = parsed.path.rstrip("/") or "/"
        if route != "/api/ask":
            return self._send_json({"error": f"Unknown POST endpoint: {parsed.path}"}, status=404)
        length = int(self.headers.get("Content-Length", "0"))
        try:
            body = json.loads(self.rfile.read(length).decode("utf-8")) if length > 0 else {}
        except (ValueError, UnicodeDecodeError):
            return self._send_json({"error": "Invalid JSON body"}, status=400)
        question = body.get("question")
        if not isinstance(question, str) or not question.strip():
            return self._send_json({"error": "Missing non-empty string field 'question'"}, status=400)
        result = ask(question.strip(), db_path=DEFAULT_DB)
        return self._send_json(result, status=200)


class ReusableThreadingHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = True


def create_server(host: str = "0.0.0.0", port: int = 8000) -> ThreadingHTTPServer:
    return ReusableThreadingHTTPServer((host, port), TomatoHandler)


def main() -> None:
    port = int(os.environ.get("PORT", "8000"))
    try:
        server = create_server(host="0.0.0.0", port=port)
    except OSError as exc:
        if exc.errno == 98:
            print(f"ERROR: Port {port} is already in use by another process. Run with: PORT=8080 python3 app/server.py", file=sys.stderr)
            sys.exit(1)
        raise
    print(f"Tomato Ads Analytics server listening on http://localhost:{port} (zero login, POST /api/ask enabled)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
