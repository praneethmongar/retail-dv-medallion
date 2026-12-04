-- Generated load SQL (sqlite) -- reference; SQLite is what actually runs.

-- customer_hub (hub)
INSERT INTO customer_hub (customer_hub_key, customer_code, load_dts, record_source)
SELECT DISTINCT dv_hash(UPPER(TRIM(s.customer_code))), UPPER(TRIM(s.customer_code)), s.batch_load_dts, s.record_source
FROM stg_customers s
WHERE NOT EXISTS (SELECT 1 FROM customer_hub h WHERE h.customer_hub_key = dv_hash(UPPER(TRIM(s.customer_code))));

-- customer_sat (satellite)
INSERT INTO customer_sat (customer_hub_key, load_dts, hashdiff, customer_name, customer_type, city, record_source)
SELECT DISTINCT dv_hash(UPPER(TRIM(s.customer_code))), s.batch_load_dts, dv_hash(s.customer_name || '~' || s.customer_type || '~' || s.city), s.customer_name, s.customer_type, s.city, s.record_source
FROM stg_customers s
WHERE s.record_source = :record_source
  AND NOT EXISTS (
    SELECT 1 FROM (
        SELECT t.hashdiff AS latest_hashdiff FROM customer_sat t
        WHERE t.customer_hub_key = dv_hash(UPPER(TRIM(s.customer_code))) AND t.record_source = s.record_source
        ORDER BY t.load_dts DESC LIMIT 1
    ) latest WHERE latest.latest_hashdiff = dv_hash(s.customer_name || '~' || s.customer_type || '~' || s.city)
  );

-- inventory_stock_sat (satellite)
INSERT INTO inventory_stock_sat (stock_link_key, load_dts, hashdiff, as_of_date, qty_on_hand, reorder_level, record_source)
SELECT DISTINCT dv_hash(dv_hash(UPPER(TRIM(s.product_code))) || '~' || dv_hash(UPPER(TRIM(s.section_code)))), s.as_of_date, dv_hash(s.qty_on_hand || '~' || s.reorder_level), s.as_of_date, s.qty_on_hand, s.reorder_level, s.record_source
FROM stg_inventory s
WHERE s.record_source = :record_source
  AND NOT EXISTS (
    SELECT 1 FROM inventory_stock_sat t
    WHERE t.stock_link_key = dv_hash(dv_hash(UPPER(TRIM(s.product_code))) || '~' || dv_hash(UPPER(TRIM(s.section_code)))) AND t.record_source = s.record_source
      AND t.load_dts = s.as_of_date
  );

-- product_attribute_sat (satellite)
INSERT INTO product_attribute_sat (product_hub_key, load_dts, hashdiff, category, subcategory, brand, size, color, gender_segment, season, record_source)
SELECT DISTINCT dv_hash(UPPER(TRIM(s.product_code))), s.batch_load_dts, dv_hash(s.category || '~' || s.subcategory || '~' || s.brand || '~' || s.size || '~' || s.color || '~' || s.gender_segment || '~' || s.season), s.category, s.subcategory, s.brand, s.size, s.color, s.gender_segment, s.season, s.record_source
FROM stg_products s
WHERE s.record_source = :record_source
  AND NOT EXISTS (
    SELECT 1 FROM (
        SELECT t.hashdiff AS latest_hashdiff FROM product_attribute_sat t
        WHERE t.product_hub_key = dv_hash(UPPER(TRIM(s.product_code))) AND t.record_source = s.record_source
        ORDER BY t.load_dts DESC LIMIT 1
    ) latest WHERE latest.latest_hashdiff = dv_hash(s.category || '~' || s.subcategory || '~' || s.brand || '~' || s.size || '~' || s.color || '~' || s.gender_segment || '~' || s.season)
  );

-- product_hub (hub)
INSERT INTO product_hub (product_hub_key, product_code, load_dts, record_source)
SELECT DISTINCT dv_hash(UPPER(TRIM(s.product_code))), UPPER(TRIM(s.product_code)), s.batch_load_dts, s.record_source
FROM stg_products s
WHERE NOT EXISTS (SELECT 1 FROM product_hub h WHERE h.product_hub_key = dv_hash(UPPER(TRIM(s.product_code))));

