#!/usr/bin/env python3
"""Zero-dependency automated data quality test runner for Tomato Ads (Milestone M1).

Executes:
1. All declarative schema tests from models/schema.yml:
   - unique, not_null, accepted_values, relationships, and composite primary_key uniqueness
2. All custom singular invariant tests (tests/singular/assert_*.sql) — strict PASS/FAIL
3. All observability warning tests (tests/singular/warn_*.sql) — WARN summary with exact counts
4. Writes Markdown report to docs/data_quality_test_report.md and exits non-zero on any FAIL.
"""

from __future__ import annotations

import argparse
import sqlite3
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB = REPO_ROOT / "data" / "processed" / "tomato_ads.db"
SCHEMA_YML = REPO_ROOT / "models" / "schema.yml"
SINGULAR_DIR = REPO_ROOT / "tests" / "singular"
REPORT_MD = REPO_ROOT / "docs" / "data_quality_test_report.md"


def parse_inline_list(raw: str) -> list[str]:
    inner = raw.strip()[1:-1].strip()
    if not inner:
        return []
    items, buf, in_quote = [], [], None
    for ch in inner:
        if ch in ('"', "'") and in_quote is None:
            in_quote = ch
        elif ch == in_quote:
            in_quote = None
        elif ch == "," and in_quote is None:
            items.append("".join(buf).strip().strip('"').strip("'"))
            buf = []
        else:
            buf.append(ch)
    if buf:
        items.append("".join(buf).strip().strip('"').strip("'"))
    return items


def parse_schema_yml(path: Path) -> list[dict]:
    """Lightweight parser for dbt-style models/schema.yml (stdlib only)."""
    models: list[dict] = []
    cur_model: dict | None = None
    cur_col: dict | None = None
    in_tests = False
    in_rel = False

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        if not raw_line.strip() or raw_line.strip().startswith("#"):
            continue
        indent = len(raw_line) - len(raw_line.lstrip(" "))
        line = raw_line.strip()

        if indent == 2 and line.startswith("- name:"):
            cur_model = {"name": line.split(":", 1)[1].strip(), "primary_key": [], "columns": []}
            models.append(cur_model)
            cur_col = None
            in_tests = in_rel = False
        elif cur_model is not None and indent == 4 and line.startswith("primary_key:"):
            cur_model["primary_key"] = parse_inline_list(line.split(":", 1)[1])
        elif cur_model is not None and indent == 6 and line.startswith("- name:"):
            cur_col = {"name": line.split(":", 1)[1].strip(), "tests": []}
            cur_model["columns"].append(cur_col)
            in_tests = in_rel = False
        elif cur_col is not None and indent == 8 and line.startswith("tests:"):
            val = line.split(":", 1)[1].strip()
            if val.startswith("["):
                for t in parse_inline_list(val):
                    cur_col["tests"].append({"type": t})
                in_tests = False
            else:
                in_tests = True
            in_rel = False
        elif cur_col is not None and in_tests and indent == 10 and line.startswith("- "):
            item = line[2:].strip()
            in_rel = False
            if ":" not in item:
                cur_col["tests"].append({"type": item})
            else:
                k, v = item.split(":", 1)
                k, v = k.strip(), v.strip()
                if k == "accepted_values" and v.startswith("["):
                    cur_col["tests"].append({"type": "accepted_values", "values": parse_inline_list(v)})
                elif k == "relationships":
                    cur_col["tests"].append({"type": "relationships", "to": "", "field": ""})
                    in_rel = True
        elif cur_col is not None and in_rel and indent == 14:
            k, v = line.split(":", 1)
            cur_col["tests"][-1][k.strip()] = v.strip()

    return models


