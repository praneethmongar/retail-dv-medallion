-- ===========================================================================
-- GOLD LAYER -- business-mart views built directly on the Silver raw vault.
-- Nothing here is materialized; every view reads the vault live, so Gold is
-- always exactly as current as the last Silver load. "Current state" views
-- resolve to the *latest* satellite row per key via a correlated subquery
-- (the same latest-row pattern the loader itself uses for change detection).
-- ===========================================================================

-- ---------------------------------------------------------------------------
-- Dimensions (current state)
-- ---------------------------------------------------------------------------

DROP VIEW IF EXISTS gold_dim_product;
CREATE VIEW gold_dim_product AS
SELECT
    h.product_hub_key, h.product_code,
    a.category, a.subcategory, a.brand, a.size, a.color, a.gender_segment, a.season,
    p.cost_price, p.mrp, p.selling_price
FROM product_hub h
JOIN product_attribute_sat a ON a.product_hub_key = h.product_hub_key
 AND a.load_dts = (SELECT MAX(load_dts) FROM product_attribute_sat a2 WHERE a2.product_hub_key = h.product_hub_key)
JOIN product_price_sat p ON p.product_hub_key = h.product_hub_key
 AND p.load_dts = (SELECT MAX(load_dts) FROM product_price_sat p2 WHERE p2.product_hub_key = h.product_hub_key);

DROP VIEW IF EXISTS gold_dim_section;
CREATE VIEW gold_dim_section AS
SELECT
    sh.section_hub_key, sh.section_code, ss.floor, ss.department, ss.section_name,
    st.store_hub_key, st.store_code, sts.store_name, sts.city, sts.store_type
FROM section_hub sh
JOIN section_sat ss ON ss.section_hub_key = sh.section_hub_key
 AND ss.load_dts = (SELECT MAX(load_dts) FROM section_sat ss2 WHERE ss2.section_hub_key = sh.section_hub_key)
JOIN section_store_link l ON l.section_hub_key = sh.section_hub_key
JOIN store_hub st ON st.store_hub_key = l.store_hub_key
JOIN store_sat sts ON sts.store_hub_key = st.store_hub_key
 AND sts.load_dts = (SELECT MAX(load_dts) FROM store_sat sts2 WHERE sts2.store_hub_key = st.store_hub_key);

DROP VIEW IF EXISTS gold_dim_customer;
CREATE VIEW gold_dim_customer AS
SELECT h.customer_hub_key, h.customer_code, c.customer_name, c.customer_type, c.city
FROM customer_hub h
JOIN customer_sat c ON c.customer_hub_key = h.customer_hub_key
 AND c.load_dts = (SELECT MAX(load_dts) FROM customer_sat c2 WHERE c2.customer_hub_key = h.customer_hub_key);

-- ---------------------------------------------------------------------------
-- Fact: every sold line, fully denormalized, current product/section/store attributes
-- ---------------------------------------------------------------------------

DROP VIEW IF EXISTS gold_fact_sales;
CREATE VIEW gold_fact_sales AS
SELECT
    sh.sale_hub_key, sh.invoice_no,
    hdr.sale_date, hdr.channel, hdr.payment_mode,
    sec.store_code, sec.store_name, sec.city AS store_city, sec.store_type,
    sec.section_code, sec.floor, sec.department,
    prod.product_code, prod.category, prod.subcategory, prod.brand, prod.season,
    cust.customer_code, cust.customer_name, cust.customer_type,
    ln.qty, ln.unit_price, ln.discount_pct, ln.line_amount
FROM sale_line_link l
JOIN sale_line_sat ln ON ln.sale_line_link_key = l.sale_line_link_key
 AND ln.load_dts = (SELECT MAX(load_dts) FROM sale_line_sat ln2 WHERE ln2.sale_line_link_key = l.sale_line_link_key)
JOIN sale_hub sh ON sh.sale_hub_key = l.sale_hub_key
JOIN sale_header_sat hdr ON hdr.sale_hub_key = sh.sale_hub_key
 AND hdr.load_dts = (SELECT MAX(load_dts) FROM sale_header_sat hdr2 WHERE hdr2.sale_hub_key = sh.sale_hub_key)
JOIN gold_dim_product prod ON prod.product_hub_key = l.product_hub_key
JOIN gold_dim_section sec ON sec.section_hub_key = l.section_hub_key
JOIN gold_dim_customer cust ON cust.customer_hub_key = l.customer_hub_key;

-- ---------------------------------------------------------------------------
-- Inventory: latest stock reading per product+section, with a reorder flag
-- ---------------------------------------------------------------------------

DROP VIEW IF EXISTS gold_inventory_latest;
CREATE VIEW gold_inventory_latest AS
SELECT
    sec.store_code, sec.section_code, sec.floor, sec.department,
    prod.product_code, prod.category, prod.subcategory, prod.brand,
    inv.as_of_date, inv.qty_on_hand, inv.reorder_level,
    CASE WHEN inv.qty_on_hand <= inv.reorder_level THEN 1 ELSE 0 END AS reorder_needed
FROM stock_link sl
JOIN inventory_stock_sat inv ON inv.stock_link_key = sl.stock_link_key
 AND inv.load_dts = (SELECT MAX(load_dts) FROM inventory_stock_sat inv2 WHERE inv2.stock_link_key = sl.stock_link_key)
