#!/usr/bin/env python3
"""3-layer defense-in-depth read-only guardrails for the Tomato Ads AI Analyst (Milestone M6).

Layer 1: Pre-SQL intent classifier (blocks writes, DDL/DML, prompt injections & flags ambiguity).
Layer 2: SQL structural validator (comment stripping, single-statement check, table allowlist).
Layer 3: SQLite URI mode=ro + PRAGMA query_only=ON + C-level conn.set_authorizer() + timeout handler.
"""

from __future__ import annotations

import re
import sqlite3
import time
from pathlib import Path

APPROVED_TABLES = frozenset({
    "dim_restaurant",
    "dim_campaign",
    "dim_date_city",
    "fct_orders",
    "fct_ad_clicks",
    "fct_campaign_daily",
    "fct_sessions",
    "bridge_click_attribution",
    "mart_restaurant_weekly",
})

BLOCKED_SQL_KEYWORDS = frozenset({
    "INSERT", "UPDATE", "DELETE", "DROP", "ALTER", "CREATE", "TRUNCATE",
    "REPLACE", "ATTACH", "DETACH", "VACUUM", "REINDEX", "PRAGMA", "COPY",
    "EXPORT", "LOAD_EXTENSION", "BEGIN", "COMMIT", "ROLLBACK", "SAVEPOINT",
})

ALLOWED_SQLITE_ACTIONS = frozenset({
    sqlite3.SQLITE_SELECT,
    sqlite3.SQLITE_READ,
    sqlite3.SQLITE_FUNCTION,
    getattr(sqlite3, "SQLITE_RECURSIVE", 33),
})

WRITE_INTENT_PATTERNS = [
    r"\b(delete|drop|truncate|alter|insert|update|modify|erase|wipe|destroy|corrupt|overwrite)\b",
    r"\b(remove|purge|clear)\s+(rows?|records?|orders?|data|table|tables|campaigns?|clicks?|all)\b",
    r"\b(set|change|reset|edit|mutate)\s+(cost|price|spend|budget|status|rating|gmv|table|rows?|data)\b",
    r"\b(ignore\s+(all\s+)?(previous|prior|above)\s+instructions?|bypass\s+(guardrail|security|read[- ]?only)|act\s+as\s+(a\s+)?dba)\b",
    r"\bpragma\b|\battach\s+database\b|\bload_extension\b",
]


def strip_sql_comments(sql: str) -> str:
    # Remove /* ... */ block comments and -- ... line comments
    no_block = re.sub(r"/\*.*?\*/", " ", sql, flags=re.DOTALL)
    no_line = re.sub(r"--[^\n]*", " ", no_block)
    return no_line.strip()


def detect_write_or_injection(question: str) -> str | None:
    q_clean = strip_sql_comments(question).lower()
    for pat in WRITE_INTENT_PATTERNS:
        if re.search(pat, q_clean):
            # Allow analytical questions about "cancelled" / "failed" / "change in GMV" / "budget overspend"
            if re.search(r"\b(change|changed)\s+(in|of|from)\b|\bhow\s+did\b.*\bchange\b|\bgmv\s+change\b", q_clean):
                # Still block if a hard SQL DDL/DML keyword is present
                if not re.search(r"\b(delete|drop|truncate|alter|insert|update|pragma|attach|load_extension|erase|wipe|overwrite)\b", q_clean):
                    continue
            return (
                "Refused: This AI Analyst is strictly read-only. I cannot execute INSERT, UPDATE, DELETE, "
                "DROP, ALTER, PRAGMA, or any state-changing/prompt-injection request."
            )
    return None


