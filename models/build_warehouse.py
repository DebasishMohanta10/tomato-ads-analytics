#!/usr/bin/env python3
"""Zero-dependency SQLite warehouse builder for Tomato Ads Analytics (Milestone M1).

Loads raw CSVs from data/raw/ into raw_* tables, executes dbt-style staging and mart SQL
models in dependency order, creates analytical indexes, and prints build reconciliation stats.
"""

from __future__ import annotations

import argparse
import csv
import os
import sqlite3
import time
from datetime import date
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_RAW_DIR = REPO_ROOT / "data" / "raw"
DEFAULT_DB_PATH = REPO_ROOT / "data" / "processed" / "tomato_ads.db"

RAW_TABLES = [
    ("raw_restaurants", "restaurants.csv"),
    ("raw_campaigns", "campaigns.csv"),
    ("raw_calendar", "calendar.csv"),
    ("raw_sessions", "sessions.csv"),
    ("raw_orders", "orders.csv"),
    ("raw_ad_clicks", "ad_clicks.csv"),
    ("raw_ad_impressions", "ad_impressions.csv"),
]

STAGING_MODELS = [
    "stg_restaurants.sql",
    "stg_campaigns.sql",
    "stg_calendar.sql",
    "stg_sessions.sql",
    "stg_orders.sql",
    "stg_ad_clicks.sql",
    "stg_ad_impressions.sql",
]

MART_MODELS_PRE_BRIDGE = [
    "dim_restaurant.sql",
    "dim_campaign.sql",
    "dim_date_city.sql",
    "fct_orders.sql",
    "fct_ad_clicks.sql",
    "fct_campaign_daily.sql",
    "fct_sessions.sql",
]

MART_MODELS_POST_BRIDGE = [
    "bridge_click_attribution.sql",
    "mart_restaurant_weekly.sql",
]


def load_csv_table(conn: sqlite3.Connection, table_name: str, csv_path: Path) -> int:
    with csv_path.open("r", newline="", encoding="utf-8") as fh:
        reader = csv.reader(fh)
        header = next(reader)
        cols_ddl = ", ".join(f'"{c.strip()}" TEXT' for c in header)
        placeholders = ", ".join("?" for _ in header)
        conn.execute(f'DROP TABLE IF EXISTS "{table_name}"')
        conn.execute(f'CREATE TABLE "{table_name}" ({cols_ddl})')
        batch = []
        total = 0
        for row in reader:
            batch.append(row)
            if len(batch) >= 25000:
                conn.executemany(f'INSERT INTO "{table_name}" VALUES ({placeholders})', batch)
                total += len(batch)
                batch.clear()
        if batch:
            conn.executemany(f'INSERT INTO "{table_name}" VALUES ({placeholders})', batch)
            total += len(batch)
    return total


def run_sql_file(conn: sqlite3.Connection, sql_path: Path) -> None:
    sql_text = sql_path.read_text(encoding="utf-8")
    conn.executescript(sql_text)


def verify_iso_week_identity() -> None:
    start = date(2026, 4, 6)
    for offset in range(182):
        d = date.fromordinal(start.toordinal() + offset)
        ds_wk = offset // 7 + 1
        assert d.isocalendar()[1] == ds_wk + 14, f"ISO week mismatch on {d}"


