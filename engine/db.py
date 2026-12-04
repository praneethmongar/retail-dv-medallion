"""SQLite connection helper -- registers dv_hash() so generated SQL reads
the same whether it targets SQLite (executed) or Snowflake's MD5() (text
reference only)."""
import hashlib
import sqlite3


def _dv_hash(*parts) -> str:
    joined = "~".join("" if p is None else str(p) for p in parts) if len(parts) > 1 else (
        "" if parts[0] is None else str(parts[0])
    )
    return hashlib.md5(joined.encode("utf-8")).hexdigest()


def get_connection(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.create_function("dv_hash", -1, _dv_hash)
    return conn
