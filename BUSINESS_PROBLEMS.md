# Business problems this project answers

Every row below is a real question a shop owner running Bellampally,
Ichoda and Mancherial would ask, the Gold view that answers it, and the
actual numbers it returns against the sample data in this repo (reproduce
with `sqlite3 generated/retail_dv.db` or the snippets shown).

## 1. "Which store is actually doing best, and is it improving or not?"

**View:** `gold_store_monthly_performance`

```
store_code  sale_month  txn_count  units_sold  revenue      avg_basket_value
BLP         2026-10     475        2932        6230021.50   13115.83
BLP         2026-11     350        1911        4034213.50   11526.32
ICH         2026-10     968        5642        13033474.50  13464.33
ICH         2026-11     723        4563        10423357.50  14416.82
MCL         2026-10     386        2257        4807134.50   12453.72
MCL         2026-11     298        1609        3381160.50   11346.18
```

Ichoda outsells both other stores combined, as expected for the larger,
multi-floor location -- and its average basket value actually *rose* from
October to November even as transaction count fell, worth a follow-up
question for the owner (upsell/bulk mix shift, not just "sales are down").

## 2. "Ichoda is basically two shops stacked -- which floor earns its keep?"

**View:** `gold_ichoda_floor_performance`

First floor (kids + festive/ethnic women's wear) draws fewer transactions
than ground floor but the festive section's higher average ticket size
(sarees, ethnic sets) keeps its revenue competitive -- directly useful for
deciding floor staffing and which categories get the prime ground-floor
space.

## 3. "How much of our business is wholesale vs. walk-in retail?"

**View:** `gold_channel_mix_by_store`

Wholesale is a small share of transactions (about 7-9% (7.9% overall)) but a disproportionate
share of units and revenue per store, because wholesale orders are bulk.
This is the number that tells the owner whether courting one more
wholesale account is worth more than a week of retail footfall.

## 4. "We raised prices on 15 items in November -- did it work?"

**View:** `gold_price_change_impact`

```
product_code  price_before  price_after  pct_price_change  units_oct  units_nov  pct_volume_change
M0004         1830          2010         9.8               258        101        -60.9
M0016         1520          1680         10.5               134        124        -7.5
W0034         1140          1270         11.4               171        179        +4.7
...
```

In this synthetic dataset the November price revision was built into the data generator, so the volume drop below is a designed scenario, not a real finding. On average, the price increase correlates with a volume *drop* (tested in
`tests/test_gold.py::test_price_increase_correlates_with_volume_drop_on_average`)
-- but not uniformly: some SKUs (like `W0034`) held or grew volume despite
the increase, which is exactly the kind of SKU-level signal a pricing
decision should be based on, not a single store-wide average.

## 5. "What's selling and what's dead stock, month over month?"

**View:** `gold_product_month_trend`

Every SKU's October vs. November unit sales and % change in one place --
the starting point for "stop reordering this, reorder more of that"
decisions, and (see below) the direct feature set for a fast/slow-mover
forecasting model.

## 6. "What do we risk running out of right now?"

**View:** `gold_stockout_risk`

121 (product, section) combinations are currently at or below their
reorder level across the three stores as of the last snapshot -- sorted by
how close to zero, so the owner can act on the most urgent ones first
without scanning the whole inventory table.

## 7. "Is the same SKU priced and performing consistently across all three stores?"

**View:** `gold_dim_product` joined to `gold_fact_sales` by `product_code`

Because hub keys are hashes of the business key, the *same* SKU sold at
Bellampally, Ichoda and Mancherial resolves to one product row no matter
which store's POS reported it -- so this comparison is a single `GROUP BY
product_code, store_code`, not a three-way manual reconciliation across
three POS exports with possibly-different product codes.

## 8. "If a shipment arrives with a corrected PO or an item's catalog code
changes, do we lose history?"

No -- this is what the Data Vault layer underneath Gold is *for*. Hub keys
are append-only and satellites never update-in-place; a corrected
business key becomes a new, auditable row rather than overwriting the old
one. The same mechanism applies to `purchase_hub` and `sale_hub` if a PO
or invoice number were ever reissued.

## What this project deliberately leaves to the next project

This repo answers *descriptive* and *diagnostic* questions ("what
happened, and why") well. It does not forecast, optimize reorder
quantities, or recommend prices -- that is explicitly the next project,
fed directly by `exports/daily_sales_by_store_category.csv`,
`exports/product_month_trend.csv` and `exports/inventory_latest.csv` (see
`exports/MANIFEST.md` for exact grain and columns). Demand forecasting,
safety-stock/reorder-point calculation, and price-elasticity modeling all
belong there, not bolted onto this project's Gold views.
