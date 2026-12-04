#!/usr/bin/env python3
"""Writes the generated DDL + load SQL for every object, in both SQLite
(executed by the pipeline) and Snowflake (deployment reference) dialects,
to generated/<dialect>/*.sql -- the physical data model artifact."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "engine"))
from sql_generator import (  # noqa: E402
    load_specs, generate_ddl, generate_hub_load_sql, generate_link_load_sql, generate_sat_load_sql,
)

ROOT = os.path.join(os.path.dirname(__file__), "..")
OUT_DIRS = {d: os.path.join(ROOT, "generated", d) for d in ("sqlite", "snowflake")}


def main():
    specs = load_specs()
    for dialect, out_dir in OUT_DIRS.items():
        os.makedirs(out_dir, exist_ok=True)
        with open(os.path.join(out_dir, "ddl.sql"), "w") as f:
            f.write(f"-- Generated DDL ({dialect}) -- source of truth: mapping/specs/*.yaml\n\n")
            for name, spec in specs.items():
                f.write(f"-- {name} ({spec['vault_type']})\n{generate_ddl(spec, dialect)}\n\n")
        with open(os.path.join(out_dir, "load.sql"), "w") as f:
            f.write(f"-- Generated load SQL ({dialect}) -- reference; SQLite is what actually runs.\n\n")
            for name, spec in specs.items():
                f.write(f"-- {name} ({spec['vault_type']})\n")
                if spec["vault_type"] == "hub":
                    f.write(generate_hub_load_sql(spec, dialect) + "\n\n")
                elif spec["vault_type"] == "link":
                    f.write(generate_link_load_sql(spec, specs, dialect) + "\n\n")
                else:
                    f.write(generate_sat_load_sql(spec, specs, dialect) + "\n\n")
        print(f"wrote {out_dir}/ddl.sql and load.sql")


if __name__ == "__main__":
    main()