-- product_price_sat (satellite)
INSERT INTO product_price_sat (product_hub_key, load_dts, hashdiff, cost_price, mrp, selling_price, record_source)
SELECT DISTINCT dv_hash(UPPER(TRIM(s.product_code))), s.batch_load_dts, dv_hash(s.cost_price || '~' || s.mrp || '~' || s.selling_price), s.cost_price, s.mrp, s.selling_price, s.record_source
FROM stg_products s
WHERE s.record_source = :record_source
  AND NOT EXISTS (
    SELECT 1 FROM (
        SELECT t.hashdiff AS latest_hashdiff FROM product_price_sat t
        WHERE t.product_hub_key = dv_hash(UPPER(TRIM(s.product_code))) AND t.record_source = s.record_source
        ORDER BY t.load_dts DESC LIMIT 1
    ) latest WHERE latest.latest_hashdiff = dv_hash(s.cost_price || '~' || s.mrp || '~' || s.selling_price)
  );

-- purchase_hub (hub)
INSERT INTO purchase_hub (purchase_hub_key, po_no, load_dts, record_source)
SELECT DISTINCT dv_hash(UPPER(TRIM(s.po_no))), UPPER(TRIM(s.po_no)), s.batch_load_dts, s.record_source
FROM stg_purchases s
WHERE NOT EXISTS (SELECT 1 FROM purchase_hub h WHERE h.purchase_hub_key = dv_hash(UPPER(TRIM(s.po_no))));

-- purchase_line_link (link)
INSERT INTO purchase_line_link (purchase_line_link_key, purchase_hub_key, product_hub_key, supplier_hub_key, section_hub_key, load_dts, record_source)
SELECT DISTINCT dv_hash(dv_hash(UPPER(TRIM(s.po_no))) || '~' || dv_hash(UPPER(TRIM(s.product_code))) || '~' || dv_hash(UPPER(TRIM(s.supplier_code))) || '~' || dv_hash(UPPER(TRIM(s.section_code)))), dv_hash(UPPER(TRIM(s.po_no))), dv_hash(UPPER(TRIM(s.product_code))), dv_hash(UPPER(TRIM(s.supplier_code))), dv_hash(UPPER(TRIM(s.section_code))), s.batch_load_dts, s.record_source
FROM stg_purchases s
WHERE NOT EXISTS (SELECT 1 FROM purchase_line_link l WHERE l.purchase_line_link_key = dv_hash(dv_hash(UPPER(TRIM(s.po_no))) || '~' || dv_hash(UPPER(TRIM(s.product_code))) || '~' || dv_hash(UPPER(TRIM(s.supplier_code))) || '~' || dv_hash(UPPER(TRIM(s.section_code)))));

-- purchase_line_sat (satellite)
INSERT INTO purchase_line_sat (purchase_line_link_key, load_dts, hashdiff, qty, cost_price, purchase_date, record_source)
SELECT DISTINCT dv_hash(dv_hash(UPPER(TRIM(s.po_no))) || '~' || dv_hash(UPPER(TRIM(s.product_code))) || '~' || dv_hash(UPPER(TRIM(s.supplier_code))) || '~' || dv_hash(UPPER(TRIM(s.section_code)))), s.batch_load_dts, dv_hash(s.qty || '~' || s.cost_price || '~' || s.purchase_date), s.qty, s.cost_price, s.purchase_date, s.record_source
FROM stg_purchases s
WHERE s.record_source = :record_source
  AND NOT EXISTS (
    SELECT 1 FROM (
        SELECT t.hashdiff AS latest_hashdiff FROM purchase_line_sat t
        WHERE t.purchase_line_link_key = dv_hash(dv_hash(UPPER(TRIM(s.po_no))) || '~' || dv_hash(UPPER(TRIM(s.product_code))) || '~' || dv_hash(UPPER(TRIM(s.supplier_code))) || '~' || dv_hash(UPPER(TRIM(s.section_code)))) AND t.record_source = s.record_source
        ORDER BY t.load_dts DESC LIMIT 1
    ) latest WHERE latest.latest_hashdiff = dv_hash(s.qty || '~' || s.cost_price || '~' || s.purchase_date)
  );

-- sale_header_sat (satellite)
INSERT INTO sale_header_sat (sale_hub_key, load_dts, hashdiff, store_code, sale_date, channel, payment_mode, record_source)
SELECT DISTINCT dv_hash(UPPER(TRIM(s.invoice_no))), s.batch_load_dts, dv_hash(s.store_code || '~' || s.sale_date || '~' || s.channel || '~' || s.payment_mode), s.store_code, s.sale_date, s.channel, s.payment_mode, s.record_source
FROM stg_sales s
WHERE s.record_source = :record_source
  AND NOT EXISTS (
    SELECT 1 FROM (
        SELECT t.hashdiff AS latest_hashdiff FROM sale_header_sat t
        WHERE t.sale_hub_key = dv_hash(UPPER(TRIM(s.invoice_no))) AND t.record_source = s.record_source
        ORDER BY t.load_dts DESC LIMIT 1
    ) latest WHERE latest.latest_hashdiff = dv_hash(s.store_code || '~' || s.sale_date || '~' || s.channel || '~' || s.payment_mode)
  );

