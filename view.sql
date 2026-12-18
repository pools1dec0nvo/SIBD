
-- SIBD Project 2026/2027 - Part 2
-- view.sql

CREATE OR REPLACE VIEW product_sales
    (sku, order_no, qty, total_price,
     year, month, day_of_month, day_of_week, city)
AS
SELECT
    co.sku,
    co.order_no,
    co.qty,
    co.qty * p.price AS total_price,
    EXTRACT(YEAR FROM o.date) AS year,
    EXTRACT(MONTH FROM o.date) AS month,
    EXTRACT(DAY FROM o.date) AS day_of_month,
    EXTRACT(ISODOW FROM o.date) AS day_of_week,
    TRIM(SUBSTRING(
        c.address FROM POSITION(',' IN c.address) + 1
    )) AS city
FROM contains co
JOIN "order" o
    ON co.order_no = o.order_no
JOIN pay pa
    ON o.order_no = pa.order_no
JOIN product p
    ON co.sku = p.sku
JOIN customer c
    ON o.cust_no = c.cust_no;
