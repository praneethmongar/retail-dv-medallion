#!/usr/bin/env python3
"""
Bronze -> Silver (raw Data Vault) orchestrator.

Each call to stage_and_load() below is one "stored-procedure run":
stage one source's bronze CSVs into their staging tables, then load
every hub/link/satellite from whatever is currently staged -- exactly
the env + run_id + record_source pattern used throughout this project.

Run everything in order with:

    python scripts/run_pipeline.py --reset --all
"""
import argparse
import os
import sys

ENGINE_DIR = os.path.join(os.path.dirname(__file__), "..", "engine")
sys.path.insert(0, ENGINE_DIR)

from db import get_connection  # noqa: E402
from schema import create_all  # noqa: E402
from staging import stage_csv  # noqa: E402
from vault_loader import run_batch, utcnow  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")
DB_PATH = os.path.join(ROOT, "generated", "retail_dv.db")
BRONZE = os.path.join(ROOT, "data", "bronze")

# (env, run_id, record_source, [(staging_table, csv_path), ...])
RUN_PLAN = [
    ("prod", "00001", "MASTER", [
        ("stg_stores", "master_batch1/stores.csv"),
        ("stg_sections", "master_batch1/sections.csv"),
        ("stg_suppliers", "master_batch1/suppliers.csv"),
        ("stg_customers", "master_batch1/customers.csv"),
        ("stg_products", "master_batch1/products.csv"),
    ]),
    ("prod", "00002", "BLP_POS", [
        ("stg_sales", "blp/sales_oct.csv"),
        ("stg_purchases", "blp/purchases_oct.csv"),
        ("stg_inventory", "blp/inventory_oct.csv"),
    ]),
    ("prod", "00003", "ICH_POS", [
        ("stg_sales", "ich/sales_oct.csv"),
        ("stg_purchases", "ich/purchases_oct.csv"),
        ("stg_inventory", "ich/inventory_oct.csv"),
    ]),
    ("prod", "00004", "MCL_POS", [
        ("stg_sales", "mcl/sales_oct.csv"),
        ("stg_purchases", "mcl/purchases_oct.csv"),
        ("stg_inventory", "mcl/inventory_oct.csv"),
    ]),
    ("prod", "00005", "MASTER", [
        ("stg_stores", "master_batch2/stores.csv"),
        ("stg_sections", "master_batch2/sections.csv"),
        ("stg_suppliers", "master_batch2/suppliers.csv"),
        ("stg_customers", "master_batch2/customers.csv"),
        ("stg_products", "master_batch2/products.csv"),
    ]),
    ("prod", "00006", "BLP_POS", [
        ("stg_sales", "blp/sales_nov.csv"),
        ("stg_purchases", "blp/purchases_nov.csv"),
        ("stg_inventory", "blp/inventory_nov.csv"),
    ]),
    ("prod", "00007", "ICH_POS", [
        ("stg_sales", "ich/sales_nov.csv"),
        ("stg_purchases", "ich/purchases_nov.csv"),
        ("stg_inventory", "ich/inventory_nov.csv"),
    ]),
    ("prod", "00008", "MCL_POS", [
        ("stg_sales", "mcl/sales_nov.csv"),
        ("stg_purchases", "mcl/purchases_nov.csv"),
        ("stg_inventory", "mcl/inventory_nov.csv"),
    ]),
]


def stage_and_load(conn, specs, env, run_id, record_source, files):
    load_dts = utcnow()
    for table, relpath in files:
        path = os.path.join(BRONZE, relpath)
        stage_csv(conn, table, path, env, run_id, record_source, load_dts)
    return run_batch(conn, specs, env, run_id, record_source)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--reset", action="store_true")
    p.add_argument("--all", action="store_true")
    args = p.parse_args()

    if args.reset and os.path.exists(DB_PATH):
        os.remove(DB_PATH)
        print(f"removed {DB_PATH}")
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

    conn = get_connection(DB_PATH)
    specs = create_all(conn)

    if args.all:
        for env, run_id, record_source, files in RUN_PLAN:
            result = stage_and_load(conn, specs, env, run_id, record_source, files)
            print(f"[{env}/{run_id}] {record_source}: "
                  f"{ {k: v for k, v in result['row_counts'].items() if 'sat' in k or 'hub' in k} }")
        print("\nDone. Database at:", DB_PATH)
    else:
        print("Pass --all (with --reset for a clean run) to execute the full demo pipeline.")


if __name__ == "__main__":
    main()
