# Running this on Snowflake

**Status: not yet run.** The files in `generated/snowflake/` are produced from
the same specs as the SQLite version that this repo runs and tests. Nobody has
executed them on a Snowflake account yet. Treat the steps below as a checklist
to try, and replace this note with your own result and a screenshot once done.

## What to expect to adapt

1. The load SQL uses a bind variable `:record_source`. In a worksheet, replace
   it with a literal such as `'BLP_POS'` for each run.
2. The Snowflake DDL covers hubs, links and satellites. Create the staging
   tables with:
   `python -c "import sys; sys.path.insert(0,'engine'); from staging import staging_ddl; print(staging_ddl('snowflake'))"`
3. Staging tables also carry `env`, `run_id`, `record_source`, `batch_load_dts`.
   The CSV files do not, so set those columns after loading, for example
   `UPDATE stg_sales SET env='prod', run_id='00002', record_source='BLP_POS', batch_load_dts=CURRENT_TIMESTAMP()::VARCHAR;`
4. Gold views are in `gold/gold_views.sql` written for SQLite. Check each one
   for SQLite-only functions before running on Snowflake.

## Steps

1. Create a free Snowflake trial account, a warehouse (X-Small) and a database `RETAIL_DV`.
2. Run `generated/snowflake/ddl.sql`, then the staging DDL from step 2 above.
3. Load one source's CSVs into its staging tables with Snowsight's "Load data".
4. Apply step 3 above, then run `generated/snowflake/load.sql` for that source.
5. Repeat for each run in `scripts/run_pipeline.py` (`RUN_PLAN`), in order.
6. Port and run the Gold views, then capture a screenshot of a result.