JOIN gold_dim_product prod ON prod.product_hub_key = sl.product_hub_key
JOIN gold_dim_section sec ON sec.section_hub_key = sl.section_hub_key;

-- ---------------------------------------------------------------------------
-- Business problem 1: daily sales by store / category / channel
-- -- also the direct input file for the forecasting project (exports/).
-- ---------------------------------------------------------------------------

DROP VIEW IF EXISTS gold_daily_sales_by_store_category;
CREATE VIEW gold_daily_sales_by_store_category AS
SELECT
    sale_date, store_code, category, channel,
    COUNT(DISTINCT invoice_no) AS txn_count,
    SUM(qty) AS units_sold,
    ROUND(SUM(line_amount), 2) AS revenue
FROM gold_fact_sales
GROUP BY sale_date, store_code, category, channel;

-- ---------------------------------------------------------------------------
-- Business problem 2: month-over-month store performance
-- ---------------------------------------------------------------------------

DROP VIEW IF EXISTS gold_store_monthly_performance;
CREATE VIEW gold_store_monthly_performance AS
SELECT
    store_code, substr(sale_date, 1, 7) AS sale_month,
    COUNT(DISTINCT invoice_no) AS txn_count,
    SUM(qty) AS units_sold,
    ROUND(SUM(line_amount), 2) AS revenue,
    ROUND(SUM(line_amount) * 1.0 / COUNT(DISTINCT invoice_no), 2) AS avg_basket_value
FROM gold_fact_sales
GROUP BY store_code, sale_month;

-- ---------------------------------------------------------------------------
-- Business problem 3: Ichoda floor-wise performance (the "mall" insight)
-- ---------------------------------------------------------------------------

DROP VIEW IF EXISTS gold_ichoda_floor_performance;
CREATE VIEW gold_ichoda_floor_performance AS
SELECT
    floor, department, substr(sale_date, 1, 7) AS sale_month,
    COUNT(DISTINCT invoice_no) AS txn_count,
    SUM(qty) AS units_sold,
    ROUND(SUM(line_amount), 2) AS revenue
FROM gold_fact_sales
WHERE store_code = 'ICH'
GROUP BY floor, department, sale_month;

-- ---------------------------------------------------------------------------
-- Business problem 4: retail vs wholesale channel mix per store
-- ---------------------------------------------------------------------------

DROP VIEW IF EXISTS gold_channel_mix_by_store;
CREATE VIEW gold_channel_mix_by_store AS
SELECT
    store_code, channel,
    COUNT(DISTINCT invoice_no) AS txn_count,
    SUM(qty) AS units_sold,
    ROUND(SUM(line_amount), 2) AS revenue
FROM gold_fact_sales
GROUP BY store_code, channel;

-- ---------------------------------------------------------------------------
-- Business problem 5: fast vs slow movers (Nov vs Oct units sold per SKU)
-- ---------------------------------------------------------------------------

DROP VIEW IF EXISTS gold_product_month_trend;
CREATE VIEW gold_product_month_trend AS
WITH monthly AS (
    SELECT product_code, category, subcategory, substr(sale_date, 1, 7) AS sale_month, SUM(qty) AS units_sold
    FROM gold_fact_sales
    GROUP BY product_code, category, subcategory, sale_month
)
SELECT
    oct.product_code, oct.category, oct.subcategory,
    oct.units_sold AS units_oct, COALESCE(nov.units_sold, 0) AS units_nov,
    COALESCE(nov.units_sold, 0) - oct.units_sold AS unit_change,
    CASE
        WHEN oct.units_sold = 0 THEN NULL
        ELSE ROUND((COALESCE(nov.units_sold, 0) - oct.units_sold) * 100.0 / oct.units_sold, 1)
    END AS pct_change
FROM monthly oct
LEFT JOIN monthly nov
  ON nov.product_code = oct.product_code AND nov.sale_month = '2026-11'
WHERE oct.sale_month = '2026-10';

-- ---------------------------------------------------------------------------
-- Business problem 6: did the November price revision help or hurt volume?
-- ---------------------------------------------------------------------------

DROP VIEW IF EXISTS gold_price_change_impact;
CREATE VIEW gold_price_change_impact AS
SELECT
    h.product_code,
    p_old.selling_price AS price_before, p_new.selling_price AS price_after,
    ROUND((p_new.selling_price - p_old.selling_price) * 100.0 / p_old.selling_price, 1) AS pct_price_change,
    t.units_oct, t.units_nov, t.pct_change AS pct_volume_change
FROM product_hub h
JOIN product_price_sat p_old ON p_old.product_hub_key = h.product_hub_key
JOIN product_price_sat p_new ON p_new.product_hub_key = h.product_hub_key AND p_new.load_dts > p_old.load_dts
JOIN gold_product_month_trend t ON t.product_code = h.product_code
WHERE p_old.selling_price <> p_new.selling_price;

-- ---------------------------------------------------------------------------
-- Business problem 7: stock-out risk right now
-- ---------------------------------------------------------------------------

DROP VIEW IF EXISTS gold_stockout_risk;
CREATE VIEW gold_stockout_risk AS
SELECT store_code, section_code, department, product_code, category, subcategory, brand,
       as_of_date, qty_on_hand, reorder_level
FROM gold_inventory_latest
WHERE reorder_needed = 1
ORDER BY qty_on_hand ASC;