-- sale_hub (hub)
INSERT INTO sale_hub (sale_hub_key, invoice_no, load_dts, record_source)
SELECT DISTINCT dv_hash(UPPER(TRIM(s.invoice_no))), UPPER(TRIM(s.invoice_no)), s.batch_load_dts, s.record_source
FROM stg_sales s
WHERE NOT EXISTS (SELECT 1 FROM sale_hub h WHERE h.sale_hub_key = dv_hash(UPPER(TRIM(s.invoice_no))));

-- sale_line_link (link)
INSERT INTO sale_line_link (sale_line_link_key, sale_hub_key, product_hub_key, section_hub_key, customer_hub_key, load_dts, record_source)
SELECT DISTINCT dv_hash(dv_hash(UPPER(TRIM(s.invoice_no))) || '~' || dv_hash(UPPER(TRIM(s.product_code))) || '~' || dv_hash(UPPER(TRIM(s.section_code))) || '~' || dv_hash(UPPER(TRIM(s.customer_code)))), dv_hash(UPPER(TRIM(s.invoice_no))), dv_hash(UPPER(TRIM(s.product_code))), dv_hash(UPPER(TRIM(s.section_code))), dv_hash(UPPER(TRIM(s.customer_code))), s.batch_load_dts, s.record_source
FROM stg_sales s
WHERE NOT EXISTS (SELECT 1 FROM sale_line_link l WHERE l.sale_line_link_key = dv_hash(dv_hash(UPPER(TRIM(s.invoice_no))) || '~' || dv_hash(UPPER(TRIM(s.product_code))) || '~' || dv_hash(UPPER(TRIM(s.section_code))) || '~' || dv_hash(UPPER(TRIM(s.customer_code)))));

-- sale_line_sat (satellite)
INSERT INTO sale_line_sat (sale_line_link_key, load_dts, hashdiff, qty, unit_price, discount_pct, line_amount, record_source)
SELECT DISTINCT dv_hash(dv_hash(UPPER(TRIM(s.invoice_no))) || '~' || dv_hash(UPPER(TRIM(s.product_code))) || '~' || dv_hash(UPPER(TRIM(s.section_code))) || '~' || dv_hash(UPPER(TRIM(s.customer_code)))), s.batch_load_dts, dv_hash(s.qty || '~' || s.unit_price || '~' || s.discount_pct || '~' || s.line_amount), s.qty, s.unit_price, s.discount_pct, s.line_amount, s.record_source
FROM stg_sales s
WHERE s.record_source = :record_source
  AND NOT EXISTS (
    SELECT 1 FROM (
        SELECT t.hashdiff AS latest_hashdiff FROM sale_line_sat t
        WHERE t.sale_line_link_key = dv_hash(dv_hash(UPPER(TRIM(s.invoice_no))) || '~' || dv_hash(UPPER(TRIM(s.product_code))) || '~' || dv_hash(UPPER(TRIM(s.section_code))) || '~' || dv_hash(UPPER(TRIM(s.customer_code)))) AND t.record_source = s.record_source
        ORDER BY t.load_dts DESC LIMIT 1
    ) latest WHERE latest.latest_hashdiff = dv_hash(s.qty || '~' || s.unit_price || '~' || s.discount_pct || '~' || s.line_amount)
  );

-- section_hub (hub)
INSERT INTO section_hub (section_hub_key, section_code, load_dts, record_source)
SELECT DISTINCT dv_hash(UPPER(TRIM(s.section_code))), UPPER(TRIM(s.section_code)), s.batch_load_dts, s.record_source
FROM stg_sections s
WHERE NOT EXISTS (SELECT 1 FROM section_hub h WHERE h.section_hub_key = dv_hash(UPPER(TRIM(s.section_code))));

-- section_sat (satellite)
INSERT INTO section_sat (section_hub_key, load_dts, hashdiff, floor, department, section_name, record_source)
SELECT DISTINCT dv_hash(UPPER(TRIM(s.section_code))), s.batch_load_dts, dv_hash(s.floor || '~' || s.department || '~' || s.section_name), s.floor, s.department, s.section_name, s.record_source
FROM stg_sections s
WHERE s.record_source = :record_source
  AND NOT EXISTS (
    SELECT 1 FROM (
        SELECT t.hashdiff AS latest_hashdiff FROM section_sat t
        WHERE t.section_hub_key = dv_hash(UPPER(TRIM(s.section_code))) AND t.record_source = s.record_source
        ORDER BY t.load_dts DESC LIMIT 1
    ) latest WHERE latest.latest_hashdiff = dv_hash(s.floor || '~' || s.department || '~' || s.section_name)
  );

