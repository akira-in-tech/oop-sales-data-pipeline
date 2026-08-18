-- Analytics queries against the star schema.
-- Run with: docker compose exec -T postgres psql -U postgres -d sales_db < sql/analytics.sql
-- (or open in DBeaver and run each block individually).

-- 1. How much revenue did we make each day?
-- Sums net_sales per order_date, highest-revenue day first.
SELECT
    order_date,
    SUM(net_sales) AS daily_revenue
FROM fact_sales
GROUP BY order_date
ORDER BY daily_revenue DESC;

-- 2. Which products generated the most revenue?
-- Joins fact_sales to dim_products so we can show the product name, not just its id.
SELECT
    p.product_id,
    p.name,
    SUM(f.net_sales) AS total_revenue
FROM fact_sales f
JOIN dim_products p ON p.product_id = f.product_id
GROUP BY p.product_id, p.name
ORDER BY total_revenue DESC;

-- 3. Which regions had the highest sales?
-- region lives on dim_customers, so we join fact_sales -> dim_customers and group by region.
SELECT
    c.region,
    SUM(f.net_sales) AS total_revenue
FROM fact_sales f
JOIN dim_customers c ON c.customer_id = f.customer_id
GROUP BY c.region
ORDER BY total_revenue DESC;

-- 4. Which customer has the highest lifetime value?
-- Full ranked list rather than just the top row, so the ranking itself is visible;
-- the first row is the answer.
SELECT
    c.customer_id,
    c.name,
    SUM(f.net_sales) AS lifetime_value
FROM fact_sales f
JOIN dim_customers c ON c.customer_id = f.customer_id
GROUP BY c.customer_id, c.name
ORDER BY lifetime_value DESC;

-- 5. Which raw records failed validation?
-- Ordered by row_number (the order they appeared in the source CSV) rather than by
-- any revenue measure -- every rejection matters equally, so "most important first"
-- here just means "in the order a reviewer would scan the original file".
SELECT
    row_number,
    order_id,
    order_date,
    customer_id,
    product_id,
    quantity,
    unit_price,
    discount_rate,
    rejection_reason
FROM etl_rejected_sales
ORDER BY row_number;
