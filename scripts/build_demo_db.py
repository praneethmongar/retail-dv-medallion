#!/usr/bin/env python3
"""
Builds demo/gold_demo.db: a small, read-only SQLite file containing the Gold
views as plain tables. The portfolio's live demo loads this file in the
browser (sql.js), so visitors can run SQL with nothing to install.

Run after the pipeline and Gold build:  python scripts/build_demo_db.py
"""
import os
import sqlite3

ROOT = os.path.join(os.path.dirname(__file__), "..")
SRC = os.path.join(ROOT, "generated", "retail_dv.db")
OUT = os.path.join(ROOT, "demo", "gold_demo.db")

TABLES = [
    "gold_store_monthly_performance", "gold_ichoda_floor_performance",
    "gold_channel_mix_by_store", "gold_price_change_impact",
    "gold_product_month_trend", "gold_stockout_risk",
    "gold_daily_sales_by_store_category", "gold_inventory_latest",
    "gold_dim_product",
]


def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    if os.path.exists(OUT):
        os.remove(OUT)
    src = sqlite3.connect(SRC)
    out = sqlite3.connect(OUT)
    for t in TABLES:
        cur = src.execute(f"SELECT * FROM {t}")
        cols = [d[0] for d in cur.description]
        out.execute(f"CREATE TABLE {t} ({', '.join(cols)})")
        out.executemany(f"INSERT INTO {t} VALUES ({', '.join('?' for _ in cols)})", cur.fetchall())
    out.commit()
    out.execute("VACUUM")
    out.close()
    print(f"wrote {OUT} ({os.path.getsize(OUT) // 1024} KB, {len(TABLES)} tables)")


if __name__ == "__main__":
    main()
