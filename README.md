# Clothing Retail & Wholesale -- Data Vault 2.0 + Medallion Architecture

A full Bronze -> Silver (Data Vault 2.0) -> Gold (business marts) pipeline
modeled on a real three-location family clothing business -- retail and
wholesale, men's/women's/kids wear, one standalone store in Bellampally,
one in Mancherial, and a two-storey "mall-like" store in Ichoda with
department sections split by floor.

**Live demo:** run the Gold queries in your browser, no install, at
[praneethmongar.github.io/projects/retail-data-vault.html](https://praneethmongar.github.io/projects/retail-data-vault.html).

![CI](https://github.com/praneethmongar/retail-dv-medallion/actions/workflows/ci.yml/badge.svg)

**What it is:** a personal project. Synthetic data shaped like a small
multi-store clothing retailer (three stores, one with two floors, retail and
wholesale). It shows Data Vault 2.0 modelling, a metadata-driven SQL
generator, Medallion layering, tests, and business-facing Gold views that
answer concrete questions. It uses no employer or client data.

## What's in here

| Layer | Where | What |
|---|---|---|
| Conceptual / logical / physical data model | [`docs/data_model.md`](docs/data_model.md) | The three standard modeling levels, with diagrams, plus why each Data Vault design choice was made |
| Mapping specs | [`mapping/specs/*.yaml`](mapping/specs/) | 21 objects (7 hubs, 4 links, 10 satellites) -- the single source of truth the SQL engine reads |
| Generic DV2.0 engine | [`engine/`](engine/) | ~250 lines, metadata-driven: one function per vault_type (hub/link/satellite), not 21 hand-written SQL blocks -- generates SQL for SQLite (executed) and Snowflake (reference) from the same specs |
| Bronze | [`data/bronze/`](data/bronze/), [`scripts/generate_sample_data.py`](scripts/generate_sample_data.py) | 60-SKU catalog, 3 stores / 10 sections, 2 months (Oct festive-season, Nov regular) of sales/purchases/weekly inventory for each store -- 6,620 sale lines total, fully reproducible (seeded) |
| Silver (raw Data Vault) | [`scripts/run_pipeline.py`](scripts/run_pipeline.py), [`engine/vault_loader.py`](engine/vault_loader.py) | 8 parameterized "stored-procedure" runs (`env` + `run_id` + `record_source`) loading hubs/links/satellites with full history |
| Gold (business marts) | [`gold/gold_views.sql`](gold/gold_views.sql) | 11 views solving concrete business problems -- see [`BUSINESS_PROBLEMS.md`](BUSINESS_PROBLEMS.md) |
| Forecasting hand-off | [`exports/`](exports/), [`scripts/export_for_forecasting.py`](scripts/export_for_forecasting.py) | Clean, documented CSVs (daily sales by store/category, product trend, inventory snapshot) -- the planned input to the next project |
| Tests | [`tests/`](tests/) | 16 pytest cases: vault integrity/history behavior + Gold view correctness |
| CI | [`.github/workflows/ci.yml`](.github/workflows/ci.yml) | Regenerates data, runs the full pipeline, builds Gold, exports, runs tests -- on every push |
| Architecture | [`docs/architecture.md`](docs/architecture.md) | Medallion-on-Data-Vault diagram and rationale |

## Quick start

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# (re)generate the bronze sample data (deterministic, seeded)
python scripts/generate_sample_data.py

# (re)generate the physical SQL (both dialects) from the mapping specs
python scripts/generate_sql.py

# Bronze -> Silver: run all 8 batches
python scripts/run_pipeline.py --reset --all

# Silver -> Gold: create/refresh the business-mart views
python gold/build_gold.py

# Gold -> forecasting hand-off
python scripts/export_for_forecasting.py

# verify everything
pytest tests/ -v
```

Or run every step with one command: `make all` (needs `make`; on Windows use the commands above).

Then explore it directly:

```bash
sqlite3 generated/retail_dv.db
sqlite> SELECT * FROM gold_store_monthly_performance;
sqlite> SELECT * FROM gold_stockout_risk LIMIT 10;
```

## The business, as modeled

- **Bellampally (BLP)** and **Mancherial (MCL)**: standalone stores, one
  ground floor each, sections for men's/women's/kids wear.
- **Ichoda (ICH)**: two floors -- ground floor (men's + daily women's
  wear), first floor (kids + a dedicated festive/ethnic women's wear
  section) -- modeled as its own `section_hub` dimension specifically so
  floor-wise performance is a first-class query, not an afterthought.
- Every store sells **retail** (walk-in, modeled as a shared `WALKIN`
  customer so no sale line ever needs a nullable customer key) and
  **wholesale** (5 named accounts -- other shops, tailors -- buying in
  bulk at a discount).
- A central catalog (the `MASTER` record source) feeds all three stores;
  each store's own POS (`BLP_POS` / `ICH_POS` / `MCL_POS`) independently
  reports its own sales, purchases and inventory -- the same multi-source
  conformance problem as any multi-source warehouse, at a scale one
  person can read end to end.

## Status / what's next

See [`BUSINESS_PROBLEMS.md`](BUSINESS_PROBLEMS.md) for what this project
already answers, and the end of that file for what's explicitly left to
the planned next project: demand forecasting, reorder-point/inventory
optimization, and price-elasticity modeling, all fed directly from
`exports/`.

## Limitations (honest list)

- **No orchestration.** Runs are started by hand with `scripts/run_pipeline.py`. A scheduler (Airflow, Dagster) or dbt around it is the next step.
- **Snowflake SQL is generated but not yet run here.** `generated/snowflake/*.sql` is reference output from the same specs. The executed demo uses SQLite. See `docs/run_on_snowflake.md` to run it yourself.
- **No point-in-time (PIT) or bridge tables.** Gold views find the current state with `MAX(load_dts)` subqueries. That is correct at this size but would not scale to millions of satellite rows.
- **Small scale.** About 6,600 sale lines and 21 objects, chosen so one person can read it end to end.
- **No schema-drift checks** on the Bronze files.
- **The November price change is a designed scenario** in the data generator, not a real finding.

## Licence

MIT. See [`LICENSE`](LICENSE).
