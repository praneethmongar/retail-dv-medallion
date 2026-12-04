"""Tests for the Gold layer views -- built on the same fixture database as
test_vault.py (pytest reuses the module-scoped fixture if run in the same
session; otherwise it rebuilds)."""
import os
import sys

import pytest

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(ROOT, "engine"))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, os.path.join(ROOT, "gold"))

from db import get_connection  # noqa: E402
from schema import create_all  # noqa: E402
from staging import stage_csv  # noqa: E402
from vault_loader import run_batch, utcnow  # noqa: E402
from run_pipeline import RUN_PLAN, BRONZE  # noqa: E402

GOLD_SQL = os.path.join(ROOT, "gold", "gold_views.sql")


@pytest.fixture(scope="module")
def conn():
    db_path = os.path.join(ROOT, "generated", "_test_gold_dv.db")
    if os.path.exists(db_path):
        os.remove(db_path)
    c = get_connection(db_path)
    specs = create_all(c)
    for env, run_id, record_source, files in RUN_PLAN:
        load_dts = utcnow()
        for table, relpath in files:
            stage_csv(c, table, os.path.join(BRONZE, relpath), env, run_id, record_source, load_dts)
        run_batch(c, specs, env, run_id, record_source)
    with open(GOLD_SQL) as f:
        c.executescript(f.read())
    c.commit()
    yield c
    c.close()


def test_dim_product_has_one_row_per_sku(conn):
    total = conn.execute("SELECT COUNT(*) FROM gold_dim_product").fetchone()[0]
    distinct = conn.execute("SELECT COUNT(DISTINCT product_code) FROM gold_dim_product").fetchone()[0]
    assert total == distinct == 60


def test_dim_product_reflects_revised_price_not_original(conn):
    # the 15 revised products must show their NEW selling price, not the
    # original master_batch1 price, proving "current state" resolution works
    product_code, price_after = conn.execute(
        "SELECT product_code, price_after FROM gold_price_change_impact ORDER BY product_code LIMIT 1"
    ).fetchone()
    row = conn.execute(
        "SELECT selling_price FROM gold_dim_product WHERE product_code = ?", (product_code,)
    ).fetchone()
    assert row[0] == price_after


def test_fact_sales_row_count_matches_satellite(conn):
    fact_count = conn.execute("SELECT COUNT(*) FROM gold_fact_sales").fetchone()[0]
    sat_count = conn.execute("SELECT COUNT(*) FROM sale_line_sat").fetchone()[0]
    assert fact_count == sat_count


def test_store_monthly_revenue_is_positive_for_all_stores_and_months(conn):
    rows = conn.execute("SELECT store_code, sale_month, revenue FROM gold_store_monthly_performance").fetchall()
    assert len(rows) == 6  # 3 stores x 2 months
    assert all(r[2] > 0 for r in rows)


def test_october_festive_boost_visible_in_every_store(conn):
    # the festive-season generator boost should make Oct revenue higher
    # than Nov for every store
    rows = {
        (r[0], r[1]): r[2]
        for r in conn.execute("SELECT store_code, sale_month, revenue FROM gold_store_monthly_performance")
    }
    for store in ("BLP", "ICH", "MCL"):
        assert rows[(store, "2026-10")] > rows[(store, "2026-11")]


def test_ichoda_floor_performance_covers_both_floors(conn):
    floors = {r[0] for r in conn.execute("SELECT DISTINCT floor FROM gold_ichoda_floor_performance")}
    assert floors == {"ground", "first"}


def test_price_increase_correlates_with_volume_drop_on_average(conn):
    rows = conn.execute("SELECT pct_volume_change FROM gold_price_change_impact WHERE pct_volume_change IS NOT NULL").fetchall()
    assert len(rows) == 15
    avg_change = sum(r[0] for r in rows) / len(rows)
    assert avg_change < 0  # directionally, a price rise should on average reduce volume in this synthetic data


def test_stockout_risk_only_lists_items_at_or_below_reorder_level(conn):
    rows = conn.execute("SELECT qty_on_hand, reorder_level FROM gold_stockout_risk").fetchall()
    assert len(rows) > 0
    assert all(r[0] <= r[1] for r in rows)


def test_channel_mix_sums_to_store_total(conn):
    channel_totals = conn.execute(
        "SELECT store_code, SUM(revenue) FROM gold_channel_mix_by_store GROUP BY store_code"
    ).fetchall()
    store_totals = dict(conn.execute(
        "SELECT store_code, SUM(revenue) FROM gold_store_monthly_performance GROUP BY store_code"
    ).fetchall())
    for store_code, total in channel_totals:
        assert round(total, 1) == round(store_totals[store_code], 1)
