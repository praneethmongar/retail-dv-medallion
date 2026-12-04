from sql_generator import load_specs, generate_ddl
from staging import staging_ddl

LOGGING_DDL = """
CREATE TABLE IF NOT EXISTS key_presence_log (
    parent_name TEXT, parent_key TEXT, record_source TEXT,
    run_id TEXT, env TEXT, batch_load_dts TEXT
);
CREATE TABLE IF NOT EXISTS load_audit (
    audit_id INTEGER PRIMARY KEY AUTOINCREMENT,
    env TEXT, run_id TEXT, record_source TEXT,
    load_dts TEXT, executed_at TEXT, row_counts_json TEXT
);
"""


def create_all(conn, dialect: str = "sqlite"):
    specs = load_specs()
    conn.executescript(staging_ddl(dialect))
    for spec in specs.values():
        conn.executescript(generate_ddl(spec, dialect))
        if spec["vault_type"] == "satellite":
            key_col = spec["columns"][0]["name"]
            table = spec["target_table"]
            conn.execute(
                f"CREATE INDEX IF NOT EXISTS ix_{table}_latest "
                f"ON {table} ({key_col}, record_source, load_dts)"
            )
    conn.executescript(LOGGING_DDL)
    conn.execute("CREATE INDEX IF NOT EXISTS ix_kpl_lookup ON key_presence_log (parent_name, record_source, batch_load_dts)")
    conn.commit()
    return specs
