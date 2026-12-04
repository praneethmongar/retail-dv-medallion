"""
sql_generator.py -- metadata-driven Data Vault 2.0 SQL engine (v2, generic).

Every hub/link/satellite load statement is *derived from the YAML spec at
run time* -- there is exactly one function per vault_type (hub/link/sat),
not one hand-written SQL block per object. With 21 objects in this
project's model, that is the difference between a maintainable engine and
21 near-duplicate blocks of SQL.

This module also avoids a classic bug of hand-written per-object SQL: every staging-table column reference
inside a correlated NOT EXISTS subquery is qualified with the staging
alias (s.) -- never left bare -- because several vault tables share column
names with their staging source (e.g. both product_hub and stg_products
have a product_code column), and an unqualified reference silently
resolves to the wrong table.
"""
from __future__ import annotations

import glob
import hashlib
import os
import yaml

SPEC_DIR = os.path.join(os.path.dirname(__file__), "..", "mapping", "specs")

TYPE_MAP = {
    "sqlite": {
        "hashkey": "TEXT", "string": "TEXT", "decimal": "NUMERIC",
        "integer": "INTEGER", "timestamp": "TEXT",
    },
    "snowflake": {
        "hashkey": "VARCHAR(32)", "string": "VARCHAR", "decimal": "NUMBER(18,2)",
        "integer": "NUMBER(38,0)", "timestamp": "TIMESTAMP_NTZ",
    },
}


def load_specs() -> dict:
    specs = {}
    for path in sorted(glob.glob(os.path.join(SPEC_DIR, "*.yaml"))):
        with open(path) as f:
            spec = yaml.safe_load(f)
        specs[spec["object"]] = spec
    return specs


def hash_expr(dialect: str, expr: str) -> str:
    if dialect == "sqlite":
        return f"dv_hash({expr})"
    if dialect == "snowflake":
        return f"MD5({expr})"
    raise ValueError(dialect)


