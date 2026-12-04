# Medallion architecture on top of Data Vault 2.0

```mermaid
flowchart LR
    subgraph Bronze["BRONZE -- raw extracts, as-is"]
        direction TB
        B1["Central catalog CSVs\n(stores, sections, products,\nsuppliers, customers)"]
        B2["BLP POS extracts\n(sales, purchases, inventory)"]
        B3["ICH POS extracts"]
        B4["MCL POS extracts"]
    end

    subgraph Silver["SILVER -- raw Data Vault (history, conformed)"]
        direction TB
        S1["Staging tables\n(stg_*, truncate & reload per run)"]
        S2["Hubs: business keys\n(store, section, product,\nsupplier, customer, sale, purchase)"]
        S3["Links: relationships\n(section-store, sale line,\npurchase line, stock)"]
        S4["Satellites: full history\n(hashdiff-changed or\nweekly-snapshot)"]
        S5["key_presence_log + load_audit"]
    end

    subgraph Gold["GOLD -- business marts (views, always current)"]
        direction TB
        G1["gold_dim_product / gold_dim_section / gold_dim_customer"]
        G2["gold_fact_sales"]
        G3["gold_inventory_latest"]
        G4["gold_daily_sales_by_store_category\ngold_store_monthly_performance\ngold_ichoda_floor_performance\ngold_channel_mix_by_store\ngold_product_month_trend\ngold_price_change_impact\ngold_stockout_risk"]
    end

    subgraph Next["NEXT PROJECT -- forecasting (future work)"]
        F1["exports/*.csv\n(daily sales, product trend,\ninventory latest)"]
        F2["Demand forecasting /\ninventory optimization model"]
    end

    B1 --> S1
    B2 --> S1
    B3 --> S1
    B4 --> S1
    S1 --> S2 --> S3 --> S4
    S1 --> S5
    S2 --> G1
    S3 --> G2
    S4 --> G2
    S4 --> G3
    G1 --> G2
    G2 --> G4
    G3 --> F1
    G4 --> F1
    F1 --> F2
```

## Why Medallion *on top of* Data Vault, not instead of it

These solve different problems and this project deliberately keeps both:

- **Data Vault 2.0 (Silver)** answers "how do I ingest from several
  independent, imperfect sources and never lose history, no matter how
  the business or its source systems change?" Hubs/links/satellites are
  built for *loading*: append-only, parallelizable, resilient to a column
  being added or a source changing shape.
- **Medallion (Bronze/Silver/Gold)** answers "how do I organize the
  pipeline so raw, cleaned, and business-ready data are clearly separated
  and nobody queries a staging table by mistake?" It's an *organizing*
  principle, not a modeling technique -- which is exactly why it layers
  cleanly on top: Bronze = the CSV extracts, Silver = the raw vault
  itself (already a clean, auditable, historized layer), Gold = the
  business-vault-style views built in `gold/gold_views.sql`.

Mapping the two together is itself worth stating plainly, because it is a
common point of confusion: Data Vault is not "the Silver layer" by
coincidence -- the raw vault *is* a rigorous implementation of what
Medallion calls Silver (cleaned, conformed, deduplicated, but not yet
business-interpreted), and Gold here is this project's business vault /
information mart layer, expressed as SQL views rather than materialized
tables so it never drifts from what Silver actually contains.

## The run sequence (`scripts/run_pipeline.py --reset --all`)

8 runs, each one "stored-procedure call" parameterized by `env` + `run_id`
+ `record_source`, a common pattern for multi-source Data Vault loads:

1. `MASTER` batch 1 -- initial catalog (stores, sections, suppliers, customers, 60 SKUs)
2. `BLP_POS` -- October sales/purchases/inventory
3. `ICH_POS` -- October
4. `MCL_POS` -- October
5. `MASTER` batch 2 -- a price revision on 15 SKUs (demonstrates `product_price_sat` history)
6. `BLP_POS` -- November
7. `ICH_POS` -- November
8. `MCL_POS` -- November

Then `python gold/build_gold.py` creates/refreshes the Gold views, and
`python scripts/export_for_forecasting.py` writes the hand-off CSVs to
`exports/`.

## Deliberate demo-scale simplifications

- **Weekly, not daily, inventory snapshots.** A real POS/ERP would emit
  daily (or live) stock positions; weekly keeps the row count and the
  manual-inspection story manageable at this scale. The pattern
  (snapshot satellite, keyed by its own business date) is unchanged by
  the cadence.
- **One wholesale price formula (18% off selling price)**, not a real
  negotiated-price-per-account table. A larger version would add a
  `customer_price_sat` or a pricing-tier link.
- **Monthly batches**, not daily. A real deployment would run this pipeline
  daily (or streaming); the loader's logic doesn't change either way --
  only `RUN_PLAN` in `scripts/run_pipeline.py` would have many more,
  smaller entries.

See "Limitations" in the [README](../README.md) for what a larger version would add next.
