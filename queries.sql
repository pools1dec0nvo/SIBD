
-- ============================================================
-- SIBD 2026/2027 - Project Assignment Part 2
-- Advanced SQL Queries
-- ============================================================


-- Q1. Customers with the highest total value of paid orders

SELECT c.cust_no, c.name
FROM customer c
JOIN "order" o ON c.cust_no = o.cust_no
JOIN pay pa ON o.order_no = pa.order_no
JOIN contains co ON o.order_no = co.order_no
JOIN product p ON co.sku = p.sku
GROUP BY c.cust_no, c.name
HAVING SUM(co.qty * p.price) >= ALL (
    SELECT SUM(co2.qty * p2.price)
    FROM "order" o2
    JOIN pay pa2 ON o2.order_no = pa2.order_no
    JOIN contains co2 ON o2.order_no = co2.order_no
    JOIN product p2 ON co2.sku = p2.sku
    GROUP BY o2.cust_no
);


-- Q2. Employees who processed orders on every day
-- in 2026 on which at least one order was placed

SELECT e.name
FROM employee e
WHERE NOT EXISTS (
    SELECT DISTINCT o.date
    FROM "order" o
    WHERE o.date >= DATE '2026-01-01'
      AND o.date < DATE '2027-01-01'
      AND NOT EXISTS (
          SELECT *
          FROM process pr
          JOIN "order" processed_order
            ON processed_order.order_no = pr.order_no
          WHERE pr.ssn = e.ssn
            AND processed_order.date = o.date
      )
);


-- Q3. Number of orders placed but not paid for
-- in each month of 2026

SELECT EXTRACT(MONTH FROM o.date) AS month,
       COUNT(*) AS unpaid_orders
FROM "order" o
WHERE o.date >= DATE '2026-01-01'
  AND o.date < DATE '2027-01-01'
  AND NOT EXISTS (
      SELECT *
      FROM pay pa
      WHERE pa.order_no = o.order_no
  )
GROUP BY EXTRACT(MONTH FROM o.date)
ORDER BY month;
