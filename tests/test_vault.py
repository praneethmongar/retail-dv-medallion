"""
Behavioral + data-quality tests for the Silver raw vault.

Builds a fresh temp database, runs the full 8-run pipeline (MASTER x2,
BLP/ICH/MCL POS x2 months each), and asserts on hub/link/satellite
integrity and history behavior.
"""
import os
import sys

import pytest

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(ROOT, "engine"))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

from db import get_connection  # noqa: E402
from schema import create_all  # noqa: E402
from staging import stage_csv  # noqa: E402
from vault_loader import run_batch, utcnow  # noqa: E402
from run_pipeline import RUN_PLAN, BRONZE  # noqa: E402


@pytest.fixture(scope="module")
def conn():
    db_path = os.path.join(ROOT, "generated", "_test_retail_dv.db")
    if os.path.exists(db_path):
        os.remove(db_path)
    c = get_connection(db_path)
    specs = create_all(c)
    for env, run_id, record_source, files in RUN_PLAN:
        load_dts = utcnow()
        for table, relpath in files:
            stage_csv(c, table, os.path.join(BRONZE, relpath), env, run_id, record_source, load_dts)
        run_batch(c, specs, env, run_id, record_source)
    yield c
    c.close()


def test_hub_counts(conn):
    assert conn.execute("SELECT COUNT(*) FROM store_hub").fetchone()[0] == 3
    assert conn.execute("SELECT COUNT(*) FROM section_hub").fetchone()[0] == 10
    assert conn.execute("SELECT COUNT(*) FROM product_hub").fetchone()[0] == 60
    assert conn.execute("SELECT COUNT(*) FROM supplier_hub").fetchone()[0] == 5
    assert conn.execute("SELECT COUNT(*) FROM customer_hub").fetchone()[0] == 6


def test_sale_hub_matches_distinct_invoices_across_all_bronze_files(conn):
    # stg_sales is a transient staging table -- re-staging November's batch
    # for a store deletes that store's October rows (same record_source),
    # so the correct invariant is against the bronze CSVs on disk (every
    # invoice ever loaded), not against whatever happens to be staged now.
    import csv
    invoices = set()
    for _, _, _, files in RUN_PLAN:
        for table, relpath in files:
            if table != "stg_sales":
                continue
            with open(os.path.join(BRONZE, relpath), newline="") as f:
                invoices.update(r["invoice_no"] for r in csv.DictReader(f))
    hub_count = conn.execute("SELECT COUNT(*) FROM sale_hub").fetchone()[0]
    assert hub_count == len(invoices)


def test_product_price_history_captures_revision(conn):
    # 15 products were revised in master_batch2 -> 60 + 15 = 75 price rows
    assert conn.execute("SELECT COUNT(*) FROM product_price_sat").fetchone()[0] == 75
    revised = conn.execute(
        "SELECT product_hub_key, COUNT(*) c FROM product_price_sat GROUP BY product_hub_key HAVING c > 1"
    ).fetchall()
    assert len(revised) == 15


def test_product_attributes_unchanged_across_batches(conn):
    # attributes weren't touched by master_batch2 -> exactly one row per product
    rows = conn.execute(
        "SELECT product_hub_key, COUNT(*) c FROM product_attribute_sat GROUP BY product_hub_key HAVING c > 1"
    ).fetchall()
    assert rows == []


def test_no_duplicate_satellite_history_rows(conn):
    for table, key_col in [
        ("sale_line_sat", "sale_line_link_key"),
        ("sale_header_sat", "sale_hub_key"),
        ("inventory_stock_sat", "stock_link_key"),
        ("purchase_line_sat", "purchase_line_link_key"),
    ]:
        total = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        distinct = conn.execute(
            f"SELECT COUNT(DISTINCT {key_col} || '~' || load_dts || '~' || record_source) FROM {table}"
        ).fetchone()[0]
        assert total == distinct, f"{table} has colliding (key, load_dts, record_source) rows"


def test_links_resolve_to_hub_rows(conn):
    checks = [
        ("sale_line_link", "sale_hub_key", "sale_hub"),
        ("sale_line_link", "product_hub_key", "product_hub"),
        ("sale_line_link", "section_hub_key", "section_hub"),
        ("sale_line_link", "customer_hub_key", "customer_hub"),
        ("purchase_line_link", "purchase_hub_key", "purchase_hub"),
        ("purchase_line_link", "supplier_hub_key", "supplier_hub"),
        ("stock_link", "product_hub_key", "product_hub"),
        ("section_store_link", "store_hub_key", "store_hub"),
    ]
    for link, fk_col, hub in checks:
        orphaned = conn.execute(
            f"SELECT COUNT(*) FROM {link} l WHERE NOT EXISTS (SELECT 1 FROM {hub} h WHERE h.{fk_col} = l.{fk_col})"
        ).fetchone()[0]
        assert orphaned == 0, f"{link}.{fk_col} has rows with no matching {hub}"


def test_idempotent_rerun_of_most_recent_batch(conn):
    # Re-running the most recently loaded batch is the realistic retry
    # scenario idempotency protects against. (Re-running an *older* batch
    # out of chronological order, after newer data already landed, is a
    # true historical-backfill scenario with different semantics -- see
    # the load_dts_field note in engine/sql_generator.py -- so this test
    # deliberately re-runs RUN_PLAN[-1], the last/most-recent run.)
    before = {
        t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
        for t in ("sale_line_sat", "sale_header_sat", "inventory_stock_sat", "purchase_line_sat")
    }
    env, run_id, record_source, files = RUN_PLAN[-1]  # MCL_POS Nov
    load_dts = utcnow()
    for table, relpath in files:
        stage_csv(conn, table, os.path.join(BRONZE, relpath), env, "99999", record_source, load_dts)
    from sql_generator import load_specs
    run_batch(conn, load_specs(), env, "99999", record_source)
    after = {
        t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
        for t in before
    }
    assert before == after
