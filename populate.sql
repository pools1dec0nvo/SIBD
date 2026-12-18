
-- SIBD Project 2026/2027 - Part 2
-- populate.sql

BEGIN;
-- 1. CUSTOMERS
INSERT INTO customer (cust_no, name, email, phone, address) VALUES
(1, 'Joao Timoteo', 'joao.timoteo@gmail.pt',
    '954758637', 'Rua Salgueiro Maia 15, Lisboa'),
(2, 'Tiago Carvalho', 'tiago.carvalho@gmail.pt',
    '978235960', 'Rua Fernando Pessoa 4, Porto'),
(3, 'Nicolas Castro', 'nicolas.castro@gmail.pt',
    '946782561', 'Rua Cesario Verde 10, Faro');


-- 2. PRODUCTS
INSERT INTO product (sku, name, description, price, ean) VALUES
('P1', 'Headphones', 'Wireless headphones', 80.00, '5601234567890'),
('P2', 'USB Cable', 'USB-C cable 1m', 20.00, '5601234567891'),
('P3', 'Backpack', 'Waterproof backpack', 55.50, NULL),
('P4', 'Notebook', 'A5 notebook', 10.00, NULL);


-- 3. EMPLOYEES
INSERT INTO employee (ssn, tin, name, bdate) VALUES
('1111', '2001', 'Carlos Pinto', DATE '1990-05-10'),
('2222', '2002', 'Marta Lopes', DATE '1988-09-20'),
('3333', '2003', 'Joao Reis', DATE '1995-02-14');


-- 4. DEPARTMENTS
INSERT INTO department (name) VALUES
('Logistics'),
('Sales');


-- 5. WORKPLACES
INSERT INTO workplace (address, lat, long) VALUES
('Escritorio 10, Lisboa', 38.720000, -9.150000),
('Armazem Norte, Loures', 38.800000, -9.200000),
('Armazem Sul, Porto', 41.100000, -8.600000);


-- 6. WORKPLACE SPECIALIZATIONS
INSERT INTO office (address) VALUES
('Escritorio 10, Lisboa');

INSERT INTO warehouse (address) VALUES
('Armazem Norte, Loures'),
('Armazem Sul, Porto');


-- 7. EMPLOYEE WORK RELATIONSHIPS
INSERT INTO works (ssn, name, address) VALUES
('1111', 'Logistics', 'Armazem Norte, Loures'),
('2222', 'Logistics', 'Armazem Norte, Loures'),
('2222', 'Sales', 'Escritorio 10, Lisboa'),
('3333', 'Sales', 'Escritorio 10, Lisboa');


-- 8. SUPPLIERS
-- A Parte 2 associa diretamente um produto a cada fornecedor.
-- Os quatro registos preservam os quatro contratos da Parte 1.
INSERT INTO supplier (tin, name, address, sku, date) VALUES
('45281', 'TechSupply', 'Zona Industrial 1, Setubal',
    'P1', DATE '2025-01-01'),
('45282', 'TechSupply', 'Zona Industrial 1, Setubal',
    'P2', DATE '2025-02-01'),
('26843', 'PaperCo', 'Zona Industrial 2, Braga',
    'P3', DATE '2025-03-01'),
('26844', 'PaperCo', 'Zona Industrial 2, Braga',
    'P4', DATE '2025-04-01');


-- 9. DELIVERIES
INSERT INTO delivery (address, tin) VALUES
('Armazem Norte, Loures', '45281'),
('Armazem Norte, Loures', '45282'),
('Armazem Sul, Porto', '45282'),
('Armazem Sul, Porto', '26843'),
('Armazem Sul, Porto', '26844');


-- 10. ORDERS
INSERT INTO "order" (order_no, cust_no, date) VALUES
(1, 1, DATE '2026-01-10'),
(2, 2, DATE '2026-01-15'),
(3, 3, DATE '2026-03-05'),
(4, 1, DATE '2025-12-20'),
(5, 2, DATE '2026-04-01'),
(6, 3, DATE '2026-06-12');


-- 11. ORDER CONTENTS
INSERT INTO contains (order_no, sku, qty) VALUES
(1, 'P1', 1),
(1, 'P2', 2),
(2, 'P2', 3),
(3, 'P3', 1),
(4, 'P1', 1),
(5, 'P4', 2),
(6, 'P2', 1);


-- 12. SALES AND PAYMENTS
-- Orders 1, 2, 3 and 4 become sales and are paid.
-- Orders 5 and 6 remain unpaid (different months).
INSERT INTO sale (order_no) VALUES
(1),
(2),
(3),
(4);

INSERT INTO pay (order_no, cust_no) VALUES
(1, 1),
(2, 2),
(3, 3),
(4, 1);


-- 13. EMPLOYEES PROCESSING ORDERS
-- Carlos processes all orders placed in 2026,
-- ensuring a non-empty result for Q2.
INSERT INTO process (ssn, order_no) VALUES
('1111', 1),
('1111', 2),
('1111', 3),
('1111', 5),
('1111', 6),
('2222', 2),
('3333', 3);

COMMIT;