def md5_of(value: str) -> str:
    return hashlib.md5(value.encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------
# Recursive key-expression builder: works for a hub OR a link, so a
# satellite can hang off either without special-casing.
# ---------------------------------------------------------------------------

def hub_key_expr(hub_spec: dict, field: str, dialect: str, alias: str = "s") -> str:
    return hash_expr(dialect, f"UPPER(TRIM({alias}.{field}))")


def link_key_expr(link_spec: dict, specs: dict, dialect: str, alias: str = "s") -> str:
    parts = [hash_expr(dialect, f"UPPER(TRIM({alias}.{ref['field']}))") for ref in link_spec["hub_refs"]]
    return hash_expr(dialect, " || '~' || ".join(parts))


def parent_key_expr(sat_spec: dict, specs: dict, dialect: str, alias: str = "s") -> str:
    """The hashkey expression for a satellite's parent (hub or link),
    computed from the satellite's own staging row."""
    parent_name = sat_spec["parent"]
    parent_spec = specs[parent_name]
    if sat_spec["parent_type"] == "hub":
        return hub_key_expr(parent_spec, sat_spec["parent_key_field"], dialect, alias)
    return link_key_expr(parent_spec, specs, dialect, alias)


# ---------------------------------------------------------------------------
# DDL
# ---------------------------------------------------------------------------

def generate_ddl(spec: dict, dialect: str) -> str:
    types = TYPE_MAP[dialect]
    cols = [f"    {c['name']} {types[c['type']]}" for c in spec["columns"]]
    if spec["vault_type"] == "hub":
        pk = spec["hub_key"]
    elif spec["vault_type"] == "link":
        pk = spec["link_key"]
    else:  # satellite
        key_col = spec["columns"][0]["name"]
        pk = f"{key_col}, load_dts, record_source"
    return f"CREATE TABLE IF NOT EXISTS {spec['target_table']} (\n" + ",\n".join(cols) + f",\n    PRIMARY KEY ({pk})\n);"


# ---------------------------------------------------------------------------
# Load SQL (executed as-is by engine/vault_loader.py; also written to
# generated/<dialect>/load.sql as reference text by scripts/generate_sql.py)
# ---------------------------------------------------------------------------

def generate_hub_load_sql(spec: dict, dialect: str) -> str:
    table = spec["target_table"]
    staging = spec["staging_table"]
    hub_key = spec["hub_key"]
    bk = spec["business_key"]["fields"][0]
    key_expr = hub_key_expr(spec, bk, dialect)
    return (
        f"INSERT INTO {table} ({hub_key}, {bk}, load_dts, record_source)\n"
        f"SELECT DISTINCT {key_expr}, UPPER(TRIM(s.{bk})), s.batch_load_dts, s.record_source\n"
        f"FROM {staging} s\n"
        f"WHERE NOT EXISTS (SELECT 1 FROM {table} h WHERE h.{hub_key} = {key_expr});"
    )


def generate_link_load_sql(spec: dict, specs: dict, dialect: str) -> str:
    table = spec["target_table"]
    staging = spec["staging_table"]
    link_key = spec["link_key"]
    fk_cols = [c["name"] for c in spec["columns"] if c.get("fk")]
    fk_exprs = [hash_expr(dialect, f"UPPER(TRIM(s.{ref['field']}))") for ref in spec["hub_refs"]]
    key_expr = link_key_expr(spec, specs, dialect)
    col_list = ", ".join([link_key] + fk_cols + ["load_dts", "record_source"])
    return (
        f"INSERT INTO {table} ({col_list})\n"
        f"SELECT DISTINCT {key_expr}, {', '.join(fk_exprs)}, s.batch_load_dts, s.record_source\n"
        f"FROM {staging} s\n"
        f"WHERE NOT EXISTS (SELECT 1 FROM {table} l WHERE l.{link_key} = {key_expr});"
    )


def generate_sat_load_sql(spec: dict, specs: dict, dialect: str) -> str:
    table = spec["target_table"]
    staging = spec["staging_table"]
    key_col = spec["columns"][0]["name"]
    key_expr = parent_key_expr(spec, specs, dialect)
    hashdiff_concat = " || '~' || ".join(f"s.{f}" for f in spec["hashdiff_fields"])
    hashdiff_expr = hash_expr(dialect, hashdiff_concat)
    src_cols = [c["source_field"] for c in spec["columns"] if c.get("source_field")]
    col_list = ", ".join([key_col, "load_dts", "hashdiff"] + src_cols + ["record_source"])
    # Normally load_dts is the run's processing timestamp (batch_load_dts).
    # A handful of satellites (e.g. a weekly inventory snapshot) carry
    # several genuinely different business dates within one run's staged
    # rows; those declare load_dts_field so each date becomes its own
    # history row instead of colliding on the run-level timestamp.
    load_dts_expr = f"s.{spec['load_dts_field']}" if spec.get("load_dts_field") else "s.batch_load_dts"
    base = (
        f"INSERT INTO {table} ({col_list})\n"
        f"SELECT DISTINCT {key_expr}, {load_dts_expr}, {hashdiff_expr}, "
        f"{', '.join('s.' + c for c in src_cols)}, s.record_source\n"
        f"FROM {staging} s\n"
        f"WHERE s.record_source = :record_source\n"
    )
    if spec.get("load_dts_field"):
        # A satellite with its own natural per-row business date (e.g. a
        # weekly inventory snapshot) is a *snapshot* satellite: each date
        # is its own deliberate observation, so "already loaded?" is an
        # exact (key, load_dts, record_source) existence check -- not a
        # "changed since the most recent row" comparison, because a
        # historical batch can be (re)loaded out of chronological order
        # relative to other sources' more recent runs.
        return base + (
            f"  AND NOT EXISTS (\n"
            f"    SELECT 1 FROM {table} t\n"
            f"    WHERE t.{key_col} = {key_expr} AND t.record_source = s.record_source\n"
            f"      AND t.load_dts = {load_dts_expr}\n"
            f"  );"
        )
    # Ordinary (transactional) satellites: load_dts is the run's own
    # processing timestamp, always moving forward in time, so "insert
    # only if changed from the latest row" is the correct history rule.
    return base + (
        f"  AND NOT EXISTS (\n"
        f"    SELECT 1 FROM (\n"
        f"        SELECT t.hashdiff AS latest_hashdiff FROM {table} t\n"
        f"        WHERE t.{key_col} = {key_expr} AND t.record_source = s.record_source\n"
        f"        ORDER BY t.load_dts DESC LIMIT 1\n"
        f"    ) latest WHERE latest.latest_hashdiff = {hashdiff_expr}\n"
        f"  );"
    )
