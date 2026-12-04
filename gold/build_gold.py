#!/usr/bin/env python3
"""Applies gold/gold_views.sql against the Silver database. Safe to re-run
any time -- every view is DROP VIEW IF EXISTS + CREATE VIEW."""
import os
import sys

ENGINE_DIR = os.path.join(os.path.dirname(__file__), "..", "engine")
sys.path.insert(0, ENGINE_DIR)
from db import get_connection  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")
DB_PATH = os.path.join(ROOT, "generated", "retail_dv.db")
VIEWS_SQL = os.path.join(os.path.dirname(__file__), "gold_views.sql")


def main():
    conn = get_connection(DB_PATH)
    with open(VIEWS_SQL) as f:
        conn.executescript(f.read())
    conn.commit()
    print("Gold views created/refreshed against", DB_PATH)


if __name__ == "__main__":
    main()
