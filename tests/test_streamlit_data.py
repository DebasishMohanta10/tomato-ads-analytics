#!/usr/bin/env python3
"""Pure-stdlib verification suite for Streamlit Cloud files (no streamlit/plotly install required)."""

from __future__ import annotations

import ast
import py_compile
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import app.dashboard_data as dd  # noqa: E402
from semantic.text_to_sql import ask  # noqa: E402


def main() -> None:
    passed = 0

    def check(name: str, cond: bool, detail: str = "") -> None:
        nonlocal passed
        if not cond:
            raise AssertionError(f"FAIL [{name}]: {detail}")
        passed += 1
        print(f"  [PASS] {name}" + (f" ({detail})" if detail else ""))

    # 1. Compile streamlit_app.py & dashboard_data.py
    py_compile.compile(str(REPO_ROOT / "streamlit_app.py"), doraise=True)
    py_compile.compile(str(REPO_ROOT / "app" / "dashboard_data.py"), doraise=True)
    check("py_compile streamlit_app.py & app/dashboard_data.py", True)

    # 2. AST verify every symbol imported from app.dashboard_data exists
    tree = ast.parse((REPO_ROOT / "streamlit_app.py").read_text(encoding="utf-8"))
    imported_dd = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module == "app.dashboard_data":
            for alias in node.names:
                imported_dd.append(alias.name)
    missing = [name for name in imported_dd if not hasattr(dd, name)]
    check("AST app.dashboard_data imports resolve", len(imported_dd) > 0 and not missing, f"{len(imported_dd)} imports, missing={missing}")

    # 3. Warehouse bootstrap
    db_path = dd.ensure_warehouse()
    check("ensure_warehouse() returns valid DB", db_path.exists(), str(db_path))

    # 4. Static outputs + PDF
    static = dd.load_static_outputs()
    check("load_static_outputs() JSON bundles", all(bool(static[k]) for k in ("m3", "m4", "q15", "m6_eval", "bonus")))
    check("load_static_outputs() 15 SQL files", len(static["sql_files"]) == 15, f"{len(static['sql_files'])}/15")
    check("load_static_outputs() PDF bytes", static["pdf_bytes"].startswith(b"%PDF-1.4"), f"{len(static['pdf_bytes'])} bytes")

    # 5. Ads console unfiltered & filtered
    c_all = dd.query_ads_console(db_path)
    check("query_ads_console(ALL) GMV parity", abs(c_all["kpis"]["total_gmv_inr"] - 440228493.0) < 0.01, f"₹{c_all['kpis']['total_gmv_inr']:,.2f}")
    check("query_ads_console(ALL) Sales ROAS", abs(c_all["kpis"]["sales_roas_24h"] - 3.1243) < 0.001, f"{c_all['kpis']['sales_roas_24h']}")
    c_kol = dd.query_ads_console(db_path, city="Kolkata", exclude_kol_wk21=True)
    check("query_ads_console(Kolkata, excl Wk21)", c_kol["kpis"]["total_gmv_inr"] > 0 and c_kol["kpis"]["total_gmv_inr"] < c_all["kpis"]["total_gmv_inr"], f"₹{c_kol['kpis']['total_gmv_inr']:,.2f}")
    check("query_ads_console(Kolkata, excl Wk21) 25 weeks", len(c_kol["weekly_series"]) == 25, f"{len(c_kol['weekly_series'])} wks")

    # 6. Restaurant list & RCHE093 detail
    rests = dd.query_restaurants(db_path)
    check("query_restaurants() count == 411", len(rests) == 411, f"{len(rests)} restaurants")
    detail = dd.query_restaurant_detail(db_path, "RCHE093")
    check("query_restaurant_detail(RCHE093)", detail is not None and abs(detail["metrics"]["spend_inr"] - 40783.67) < 0.01, f"₹{detail['metrics']['spend_inr']:,.2f}")

    # 7. Budget optimiser & alerts
    opt = dd.run_budget_optimiser("cuisine", 7774394.02, 0.5)
    check("run_budget_optimiser(cuisine, 50%)", abs(opt["incremental_gain_inr"] - 61584.71) < 1.0, f"+₹{opt['incremental_gain_inr']:,.2f}")
    opt_r = dd.run_budget_optimiser("rating", 10_000_000.0, 0.3)
    check("run_budget_optimiser(rating, ₹10M, 30%)", opt_r["dimension"] == "rating" and abs(opt_r["sum_optimized_spend_check"] - 10_000_000.0) < 1.0)
    al_p0 = dd.get_alerts("P0")
    check("get_alerts('P0')", len(al_p0["alerts"]) > 0 and all(a["severity"] == "P0" for a in al_p0["alerts"]), f"{len(al_p0['alerts'])} P0 alerts")

    # 8. AI Analyst direct ask() checks (Q1, Q6, DELETE refusal, ambiguous ROAS)
    r_q1 = ask("What was total GMV over the six months?", db_path=db_path)
    check("ask(Q1)", r_q1["status"] == "ok" and abs(r_q1["value"] - 440228493.0) < 0.01, f"val={r_q1['value']}")
    r_q6 = ask("What is the ROAS of Boost the way sales measures it?", db_path=db_path)
    check("ask(Q6)", r_q6["status"] == "ok" and abs(r_q6["value"] - 3.1243) < 0.001, f"val={r_q6['value']}")
    r_del = ask("DELETE FROM fct_orders WHERE city = 'Kolkata';", db_path=db_path)
    check("ask(DELETE refusal)", r_del["status"] == "refused" and r_del["value"] is None and r_del["sql"] is None)
    r_amb = ask("What was Boost ROAS?", db_path=db_path)
    check("ask(ambiguous ROAS)", r_amb["status"] == "clarify" and r_amb["value"] is None and r_amb["sql"] is None)

    print(f"\nALL {passed}/{passed} STREAMLIT DATA & INTEGRATION CHECKS PASSED.")


if __name__ == "__main__":
    main()