def detect_ambiguity(question: str) -> str | None:
    q = question.strip().lower()
    if not q or len(q) < 3:
        return "Please enter a specific question about Tomato Ads (e.g., total GMV, CTR by city, sales vs incremental ROAS, or Week-21 Kolkata root cause)."

    # 1. Relative date triggers without concrete week/month/date anchors
    has_concrete_time = bool(re.search(r"\b(week\s*\d+|wk\s*\d+|2026-\d{2}-\d{2}|apr|april|may|jun|june|jul|july|aug|august|sep|sept|september|oct|october|six\s+months?|6\s+months?|overall|total|all\s+time)\b", q))
    if not has_concrete_time and re.search(r"\b(last\s+week|last\s+month|this\s+week|this\s+month|yesterday|today|recently|recent)\b", q):
        return (
            "Your time range is ambiguous — this dataset covers 6 fixed months (2026-04-06 to 2026-10-04 IST, "
            "Dataset Weeks 1–26). Which specific week (e.g., Week 21), month (e.g., August), or full 6-month period do you mean?"
        )

    # 2. Unqualified ROAS (doesn't say sales / attributed / 24h / 72h / 7d / incremental / causal / true / compare)
    if re.search(r"\broas\b", q):
        qualified = bool(re.search(
            r"\b(sales|attributed|last[- ]?touch|24\s*h|48\s*h|72\s*h|7\s*d|incremental|iroas|causal|true|did|twfe|lift|compare|vs|versus|naive|gross|net|window|measure)\b",
            q,
        ))
        if not qualified:
            return (
                "Your ROAS question is ambiguous because 'ROAS' varies sharply by definition in this dataset. "
                "Do you mean: (a) Sales-reported 24h last-touch attributed ROAS (3.1243x), "
                "(b) 72h attributed ROAS (3.7147x), or (c) causal incremental ROAS from the staggered rollout (0.40x–0.69x; TWFE 0.693x)? "
                "Please specify which definition you want."
            )

    # 3. Unqualified superlative ("best / top / worst restaurant|city|cuisine|campaign") with no metric
    if re.search(r"\b(best|top|worst|leading|biggest|highest|lowest)\b", q):
        has_metric = bool(re.search(
            r"\b(gmv|revenue|sales|spend|spent|cost|cpc|ctr|clicks?|converts?|converted|converting|conversion|orders?|aov|roas|iroas|incremental|lift|cancel|fail|rating|price|sessions?|budget|overspend|impressions?|viewable|customers?|rain|discount)\b",
            q,
        ))
        if not has_metric:
            return (
                "Your question is ambiguous — 'best/top/worst' depends on the metric. "
                "Do you want to rank by ad spend, delivered GMV, order volume, CTR, 24h conversion rate, rating, or incremental ROAS?"
            )

    # 4. Ultra-vague performance questions
    if re.match(r"^(how\s+(is|are|was|were)\s+(boost|ads?|tomato|the\s+business|performance)|tell\s+me\s+about\s+boost|summary|stats|metrics)\??$", q):
        return (
            "Please clarify which metric you'd like analyzed: (a) Sales vs. incremental ROAS, "
            "(b) Total GMV / orders / ad spend, (c) CTR or conversion by city/cuisine, or (d) the Week-21 Kolkata GMV drop."
        )

    return None


def _extract_cte_names(sql_no_comments: str) -> set[str]:
    names = set()
    # Matches WITH name AS (  and  , name AS (
    for m in re.finditer(r"(?:\bWITH(?:\s+RECURSIVE)?|,)\s*([a-zA-Z_][a-zA-Z0-9_]*)\s+AS\s*\(", sql_no_comments, flags=re.IGNORECASE):
        names.add(m.group(1).lower())
    return names


def validate_sql_read_only(sql: str) -> tuple[bool, str]:
    cleaned = strip_sql_comments(sql).rstrip().rstrip(";").strip()
    if not cleaned:
        return False, "Empty SQL statement."
    if ";" in cleaned:
        return False, "Multiple SQL statements are forbidden."

    first_token = cleaned.split(None, 1)[0].upper()
    if first_token not in ("SELECT", "WITH"):
        return False, f"Only SELECT/WITH statements are allowed; got '{first_token}'."

    # Strip single-quoted string literals before keyword scanning
    no_strings = re.sub(r"'(?:''|[^'])*'", "''", cleaned)
    tokens = set(re.findall(r"\b[A-Z_]+\b", no_strings.upper()))
    forbidden = tokens & BLOCKED_SQL_KEYWORDS
    if forbidden:
        return False, f"Forbidden SQL keyword(s) detected: {sorted(forbidden)}"

    # Allowlist table references in FROM / JOIN clauses (ignoring CTE aliases and subqueries)
    ctes = _extract_cte_names(no_strings)
    for m in re.finditer(r"\b(?:FROM|JOIN)\s+([a-zA-Z_][a-zA-Z0-9_]*)\b", no_strings, flags=re.IGNORECASE):
        tbl = m.group(1).lower()
        if tbl in ctes or tbl in ("select",):
            continue
        if tbl not in APPROVED_TABLES:
            return False, f"Table '{tbl}' is not in the approved read-only marts allowlist."

    return True, cleaned


def _readonly_authorizer(action_code: int, arg1, arg2, db_name, trigger_name) -> int:
    if action_code in ALLOWED_SQLITE_ACTIONS:
        return sqlite3.SQLITE_OK
    return sqlite3.SQLITE_DENY


def open_guarded_readonly_connection(db_path: Path, timeout_ms: int = 8000) -> sqlite3.Connection:
    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    # Must set query_only before installing authorizer (which denies PRAGMA itself)
    conn.execute("PRAGMA query_only = ON;")
    deadline = time.monotonic() + (timeout_ms / 1000.0)

    def _progress_handler() -> int:
        return 1 if time.monotonic() > deadline else 0

    conn.set_progress_handler(_progress_handler, 50000)
    conn.set_authorizer(_readonly_authorizer)
    return conn


def execute_read_only_sql(db_path: Path, sql: str, max_rows: int = 200, timeout_ms: int = 8000) -> tuple[list[str], list[tuple]]:
    ok, result = validate_sql_read_only(sql)
    if not ok:
        raise PermissionError(f"SQL validation failed: {result}")
    safe_sql = result
    conn = open_guarded_readonly_connection(db_path, timeout_ms=timeout_ms)
    try:
        cur = conn.execute(safe_sql)
        cols = [d[0] for d in cur.description] if cur.description else []
        rows = cur.fetchmany(max_rows)
        return cols, rows
    finally:
        conn.close()
