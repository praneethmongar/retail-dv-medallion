# Data model -- conceptual, logical, physical

Three levels of the same model, each answering a different question, for
the family's 3-location clothing business (Bellampally -- standalone,
Mancherial -- standalone, Ichoda -- two-storey, mall-like).

## 1. Conceptual model -- what the business looks like

No keys, no tables -- just the entities a shopkeeper would recognize and
how they relate.

```mermaid
erDiagram
    STORE ||--o{ SECTION : "has departments/floors"
    SECTION }o--o{ PRODUCT : "stocks"
    SUPPLIER ||--o{ PRODUCT : "supplies"
    CUSTOMER ||--o{ SALE : "makes"
    SALE ||--|{ SALE_LINE : "contains"
    SALE_LINE }o--|| PRODUCT : "for"
    SALE_LINE }o--|| SECTION : "sold from"
    SUPPLIER ||--o{ PURCHASE : "fulfils"
    PURCHASE }o--|| PRODUCT : "replenishes"
    PURCHASE }o--|| SECTION : "received at"
```

Plain language: three **stores**, each with **sections** (a department,
possibly on a specific **floor** -- only Ichoda varies by floor). Each
**product** (SKU) can be stocked in several sections across stores. A
**sale** is one invoice with one or more **sale lines**, each for one
product from one section, bought by a **customer** (a named wholesale
account, or the shared `WALKIN` placeholder standing in for untracked
retail footfall). A **purchase** is a stock-replenishment line from a
**supplier** into a specific section.

## 2. Logical model -- the Data Vault 2.0 model

Hubs (business keys), links (relationships), satellites (descriptive
history) -- 7 hubs, 4 links, 10 satellites, 21 objects total. Full specs:
[`mapping/specs/*.yaml`](../mapping/specs/).

```mermaid
erDiagram
    STORE_HUB ||--o{ SECTION_STORE_LINK : ""
    SECTION_HUB ||--o{ SECTION_STORE_LINK : ""
    STORE_HUB ||--|| STORE_SAT : ""
    SECTION_HUB ||--|| SECTION_SAT : ""

    PRODUCT_HUB ||--|| PRODUCT_ATTRIBUTE_SAT : ""
    PRODUCT_HUB ||--|| PRODUCT_PRICE_SAT : ""

    SUPPLIER_HUB ||--|| SUPPLIER_SAT : ""
    CUSTOMER_HUB ||--|| CUSTOMER_SAT : ""

    SALE_HUB ||--|| SALE_HEADER_SAT : ""
    SALE_HUB ||--o{ SALE_LINE_LINK : ""
    PRODUCT_HUB ||--o{ SALE_LINE_LINK : ""
    SECTION_HUB ||--o{ SALE_LINE_LINK : ""
    CUSTOMER_HUB ||--o{ SALE_LINE_LINK : ""
    SALE_LINE_LINK ||--|| SALE_LINE_SAT : "link satellite"

    PURCHASE_HUB ||--o{ PURCHASE_LINE_LINK : ""
    PRODUCT_HUB ||--o{ PURCHASE_LINE_LINK : ""
    SUPPLIER_HUB ||--o{ PURCHASE_LINE_LINK : ""
    SECTION_HUB ||--o{ PURCHASE_LINE_LINK : ""
    PURCHASE_LINE_LINK ||--|| PURCHASE_LINE_SAT : "link satellite"

    PRODUCT_HUB ||--o{ STOCK_LINK : ""
    SECTION_HUB ||--o{ STOCK_LINK : ""
    STOCK_LINK ||--|| INVENTORY_STOCK_SAT : "link satellite"
```

Two deliberate modeling choices worth calling out:

- **Satellites split by rate of change.** `product_attribute_sat`
  (category/brand/size/color -- rarely changes) is split from
  `product_price_sat` (changes every revision) so a price update doesn't
  churn descriptive history, and vice versa.
- **Three satellites hang off links, not hubs** (`sale_line_sat`,
  `purchase_line_sat`, `inventory_stock_sat`) -- the measures that matter
  (qty, price, stock-on-hand) describe the *relationship*
  (product-at-a-section, within a transaction), not any single business
  entity. `inventory_stock_sat` is additionally a **snapshot satellite**:
  each weekly reading is its own deliberate observation (keyed by its own
  `as_of_date`), not a delta-on-change history like the others -- see the
  `load_dts_field` note in [`engine/sql_generator.py`](../engine/sql_generator.py).

## 3. Physical model -- what's actually deployed

Generated, not hand-written: `python scripts/generate_sql.py` reads every
YAML spec above and emits the real `CREATE TABLE` + load SQL for two
dialects from one set of rules --
[`generated/sqlite/ddl.sql`](../generated/sqlite/ddl.sql) (what
`scripts/run_pipeline.py` actually executes) and
[`generated/snowflake/ddl.sql`](../generated/snowflake/ddl.sql) (the
deployment target; reference SQL only, not yet executed in this repo -- see
"Limitations" in the README). Hash keys are
`MD5(UPPER(TRIM(business_key)))`, so the same SKU or store code always
resolves to the same hub row no matter which of the three POS systems or
the central catalog introduced it.

## Record sources -- why there are four, not one

| record_source | Feeds | Cadence |
|---|---|---|
| `MASTER` | stores, sections, products, suppliers, customers | Whenever the catalog changes (2 batches in this demo: initial load, then a November price revision) |
| `BLP_POS`, `ICH_POS`, `MCL_POS` | sales, purchases, inventory snapshots | Monthly in this demo (2 batches each: October, November) -- a real deployment would run daily |

This mirrors the real shape of a small multi-location retailer: one
centrally maintained catalog, three independently operating POS systems
whose data has to be *conformed* into one vault -- the same multi-source
pattern as any multi-source warehouse, at a size one person can read end to end.
