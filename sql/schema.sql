-- Star schema for the sales pipeline.
-- dim_* tables describe business entities; fact_sales stores measurable sales events.
-- stg_sales holds validated rows before/alongside the fact load; etl_rejected_sales is
-- an audit trail of raw rows that failed validation. Business rules (quantity > 0, etc.)
-- are enforced once, in SalesDataValidator -- not duplicated here as CHECK constraints.

CREATE TABLE IF NOT EXISTS dim_customers (
    customer_id VARCHAR(20) PRIMARY KEY,
    name        VARCHAR(200) NOT NULL,
    email       VARCHAR(200) NOT NULL,
    region      VARCHAR(50) NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_products (
    product_id  VARCHAR(20) PRIMARY KEY,
    name        VARCHAR(200) NOT NULL,
    category    VARCHAR(100) NOT NULL
);

CREATE TABLE IF NOT EXISTS stg_sales (
    order_id        INTEGER PRIMARY KEY,
    order_date      DATE NOT NULL,
    customer_id     VARCHAR(20) NOT NULL,
    product_id      VARCHAR(20) NOT NULL,
    quantity        INTEGER NOT NULL,
    unit_price      NUMERIC(12, 2) NOT NULL,
    discount_rate   NUMERIC(5, 4) NOT NULL
);

CREATE TABLE IF NOT EXISTS fact_sales (
    order_id            INTEGER PRIMARY KEY,
    order_date          DATE NOT NULL,
    customer_id         VARCHAR(20) NOT NULL REFERENCES dim_customers (customer_id),
    product_id          VARCHAR(20) NOT NULL REFERENCES dim_products (product_id),
    quantity             INTEGER NOT NULL,
    unit_price           NUMERIC(12, 2) NOT NULL,
    discount_rate        NUMERIC(5, 4) NOT NULL,
    gross_sales          NUMERIC(12, 2) NOT NULL,
    discount_amount      NUMERIC(12, 2) NOT NULL,
    net_sales            NUMERIC(12, 2) NOT NULL
);

-- No natural key: a rejected row's order_id may itself be missing, non-numeric, or a
-- duplicate, so it can't be the primary key. A surrogate id is a necessity here, not
-- an added complexity.
CREATE TABLE IF NOT EXISTS etl_rejected_sales (
    id                  SERIAL PRIMARY KEY,
    row_number          INTEGER,
    order_id            VARCHAR(50),
    order_date          VARCHAR(50),
    customer_id         VARCHAR(50),
    product_id          VARCHAR(50),
    quantity            VARCHAR(50),
    unit_price          VARCHAR(50),
    discount_rate       VARCHAR(50),
    rejection_reason    TEXT NOT NULL,
    rejected_at         TIMESTAMP NOT NULL DEFAULT now()
);
