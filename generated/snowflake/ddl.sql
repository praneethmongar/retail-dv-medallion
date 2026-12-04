-- Generated DDL (snowflake) -- source of truth: mapping/specs/*.yaml

-- customer_hub (hub)
CREATE TABLE IF NOT EXISTS customer_hub (
    customer_hub_key VARCHAR(32),
    customer_code VARCHAR,
    load_dts TIMESTAMP_NTZ,
    record_source VARCHAR,
    PRIMARY KEY (customer_hub_key)
);

-- customer_sat (satellite)
CREATE TABLE IF NOT EXISTS customer_sat (
    customer_hub_key VARCHAR(32),
    load_dts TIMESTAMP_NTZ,
    hashdiff VARCHAR(32),
    customer_name VARCHAR,
    customer_type VARCHAR,
    city VARCHAR,
    record_source VARCHAR,
    PRIMARY KEY (customer_hub_key, load_dts, record_source)
);

-- inventory_stock_sat (satellite)
CREATE TABLE IF NOT EXISTS inventory_stock_sat (
    stock_link_key VARCHAR(32),
    load_dts TIMESTAMP_NTZ,
    hashdiff VARCHAR(32),
    as_of_date VARCHAR,
    qty_on_hand NUMBER(38,0),
    reorder_level NUMBER(38,0),
    record_source VARCHAR,
    PRIMARY KEY (stock_link_key, load_dts, record_source)
);

-- product_attribute_sat (satellite)
CREATE TABLE IF NOT EXISTS product_attribute_sat (
    product_hub_key VARCHAR(32),
    load_dts TIMESTAMP_NTZ,
    hashdiff VARCHAR(32),
    category VARCHAR,
    subcategory VARCHAR,
    brand VARCHAR,
    size VARCHAR,
    color VARCHAR,
    gender_segment VARCHAR,
    season VARCHAR,
    record_source VARCHAR,
    PRIMARY KEY (product_hub_key, load_dts, record_source)
);

-- product_hub (hub)
CREATE TABLE IF NOT EXISTS product_hub (
    product_hub_key VARCHAR(32),
    product_code VARCHAR,
    load_dts TIMESTAMP_NTZ,
    record_source VARCHAR,
    PRIMARY KEY (product_hub_key)
);

-- product_price_sat (satellite)
CREATE TABLE IF NOT EXISTS product_price_sat (
    product_hub_key VARCHAR(32),
    load_dts TIMESTAMP_NTZ,
    hashdiff VARCHAR(32),
    cost_price NUMBER(18,2),
    mrp NUMBER(18,2),
    selling_price NUMBER(18,2),
    record_source VARCHAR,
    PRIMARY KEY (product_hub_key, load_dts, record_source)
);

-- purchase_hub (hub)
CREATE TABLE IF NOT EXISTS purchase_hub (
    purchase_hub_key VARCHAR(32),
    po_no VARCHAR,
    load_dts TIMESTAMP_NTZ,
    record_source VARCHAR,
    PRIMARY KEY (purchase_hub_key)
);

-- purchase_line_link (link)
CREATE TABLE IF NOT EXISTS purchase_line_link (
    purchase_line_link_key VARCHAR(32),
    purchase_hub_key VARCHAR(32),
    product_hub_key VARCHAR(32),
    supplier_hub_key VARCHAR(32),
    section_hub_key VARCHAR(32),
    load_dts TIMESTAMP_NTZ,
    record_source VARCHAR,
    PRIMARY KEY (purchase_line_link_key)
);

-- purchase_line_sat (satellite)
CREATE TABLE IF NOT EXISTS purchase_line_sat (
    purchase_line_link_key VARCHAR(32),
    load_dts TIMESTAMP_NTZ,
    hashdiff VARCHAR(32),
    qty NUMBER(38,0),
    cost_price NUMBER(18,2),
    purchase_date VARCHAR,
    record_source VARCHAR,
    PRIMARY KEY (purchase_line_link_key, load_dts, record_source)
);

-- sale_header_sat (satellite)
CREATE TABLE IF NOT EXISTS sale_header_sat (
    sale_hub_key VARCHAR(32),
    load_dts TIMESTAMP_NTZ,
    hashdiff VARCHAR(32),
    store_code VARCHAR,
    sale_date VARCHAR,
    channel VARCHAR,
    payment_mode VARCHAR,
    record_source VARCHAR,
    PRIMARY KEY (sale_hub_key, load_dts, record_source)
);

-- sale_hub (hub)
CREATE TABLE IF NOT EXISTS sale_hub (
    sale_hub_key VARCHAR(32),
    invoice_no VARCHAR,
    load_dts TIMESTAMP_NTZ,
    record_source VARCHAR,
    PRIMARY KEY (sale_hub_key)
);

-- sale_line_link (link)
CREATE TABLE IF NOT EXISTS sale_line_link (
    sale_line_link_key VARCHAR(32),
    sale_hub_key VARCHAR(32),
    product_hub_key VARCHAR(32),
    section_hub_key VARCHAR(32),
    customer_hub_key VARCHAR(32),
    load_dts TIMESTAMP_NTZ,
    record_source VARCHAR,
    PRIMARY KEY (sale_line_link_key)
);

-- sale_line_sat (satellite)
CREATE TABLE IF NOT EXISTS sale_line_sat (
    sale_line_link_key VARCHAR(32),
    load_dts TIMESTAMP_NTZ,
    hashdiff VARCHAR(32),
    qty NUMBER(38,0),
    unit_price NUMBER(18,2),
    discount_pct NUMBER(18,2),
    line_amount NUMBER(18,2),
    record_source VARCHAR,
    PRIMARY KEY (sale_line_link_key, load_dts, record_source)
);

-- section_hub (hub)
CREATE TABLE IF NOT EXISTS section_hub (
    section_hub_key VARCHAR(32),
    section_code VARCHAR,
    load_dts TIMESTAMP_NTZ,
    record_source VARCHAR,
    PRIMARY KEY (section_hub_key)
);

-- section_sat (satellite)
CREATE TABLE IF NOT EXISTS section_sat (
    section_hub_key VARCHAR(32),
    load_dts TIMESTAMP_NTZ,
    hashdiff VARCHAR(32),
    floor VARCHAR,
    department VARCHAR,
    section_name VARCHAR,
    record_source VARCHAR,
    PRIMARY KEY (section_hub_key, load_dts, record_source)
);

-- section_store_link (link)
CREATE TABLE IF NOT EXISTS section_store_link (
    section_store_link_key VARCHAR(32),
    section_hub_key VARCHAR(32),
    store_hub_key VARCHAR(32),
    load_dts TIMESTAMP_NTZ,
    record_source VARCHAR,
    PRIMARY KEY (section_store_link_key)
);

-- stock_link (link)
CREATE TABLE IF NOT EXISTS stock_link (
    stock_link_key VARCHAR(32),
    product_hub_key VARCHAR(32),
    section_hub_key VARCHAR(32),
    load_dts TIMESTAMP_NTZ,
    record_source VARCHAR,
    PRIMARY KEY (stock_link_key)
);

-- store_hub (hub)
CREATE TABLE IF NOT EXISTS store_hub (
    store_hub_key VARCHAR(32),
    store_code VARCHAR,
    load_dts TIMESTAMP_NTZ,
    record_source VARCHAR,
    PRIMARY KEY (store_hub_key)
);

-- store_sat (satellite)
CREATE TABLE IF NOT EXISTS store_sat (
    store_hub_key VARCHAR(32),
    load_dts TIMESTAMP_NTZ,
    hashdiff VARCHAR(32),
    store_name VARCHAR,
    city VARCHAR,
    store_type VARCHAR,
    record_source VARCHAR,
    PRIMARY KEY (store_hub_key, load_dts, record_source)
);

-- supplier_hub (hub)
CREATE TABLE IF NOT EXISTS supplier_hub (
    supplier_hub_key VARCHAR(32),
    supplier_code VARCHAR,
    load_dts TIMESTAMP_NTZ,
    record_source VARCHAR,
    PRIMARY KEY (supplier_hub_key)
);

-- supplier_sat (satellite)
CREATE TABLE IF NOT EXISTS supplier_sat (
    supplier_hub_key VARCHAR(32),
    load_dts TIMESTAMP_NTZ,
    hashdiff VARCHAR(32),
    supplier_name VARCHAR,
    city VARCHAR,
    record_source VARCHAR,
    PRIMARY KEY (supplier_hub_key, load_dts, record_source)
);