def run_tests(db_path: Path) -> int:
    t0 = time.time()
    uri = f"file:{db_path}?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    results: list[dict] = []

    try:
        # 1. Declarative schema tests
        models = parse_schema_yml(SCHEMA_YML)
        for m in models:
            tbl = m["name"]
            pk = m["primary_key"]
            if len(pk) > 1:
                cols_csv = ", ".join(pk)
                sql = f"SELECT COUNT(*) FROM (SELECT {cols_csv} FROM {tbl} GROUP BY {cols_csv} HAVING COUNT(*) > 1)"
                fails = conn.execute(sql).fetchone()[0]
                results.append({"suite": "schema", "severity": "ERROR", "name": f"composite_unique({tbl}.{','.join(pk)})", "fails": fails, "status": "PASS" if fails == 0 else "FAIL"})

            for col in m["columns"]:
                cname = col["name"]
                for t in col["tests"]:
                    ttype = t["type"]
                    if ttype == "not_null":
                        sql = f"SELECT COUNT(*) FROM {tbl} WHERE {cname} IS NULL"
                        fails = conn.execute(sql).fetchone()[0]
                        tname = f"not_null({tbl}.{cname})"
                    elif ttype == "unique":
                        sql = f"SELECT COUNT(*) FROM (SELECT {cname} FROM {tbl} WHERE {cname} IS NOT NULL GROUP BY {cname} HAVING COUNT(*) > 1)"
                        fails = conn.execute(sql).fetchone()[0]
                        tname = f"unique({tbl}.{cname})"
                    elif ttype == "accepted_values":
                        allowed = [str(v) for v in t["values"]]
                        ph = ", ".join("?" for _ in allowed)
                        sql = f"SELECT COUNT(*) FROM {tbl} WHERE {cname} IS NOT NULL AND CAST({cname} AS TEXT) NOT IN ({ph})"
                        fails = conn.execute(sql, allowed).fetchone()[0]
                        tname = f"accepted_values({tbl}.{cname})"
                    elif ttype == "relationships":
                        to_tbl, to_col = t["to"], t["field"]
                        sql = f"""
                            SELECT COUNT(*)
                            FROM {tbl} src
                            LEFT JOIN {to_tbl} dst ON src.{cname} = dst.{to_col}
                            WHERE src.{cname} IS NOT NULL AND dst.{to_col} IS NULL
                        """
                        fails = conn.execute(sql).fetchone()[0]
                        tname = f"relationships({tbl}.{cname}->{to_tbl}.{to_col})"
                    else:
                        raise ValueError(f"Unknown test type: {ttype}")

                    results.append({
                        "suite": "schema",
                        "severity": "ERROR",
                        "name": tname,
                        "fails": fails,
                        "status": "PASS" if fails == 0 else "FAIL",
                    })

        # 2. Singular invariant tests (strict ERROR)
        for sql_path in sorted(SINGULAR_DIR.glob("assert_*.sql")):
            q = sql_path.read_text(encoding="utf-8")
            rows = conn.execute(q).fetchall()
            fails = len(rows)
            results.append({
                "suite": "singular_assert",
                "severity": "ERROR",
                "name": sql_path.stem,
                "fails": fails,
                "status": "PASS" if fails == 0 else "FAIL",
            })

        # 3. Singular observability warnings (WARN)
        for sql_path in sorted(SINGULAR_DIR.glob("warn_*.sql")):
            q = sql_path.read_text(encoding="utf-8")
            rows = conn.execute(q).fetchall()
            cnt = len(rows)
            results.append({
                "suite": "observability_warn",
                "severity": "WARN",
                "name": sql_path.stem,
                "fails": cnt,
                "status": "WARN" if cnt > 0 else "PASS",
            })
    finally:
        conn.close()

    elapsed = time.time() - t0
    errors = [r for r in results if r["severity"] == "ERROR"]
    passed = sum(1 for r in errors if r["status"] == "PASS")
    failed = sum(1 for r in errors if r["status"] == "FAIL")
    warns = [r for r in results if r["severity"] == "WARN"]

    print(f"=== DATA QUALITY TEST SUITE ({elapsed:.2f}s) ===")
    print(f"ERROR-severity tests: {passed}/{len(errors)} PASSED, {failed} FAILED | Observability checks: {len(warns)}")
    for r in results:
        tag = f"[{r['status']:4s}]"
        print(f"  {tag} {r['suite']:18s} | {r['name']:58s} | rows={r['fails']}")

    # Write Markdown report
    lines = [
        "# Data Quality & Observability Test Report (Milestone M1)",
        "",
        f"- **Generated (UTC):** `{datetime.now(timezone.utc).isoformat()}`",
        f"- **Warehouse DB:** `data/processed/tomato_ads.db` (read-only verification)",
        f"- **Runtime:** `{elapsed:.2f}s`",
        f"- **Error-Severity Tests:** **`{passed}/{len(errors)}` PASSED**, **`{failed}` FAILED**",
        f"- **Observability Warning Checks:** **`{len(warns)}`** (surfacing known planted production anomalies)",
        "",
        "## Test Results",
        "",
        "| Status | Suite | Test Name | Rows Flagged |",
        "|---|---|---|---:|",
    ]
    for r in results:
        lines.append(f"| **{r['status']}** | `{r['suite']}` | `{r['name']}` | `{r['fails']:,}` |")
    lines.append("")
    REPORT_MD.parent.mkdir(parents=True, exist_ok=True)
    REPORT_MD.write_text("\n".join(lines), encoding="utf-8")
    print(f"\nSaved Markdown report -> {REPORT_MD}")

    return 1 if failed > 0 else 0


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--db-path", type=Path, default=DEFAULT_DB)
    args = parser.parse_args()
    sys.exit(run_tests(args.db_path))


if __name__ == "__main__":
    main()