def build_warehouse(raw_dir: Path, db_path: Path, compact: bool = False) -> None:
    t0 = time.time()
    verify_iso_week_identity()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA journal_mode = OFF")
    conn.execute("PRAGMA synchronous = OFF")
    conn.execute("PRAGMA temp_store = MEMORY")
    conn.execute("PRAGMA cache_size = -32000" if compact else "PRAGMA cache_size = -128000")

    try:
        print(f"=== Loading raw CSVs from {raw_dir} -> {db_path} ===")
        for table_name, filename in RAW_TABLES:
            csv_path = raw_dir / filename
            if not csv_path.exists():
                raise FileNotFoundError(f"Missing required CSV: {csv_path}")
            ts = time.time()
            n_rows = load_csv_table(conn, table_name, csv_path)
            conn.commit()
            print(f"  [RAW]     {table_name:22s}: {n_rows:>9,} rows ({time.time() - ts:.2f}s)")

        print("\n=== Running staging models ===")
        for sql_file in STAGING_MODELS:
            ts = time.time()
            p = REPO_ROOT / "models" / "staging" / sql_file
            run_sql_file(conn, p)
            tbl = p.stem
            n = conn.execute(f'SELECT COUNT(*) FROM "{tbl}"').fetchone()[0]
            print(f"  [STAGING] {tbl:22s}: {n:>9,} rows ({time.time() - ts:.2f}s)")

        print("\n=== Running core mart models ===")
        for sql_file in MART_MODELS_PRE_BRIDGE:
            ts = time.time()
            p = REPO_ROOT / "models" / "marts" / sql_file
            run_sql_file(conn, p)
            tbl = p.stem
            n = conn.execute(f'SELECT COUNT(*) FROM "{tbl}"').fetchone()[0]
            print(f"  [MART]    {tbl:22s}: {n:>9,} rows ({time.time() - ts:.2f}s)")

        print("\n=== Indexing fact tables for fast attribution & BI queries ===")
        ts = time.time()
        indexes = [
            "CREATE UNIQUE INDEX idx_dim_restaurant_pk ON dim_restaurant(restaurant_id)",
            "CREATE UNIQUE INDEX idx_dim_campaign_pk ON dim_campaign(campaign_id)",
            "CREATE UNIQUE INDEX idx_dim_date_city_pk ON dim_date_city(date, city)",
            "CREATE UNIQUE INDEX idx_fct_orders_pk ON fct_orders(order_id)",
            "CREATE INDEX idx_fct_orders_attr ON fct_orders(customer_id, restaurant_id, order_epoch) WHERE customer_id IS NOT NULL",
            "CREATE INDEX idx_fct_orders_city_week ON fct_orders(city, dataset_week, status)",
            "CREATE INDEX idx_fct_orders_rest_week ON fct_orders(restaurant_id, dataset_week, status)",
            "CREATE INDEX idx_fct_orders_kol_diag ON fct_orders(city, order_date, platform, app_version, payment_method, status)",
            "CREATE UNIQUE INDEX idx_fct_clicks_pk ON fct_ad_clicks(click_id)",
            "CREATE INDEX idx_fct_clicks_rest_date ON fct_ad_clicks(restaurant_id, click_date)",
            "CREATE UNIQUE INDEX idx_fct_campaign_daily_pk ON fct_campaign_daily(campaign_id, date)",
            "CREATE INDEX idx_fct_campaign_daily_city_date ON fct_campaign_daily(city, date)",
            "CREATE UNIQUE INDEX idx_fct_sessions_pk ON fct_sessions(city, date, platform, app_version)",
        ]
        for ddl in indexes:
            conn.execute(ddl)
        conn.commit()
        print(f"  Created {len(indexes)} pre-bridge indexes ({time.time() - ts:.2f}s)")

        print("\n=== Building attribution bridge & balanced weekly panel ===")
        for sql_file in MART_MODELS_POST_BRIDGE:
            ts = time.time()
            p = REPO_ROOT / "models" / "marts" / sql_file
            run_sql_file(conn, p)
            tbl = p.stem
            n = conn.execute(f'SELECT COUNT(*) FROM "{tbl}"').fetchone()[0]
            print(f"  [MART]    {tbl:22s}: {n:>9,} rows ({time.time() - ts:.2f}s)")

        post_indexes = [
            "CREATE UNIQUE INDEX idx_bridge_pk ON bridge_click_attribution(click_id, order_id)",
            "CREATE INDEX idx_bridge_lt24 ON bridge_click_attribution(is_last_touch_24h, is_delivered)",
            "CREATE INDEX idx_bridge_order ON bridge_click_attribution(order_id)",
            "CREATE UNIQUE INDEX idx_mart_weekly_pk ON mart_restaurant_weekly(restaurant_id, dataset_week)",
            "CREATE INDEX idx_mart_weekly_wave ON mart_restaurant_weekly(rollout_wave, ever_ran_boost, dataset_week)",
        ]
        for ddl in post_indexes:
            conn.execute(ddl)
        conn.execute("ANALYZE")
        conn.commit()

        if compact:
            print("\n=== Compact mode: dropping raw_* and stg_* tables & vacuuming ===")
            for table_name, _ in RAW_TABLES:
                conn.execute(f'DROP TABLE IF EXISTS "{table_name}"')
            for sql_file in STAGING_MODELS:
                conn.execute(f'DROP TABLE IF EXISTS "{Path(sql_file).stem}"')
            conn.commit()
            conn.execute("VACUUM")
        size_mb = db_path.stat().st_size / (1024 * 1024)
        print(f"\nBUILD COMPLETE in {time.time() - t0:.2f}s | DB size: {size_mb:.1f} MB (compact={compact})")
    finally:
        conn.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Build Tomato Ads SQLite analytical warehouse.")
    parser.add_argument("--raw-dir", type=Path, default=DEFAULT_RAW_DIR)
    parser.add_argument("--db-path", type=Path, default=DEFAULT_DB_PATH)
    parser.add_argument("--compact", action="store_true", help="Drop raw_* and stg_* tables and VACUUM for smaller cloud container images.")
    args = parser.parse_args()
    build_warehouse(args.raw_dir, args.db_path, compact=args.compact)


if __name__ == "__main__":
    main()