-- section_store_link (link)
INSERT INTO section_store_link (section_store_link_key, section_hub_key, store_hub_key, load_dts, record_source)
SELECT DISTINCT dv_hash(dv_hash(UPPER(TRIM(s.section_code))) || '~' || dv_hash(UPPER(TRIM(s.store_code)))), dv_hash(UPPER(TRIM(s.section_code))), dv_hash(UPPER(TRIM(s.store_code))), s.batch_load_dts, s.record_source
FROM stg_sections s
WHERE NOT EXISTS (SELECT 1 FROM section_store_link l WHERE l.section_store_link_key = dv_hash(dv_hash(UPPER(TRIM(s.section_code))) || '~' || dv_hash(UPPER(TRIM(s.store_code)))));

-- stock_link (link)
INSERT INTO stock_link (stock_link_key, product_hub_key, section_hub_key, load_dts, record_source)
SELECT DISTINCT dv_hash(dv_hash(UPPER(TRIM(s.product_code))) || '~' || dv_hash(UPPER(TRIM(s.section_code)))), dv_hash(UPPER(TRIM(s.product_code))), dv_hash(UPPER(TRIM(s.section_code))), s.batch_load_dts, s.record_source
FROM stg_inventory s
WHERE NOT EXISTS (SELECT 1 FROM stock_link l WHERE l.stock_link_key = dv_hash(dv_hash(UPPER(TRIM(s.product_code))) || '~' || dv_hash(UPPER(TRIM(s.section_code)))));

-- store_hub (hub)
INSERT INTO store_hub (store_hub_key, store_code, load_dts, record_source)
SELECT DISTINCT dv_hash(UPPER(TRIM(s.store_code))), UPPER(TRIM(s.store_code)), s.batch_load_dts, s.record_source
FROM stg_stores s
WHERE NOT EXISTS (SELECT 1 FROM store_hub h WHERE h.store_hub_key = dv_hash(UPPER(TRIM(s.store_code))));

-- store_sat (satellite)
INSERT INTO store_sat (store_hub_key, load_dts, hashdiff, store_name, city, store_type, record_source)
SELECT DISTINCT dv_hash(UPPER(TRIM(s.store_code))), s.batch_load_dts, dv_hash(s.store_name || '~' || s.city || '~' || s.store_type), s.store_name, s.city, s.store_type, s.record_source
FROM stg_stores s
WHERE s.record_source = :record_source
  AND NOT EXISTS (
    SELECT 1 FROM (
        SELECT t.hashdiff AS latest_hashdiff FROM store_sat t
        WHERE t.store_hub_key = dv_hash(UPPER(TRIM(s.store_code))) AND t.record_source = s.record_source
        ORDER BY t.load_dts DESC LIMIT 1
    ) latest WHERE latest.latest_hashdiff = dv_hash(s.store_name || '~' || s.city || '~' || s.store_type)
  );

-- supplier_hub (hub)
INSERT INTO supplier_hub (supplier_hub_key, supplier_code, load_dts, record_source)
SELECT DISTINCT dv_hash(UPPER(TRIM(s.supplier_code))), UPPER(TRIM(s.supplier_code)), s.batch_load_dts, s.record_source
FROM stg_suppliers s
WHERE NOT EXISTS (SELECT 1 FROM supplier_hub h WHERE h.supplier_hub_key = dv_hash(UPPER(TRIM(s.supplier_code))));

-- supplier_sat (satellite)
INSERT INTO supplier_sat (supplier_hub_key, load_dts, hashdiff, supplier_name, city, record_source)
SELECT DISTINCT dv_hash(UPPER(TRIM(s.supplier_code))), s.batch_load_dts, dv_hash(s.supplier_name || '~' || s.city), s.supplier_name, s.city, s.record_source
FROM stg_suppliers s
WHERE s.record_source = :record_source
  AND NOT EXISTS (
    SELECT 1 FROM (
        SELECT t.hashdiff AS latest_hashdiff FROM supplier_sat t
        WHERE t.supplier_hub_key = dv_hash(UPPER(TRIM(s.supplier_code))) AND t.record_source = s.record_source
        ORDER BY t.load_dts DESC LIMIT 1
    ) latest WHERE latest.latest_hashdiff = dv_hash(s.supplier_name || '~' || s.city)
  );

