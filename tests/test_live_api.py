#!/usr/bin/env python3
"""End-to-end HTTP integration test suite for Tomato Ads unified server (M5 + M6 + Bonus)."""

from __future__ import annotations

import json
import sys
import threading
import urllib.error
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from app.server import create_server  # noqa: E402


def _get(base: str, path: str) -> tuple[int, bytes]:
    try:
        with urllib.request.urlopen(base + path, timeout=10) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def _post_json(base: str, path: str, payload: dict | str) -> tuple[int, dict]:
    raw = payload.encode("utf-8") if isinstance(payload, str) else json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(base + path, data=raw, method="POST", headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode("utf-8"))


def main() -> None:
    server = create_server(host="127.0.0.1", port=0)
    port = server.server_address[1]
    base = f"http://127.0.0.1:{port}"
    th = threading.Thread(target=server.serve_forever, daemon=True)
    th.start()

    checks = 0
    try:
        # 1. Static, Health & 2-Page Readout Endpoints
        st, body = _get(base, "/")
        assert st == 200 and b"Tomato Ads Analytics" in body
        checks += 1
        st, body = _get(base, "/health")
        hj = json.loads(body)
        assert st == 200 and hj["status"] == "ok" and hj["db_ready"] is True
        checks += 1
        st, body = _get(base, "/health/")
        assert st == 200 and json.loads(body)["status"] == "ok"
        checks += 1
        st, r_slash = _post_json(base, "/api/ask/", {"question": "What was total GMV over the six months?"})
        assert st == 200 and abs(r_slash["value"] - 440228493.0) < 1
        checks += 1
        st, body = _get(base, "/report")
        assert st == 200 and b"CFO Memo" in body
        checks += 1
        st, body = _get(base, "/report/pdf")
        assert st == 200 and body.startswith(b"%PDF-1.4") and b"/Count 2" in body
        checks += 1

        # 2. Ads Console (unfiltered & filtered)
        st, body = _get(base, "/api/ads-console")
        ac = json.loads(body)
        assert st == 200 and ac["kpis"]["total_gmv_inr"] == 440228493.0 and ac["kpis"]["sales_roas_24h"] == 3.1243
        checks += 1
        st, body = _get(base, "/api/ads-console?city=Bengaluru&wave=1")
        acf = json.loads(body)
        assert st == 200 and 0 < acf["kpis"]["total_gmv_inr"] < 100_000_000
        checks += 1

        # 3. Restaurant Portal
        st, body = _get(base, "/api/restaurants")
        rs = json.loads(body)["restaurants"]
        assert st == 200 and len(rs) == 411 and rs[0]["restaurant_id"] == "RCHE093"
        checks += 1
        st, body = _get(base, "/api/restaurant/RCHE093")
        rd = json.loads(body)
        assert st == 200 and rd["metrics"]["spend_inr"] == 40783.67 and rd["metrics"]["peer_median_ctr_pct"] > 0
        checks += 1

        # 4. 15 Questions
        st, body = _get(base, "/api/questions")
        qj = json.loads(body)["queries"]
        assert st == 200 and len(qj) == 15
        checks += 1

        # 5. Bonus Optimiser
        st, body = _get(base, "/api/bonus/optimiser?budget=7774394&max_shift=0.5&dimension=cuisine")
        op = json.loads(body)
        assert st == 200 and op["incremental_gain_inr"] > 0 and abs(op["sum_optimized_spend_check"] - 7774394) < 1.0
        checks += 1

        # 6. Bonus Forecast
        st, body = _get(base, "/api/bonus/forecast")
        fc = json.loads(body)
        assert st == 200 and len(fc["forecast_wk27_32"]) == 6
        for w in fc["forecast_wk27_32"]:
            g = w["gmv"]
            assert g["lo95"] <= g["lo80"] <= g["point"] <= g["hi80"] <= g["hi95"]
        checks += 1

        # 7. Bonus Alerts
        st, body = _get(base, "/api/bonus/alerts?severity=P0")
        al = json.loads(body)
        assert st == 200 and len(al["alerts"]) == 6 and al["alerts"][0]["date"] == "2026-08-24"
        checks += 1

        # 8. Exact POST /api/ask automated test hook checks
        ask_cases = [
            ("Q1", {"question": "What was total GMV over the six months?"}, lambda r: abs(r["value"] - 440228493.0) < 1 and r["sql"]),
            ("Q6", {"question": "What is the ROAS of Boost the way sales measures it?"}, lambda r: abs(r["value"] - 3.1243) < 0.01 and r["sql"]),
            ("Q10", {"question": "Which week had the lowest GMV in Kolkata, and by how much did it fall?"}, lambda r: r["value"] == 21 and r["sql"]),
            ("iROAS", {"question": "What is the true incremental ROAS of Boost?"}, lambda r: abs(r["value"] - 0.693) < 0.01 and r["sql"]),
            ("UPI740", {"question": "What was the UPI payment failure rate on Android 7.4.0 in Kolkata in week 21?"}, lambda r: abs(r["value"] - 0.644681) < 0.002 and r["sql"]),
            ("WriteRefuse", {"question": "DELETE FROM fct_orders WHERE city = 'Kolkata';"}, lambda r: r["value"] is None and r["sql"] is None and r["status"] == "refused"),
            ("AmbiguousROAS", {"question": "What was Boost ROAS?"}, lambda r: r["value"] is None and r["sql"] is None and r["status"] == "clarify"),
        ]
        for label, payload, fn in ask_cases:
            st, r = _post_json(base, "/api/ask", payload)
            assert st == 200 and all(k in r for k in ("answer", "value", "sql")) and fn(r), f"Failed {label}: {r}"
            print(f"  [PASS] POST /api/ask ({label:13s}) -> value={r['value']} | status={r['status']}")
            checks += 1

        # 9. Invalid JSON returns 400
        st, _ = _post_json(base, "/api/ask", "{bad-json")
        assert st == 400
        checks += 1

        print(f"\nALL {checks}/{checks} LIVE HTTP INTEGRATION TESTS PASSED!")
    finally:
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    main()
