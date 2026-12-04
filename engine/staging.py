"""
Bronze layer: staging table definitions and the generic CSV loader.

Each staging table is a 1:1 landing of one bronze CSV extract, plus four
run-metadata columns every staging table carries: env, run_id,
record_source, batch_load_dts. Nothing here is object-specific code --
STAGING_TABLES is the only thing you'd edit to add a new bronze source.
"""
import csv

STAGING_TABLES = {
    "stg_stores": ["store_code", "store_name", "city", "store_type"],
    "stg_sections": ["section_code", "store_code", "floor", "department", "section_name"],
    "stg_products": [
        "product_code", "category", "subcategory", "brand", "size", "color",
        "gender_segment", "season", "cost_price", "mrp", "selling_price",
    ],
    "stg_suppliers": ["supplier_code", "supplier_name", "city"],
    "stg_customers": ["customer_code", "customer_name", "customer_type", "city"],
    "stg_sales": [
        "invoice_no", "store_code", "sale_date", "channel", "payment_mode",
        "customer_code", "product_code", "section_code", "qty", "unit_price",
        "discount_pct", "line_amount",
    ],
    "stg_purchases": [
        "po_no", "store_code", "purchase_date", "supplier_code", "product_code",
        "section_code", "qty", "cost_price",
    ],
    "stg_inventory": [
        "as_of_date", "store_code", "product_code", "section_code",
        "qty_on_hand", "reorder_level",
    ],
}

RUN_META_COLS = ["env", "run_id", "record_source", "batch_load_dts"]


def staging_ddl(dialect: str = "sqlite") -> str:
    stmts = []
    for table, cols in STAGING_TABLES.items():
        all_cols = cols + RUN_META_COLS
        col_defs = ",\n".join(f"    {c} TEXT" for c in all_cols)
        stmts.append(f"CREATE TABLE IF NOT EXISTS {table} (\n{col_defs}\n);")
    return "\n\n".join(stmts)


def stage_csv(conn, table: str, csv_path: str, env: str, run_id: str,
              record_source: str, load_dts: str, replace_record_source: bool = True):
    """Load one bronze CSV into its staging table, scoped to this
    record_source (so re-staging one store's batch never disturbs another
    source's already-staged rows still needed by this run)."""
    cols = STAGING_TABLES[table]
    if replace_record_source:
        conn.execute(f"DELETE FROM {table} WHERE record_source = ?", (record_source,))
    with open(csv_path, newline="") as f:
        rows = list(csv.DictReader(f))
    placeholders = ", ".join("?" for _ in (cols + RUN_META_COLS))
    col_list = ", ".join(cols + RUN_META_COLS)
    conn.executemany(
        f"INSERT INTO {table} ({col_list}) VALUES ({placeholders})",
        [tuple(r[c] for c in cols) + (env, run_id, record_source, load_dts) for r in rows],
    )
