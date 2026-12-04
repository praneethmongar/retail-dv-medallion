"""
Silver layer: executes the generic hub/link/satellite load SQL from
sql_generator.py against SQLite, one object at a time, driven entirely by
the specs. Also writes key_presence_log (used by the Gold change-log
views to detect NO_SOURCE) and load_audit.
"""
import datetime as dt

from sql_generator import (
    load_specs, generate_hub_load_sql, generate_link_load_sql,
    generate_sat_load_sql, parent_key_expr,
)

DIALECT = "sqlite"


def utcnow() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def load_hub(conn, spec):
    conn.execute(generate_hub_load_sql(spec, DIALECT))


def load_link(conn, spec, specs):
    conn.execute(generate_link_load_sql(spec, specs, DIALECT))


def load_satellite(conn, spec, specs, record_source: str, load_dts: str):
    sql = generate_sat_load_sql(spec, specs, DIALECT)
    conn.execute(sql, {"record_source": record_source})

    # key-presence log: every parent key actually present in *this*
    # extract for *this* record_source, independent of whether its
    # attributes changed -- what the Gold change-log views use to
    # distinguish "unchanged" from "disappeared from source" (NO_SOURCE).
    key_expr = parent_key_expr(spec, specs, DIALECT)
    staging = spec["staging_table"]
    conn.execute(
        f"""INSERT INTO key_presence_log (parent_name, parent_key, record_source, run_id, env, batch_load_dts)
            SELECT DISTINCT :parent_name, {key_expr}, s.record_source, s.run_id, s.env, s.batch_load_dts
            FROM {staging} s WHERE s.record_source = :record_source""",
        {"parent_name": spec["parent"], "record_source": record_source},
    )


def load_all_hubs_and_links(conn, specs):
    for spec in specs.values():
        if spec["vault_type"] == "hub":
            load_hub(conn, spec)
    for spec in specs.values():
        if spec["vault_type"] == "link":
            load_link(conn, spec, specs)


def load_all_satellites_for_source(conn, specs, record_source: str, load_dts: str):
    for spec in specs.values():
        if spec["vault_type"] == "satellite":
            load_satellite(conn, spec, specs, record_source, load_dts)


def write_audit(conn, env, run_id, record_source, load_dts, row_counts: dict):
    conn.execute(
        "INSERT INTO load_audit (env, run_id, record_source, load_dts, executed_at, row_counts_json) "
        "VALUES (?,?,?,?,?,?)",
        (env, run_id, record_source, load_dts, utcnow(), str(row_counts)),
    )


def run_batch(conn, specs, env: str, run_id: str, record_source: str):
    """One 'stored-procedure run': everything already staged under this
    record_source (by the caller) is loaded into hubs/links/satellites."""
    load_dts = utcnow()
    load_all_hubs_and_links(conn, specs)
    load_all_satellites_for_source(conn, specs, record_source, load_dts)

    row_counts = {
        spec["target_table"]: conn.execute(f"SELECT COUNT(*) FROM {spec['target_table']}").fetchone()[0]
        for spec in specs.values()
    }
    write_audit(conn, env, run_id, record_source, load_dts, row_counts)
    conn.commit()
    return {"load_dts": load_dts, "row_counts": row_counts}
