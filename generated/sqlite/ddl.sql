-- Generated DDL (sqlite) -- source of truth: mapping/specs/*.yaml

-- customer_hub (hub)
CREATE TABLE IF NOT EXISTS customer_hub (
    customer_hub_key TEXT,
    customer_code TEXT,
    load_dts TEXT,
    record_source TEXT,
    PRIMARY KEY (customer_hub_key)
);

-- customer_sat (satellite)
CREATE TABLE IF NOT EXISTS customer_sat (
    customer_hub_key TEXT,
    load_dts TEXT,
    hashdiff TEXT,
    customer_name TEXT,
    customer_type TEXT,
    city TEXT,
    record_source TEXT,
    PRIMARY KEY (customer_hub_key, load_dts, record_source)
);

-- inventory_stock_sat (satellite)
CREATE TABLE IF NOT EXISTS inventory_stock_sat (
    stock_link_key TEXT,
    load_dts TEXT,
    hashdiff TEXT,
    as_of_date TEXT,
    qty_on_hand INTEGER,
    reorder_level INTEGER,
    record_source TEXT,
    PRIMARY KEY (stock_link_key, load_dts, record_source)
);

-- product_attribute_sat (satellite)
CREATE TABLE IF NOT EXISTS product_attribute_sat (
    product_hub_key TEXT,
    load_dts TEXT,
    hashdiff TEXT,
    category TEXT,
    subcategory TEXT,
    brand TEXT,
    size TEXT,
    color TEXT,
    gender_segment TEXT,
    season TEXT,
    record_source TEXT,
    PRIMARY KEY (product_hub_key, load_dts, record_source)
);

-- product_hub (hub)
CREATE TABLE IF NOT EXISTS product_hub (
    product_hub_key TEXT,
    product_code TEXT,
    load_dts TEXT,
    record_source TEXT,
    PRIMARY KEY (product_hub_key)
);

-- product_price_sat (satellite)
CREATE TABLE IF NOT EXISTS product_price_sat (
    product_hub_key TEXT,
    load_dts TEXT,
    hashdiff TEXT,
    cost_price NUMERIC,
    mrp NUMERIC,
    selling_price NUMERIC,
    record_source TEXT,
    PRIMARY KEY (product_hub_key, load_dts, record_source)
);

-- purchase_hub (hub)
CREATE TABLE IF NOT EXISTS purchase_hub (
    purchase_hub_key TEXT,
    po_no TEXT,
    load_dts TEXT,
    record_source TEXT,
    PRIMARY KEY (purchase_hub_key)
);

-- purchase_line_link (link)
CREATE TABLE IF NOT EXISTS purchase_line_link (
    purchase_line_link_key TEXT,
    purchase_hub_key TEXT,
    product_hub_key TEXT,
    supplier_hub_key TEXT,
    section_hub_key TEXT,
    load_dts TEXT,
    record_source TEXT,
    PRIMARY KEY (purchase_line_link_key)
);

-- purchase_line_sat (satellite)
CREATE TABLE IF NOT EXISTS purchase_line_sat (
    purchase_line_link_key TEXT,
    load_dts TEXT,
    hashdiff TEXT,
    qty INTEGER,
    cost_price NUMERIC,
    purchase_date TEXT,
    record_source TEXT,
    PRIMARY KEY (purchase_line_link_key, load_dts, record_source)
);

-- sale_header_sat (satellite)
CREATE TABLE IF NOT EXISTS sale_header_sat (
    sale_hub_key TEXT,
    load_dts TEXT,
    hashdiff TEXT,
    store_code TEXT,
    sale_date TEXT,
    channel TEXT,
    payment_mode TEXT,
    record_source TEXT,
    PRIMARY KEY (sale_hub_key, load_dts, record_source)
);

-- sale_hub (hub)
CREATE TABLE IF NOT EXISTS sale_hub (
    sale_hub_key TEXT,
    invoice_no TEXT,
    load_dts TEXT,
    record_source TEXT,
    PRIMARY KEY (sale_hub_key)
);

-- sale_line_link (link)
CREATE TABLE IF NOT EXISTS sale_line_link (
    sale_line_link_key TEXT,
    sale_hub_key TEXT,
    product_hub_key TEXT,
    section_hub_key TEXT,
    customer_hub_key TEXT,
    load_dts TEXT,
    record_source TEXT,
    PRIMARY KEY (sale_line_link_key)
);

-- sale_line_sat (satellite)
CREATE TABLE IF NOT EXISTS sale_line_sat (
    sale_line_link_key TEXT,
    load_dts TEXT,
    hashdiff TEXT,
    qty INTEGER,
    unit_price NUMERIC,
    discount_pct NUMERIC,
    line_amount NUMERIC,
    record_source TEXT,
    PRIMARY KEY (sale_line_link_key, load_dts, record_source)
);

-- section_hub (hub)
CREATE TABLE IF NOT EXISTS section_hub (
    section_hub_key TEXT,
    section_code TEXT,
    load_dts TEXT,
    record_source TEXT,
    PRIMARY KEY (section_hub_key)
);

-- section_sat (satellite)
CREATE TABLE IF NOT EXISTS section_sat (
    section_hub_key TEXT,
    load_dts TEXT,
    hashdiff TEXT,
    floor TEXT,
    department TEXT,
    section_name TEXT,
    record_source TEXT,
    PRIMARY KEY (section_hub_key, load_dts, record_source)
);

-- section_store_link (link)
CREATE TABLE IF NOT EXISTS section_store_link (
    section_store_link_key TEXT,
    section_hub_key TEXT,
    store_hub_key TEXT,
    load_dts TEXT,
    record_source TEXT,
    PRIMARY KEY (section_store_link_key)
);

-- stock_link (link)
CREATE TABLE IF NOT EXISTS stock_link (
    stock_link_key TEXT,
    product_hub_key TEXT,
    section_hub_key TEXT,
    load_dts TEXT,
    record_source TEXT,
    PRIMARY KEY (stock_link_key)
);

-- store_hub (hub)
CREATE TABLE IF NOT EXISTS store_hub (
    store_hub_key TEXT,
    store_code TEXT,
    load_dts TEXT,
    record_source TEXT,
    PRIMARY KEY (store_hub_key)
);

-- store_sat (satellite)
CREATE TABLE IF NOT EXISTS store_sat (
    store_hub_key TEXT,
    load_dts TEXT,
    hashdiff TEXT,
    store_name TEXT,
    city TEXT,
    store_type TEXT,
    record_source TEXT,
    PRIMARY KEY (store_hub_key, load_dts, record_source)
);

-- supplier_hub (hub)
CREATE TABLE IF NOT EXISTS supplier_hub (
    supplier_hub_key TEXT,
    supplier_code TEXT,
    load_dts TEXT,
    record_source TEXT,
    PRIMARY KEY (supplier_hub_key)
);

-- supplier_sat (satellite)
CREATE TABLE IF NOT EXISTS supplier_sat (
    supplier_hub_key TEXT,
    load_dts TEXT,
    hashdiff TEXT,
    supplier_name TEXT,
    city TEXT,
    record_source TEXT,
    PRIMARY KEY (supplier_hub_key, load_dts, record_source)
);

