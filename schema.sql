
-- ============================================================
-- SIBD 2026/2027 - Project Assignment Part 2
-- Database Schema
-- PostgreSQL
-- ============================================================

-- 1. Remove existing tables

DROP TABLE IF EXISTS delivery;
DROP TABLE IF EXISTS contains;
DROP TABLE IF EXISTS supplier;
DROP TABLE IF EXISTS process;
DROP TABLE IF EXISTS works;
DROP TABLE IF EXISTS pay;
DROP TABLE IF EXISTS sale;
DROP TABLE IF EXISTS office;
DROP TABLE IF EXISTS warehouse;
DROP TABLE IF EXISTS product;
DROP TABLE IF EXISTS department;
DROP TABLE IF EXISTS workplace;
DROP TABLE IF EXISTS employee;
DROP TABLE IF EXISTS "order";
DROP TABLE IF EXISTS customer;


-- 2. Main entities

CREATE TABLE customer (
    cust_no INTEGER PRIMARY KEY,
    name VARCHAR(80) NOT NULL,
    email VARCHAR(254) UNIQUE NOT NULL,
    phone VARCHAR(15),
    address VARCHAR(255)
);

CREATE TABLE "order" (
    order_no INTEGER PRIMARY KEY,
    cust_no INTEGER NOT NULL,
    date DATE NOT NULL,

    FOREIGN KEY (cust_no)
        REFERENCES customer (cust_no)
);

CREATE TABLE employee (
    ssn VARCHAR(20) PRIMARY KEY,
    tin VARCHAR(20) UNIQUE NOT NULL,
    bdate DATE,
    name VARCHAR NOT NULL
);

CREATE TABLE department (
    name VARCHAR PRIMARY KEY
);

CREATE TABLE workplace (
    address VARCHAR PRIMARY KEY,
    lat NUMERIC(8, 6) NOT NULL,
    long NUMERIC(9, 6) NOT NULL,

    UNIQUE (lat, long)
);

CREATE TABLE product (
    sku VARCHAR(25) PRIMARY KEY,
    name VARCHAR(200) NOT NULL,
    description VARCHAR,
    price NUMERIC(10, 2) NOT NULL,
    ean NUMERIC(13) UNIQUE
);

CREATE TABLE supplier (
    tin VARCHAR(20) PRIMARY KEY,
    name VARCHAR(200),
    address VARCHAR(255),
    sku VARCHAR(25),
    date DATE,

    FOREIGN KEY (sku)
        REFERENCES product (sku)
);


-- 3. Workplace specializations

CREATE TABLE office (
    address VARCHAR(255) PRIMARY KEY,

    FOREIGN KEY (address)
        REFERENCES workplace (address)
);

CREATE TABLE warehouse (
    address VARCHAR(255) PRIMARY KEY,

    FOREIGN KEY (address)
        REFERENCES workplace (address)
);


-- 4. Relationships

CREATE TABLE sale (
    order_no INTEGER PRIMARY KEY,

    FOREIGN KEY (order_no)
        REFERENCES "order" (order_no)
);

CREATE TABLE pay (
    order_no INTEGER PRIMARY KEY,
    cust_no INTEGER NOT NULL,

    FOREIGN KEY (order_no)
        REFERENCES sale (order_no),

    FOREIGN KEY (cust_no)
        REFERENCES customer (cust_no)
);

CREATE TABLE process (
    ssn VARCHAR(20),
    order_no INTEGER,

    PRIMARY KEY (ssn, order_no),

    FOREIGN KEY (ssn)
        REFERENCES employee (ssn),

    FOREIGN KEY (order_no)
        REFERENCES "order" (order_no)
);

CREATE TABLE works (
    ssn VARCHAR(20),
    name VARCHAR,
    address VARCHAR(255),

    PRIMARY KEY (ssn, name, address),

    FOREIGN KEY (ssn)
        REFERENCES employee (ssn),

    FOREIGN KEY (name)
        REFERENCES department (name),

    FOREIGN KEY (address)
        REFERENCES workplace (address)
);

CREATE TABLE contains (
    order_no INTEGER,
    sku VARCHAR(25),
    qty INTEGER,

    PRIMARY KEY (order_no, sku),

    FOREIGN KEY (order_no)
        REFERENCES "order" (order_no),

    FOREIGN KEY (sku)
        REFERENCES product (sku)
);

CREATE TABLE delivery (
    address VARCHAR(255),
    tin VARCHAR(20),

    PRIMARY KEY (address, tin),

    FOREIGN KEY (address)
        REFERENCES warehouse (address),

    FOREIGN KEY (tin)
        REFERENCES supplier (tin)
);


-- 5. Integrity constraints

-- Implemented directly in this file:
-- IC-2: Unique customer e-mails (UNIQUE on customer.email).
-- IC-3: Unique employee and supplier TINs (UNIQUE / PRIMARY KEY).
-- IC-4: Unique workplace (lat, long) pairs (UNIQUE on workplace).

-- Implemented in ICs.sql (triggers and stored procedures):
-- IC-1: Customers can only pay for their own orders.
-- IC-5: No employee under 18 years of age.
-- IC-6: A workplace must be either an office or a warehouse,
--       but cannot be both (Appendix A comment).
-- IC-7: Every order must appear in contains (Appendix A comment).
