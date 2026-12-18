
-- ============================================================
-- SIBD 2026/2027 - Project Assignment Part 2
-- Integrity Constraints
-- PostgreSQL / PLpgSQL
-- ============================================================


-- ============================================================
-- IC-1: Customers can only pay for the Sale of an Order
--       they have placed themselves
-- ============================================================

CREATE OR REPLACE FUNCTION check_payment_customer()
RETURNS TRIGGER AS
$$
BEGIN
    IF NEW.cust_no <> (
        SELECT o.cust_no
        FROM "order" o
        WHERE o.order_no = NEW.order_no
    ) THEN
        RAISE EXCEPTION
            'Customer % did not place order %',
            NEW.cust_no, NEW.order_no;
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER tg_check_payment_customer
BEFORE INSERT OR UPDATE ON pay
FOR EACH ROW
EXECUTE PROCEDURE check_payment_customer();


-- An order that was already paid cannot change its customer.

CREATE OR REPLACE FUNCTION check_order_customer_change()
RETURNS TRIGGER AS
$$
BEGIN
    IF EXISTS (
        SELECT 1
        FROM pay p
        WHERE p.order_no = NEW.order_no
          AND p.cust_no <> NEW.cust_no
    ) THEN
        RAISE EXCEPTION
            'Order % was paid by another customer',
            NEW.order_no;
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER tg_check_order_customer_change
BEFORE UPDATE OF cust_no ON "order"
FOR EACH ROW
EXECUTE PROCEDURE check_order_customer_change();


-- ============================================================
-- IC-5: No employee may be under 18 years of age
-- ============================================================

CREATE OR REPLACE FUNCTION check_employee_age()
RETURNS TRIGGER AS
$$
BEGIN
    IF NEW.bdate IS NOT NULL
       AND AGE(CURRENT_DATE, NEW.bdate) < INTERVAL '18 years' THEN
        RAISE EXCEPTION 'Employee must be at least 18 years old';
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER tg_check_employee_age
BEFORE INSERT OR UPDATE OF bdate ON employee
FOR EACH ROW
EXECUTE PROCEDURE check_employee_age();


-- ============================================================
-- IC-6: A workplace must be either an office or a warehouse,
--       but cannot be both
-- ============================================================

CREATE OR REPLACE FUNCTION check_workplace_type(
    workplace_address VARCHAR
)
RETURNS VOID AS
$$
DECLARE
    type_count INTEGER;
BEGIN
    IF EXISTS (
        SELECT 1
        FROM workplace
        WHERE address = workplace_address
    ) THEN

        SELECT
            (SELECT COUNT(*) FROM office
             WHERE address = workplace_address)
          + (SELECT COUNT(*) FROM warehouse
             WHERE address = workplace_address)
        INTO type_count;

        IF type_count <> 1 THEN
            RAISE EXCEPTION
                'Workplace % must be either an office or a warehouse, but not both',
                workplace_address;
        END IF;

    END IF;
END;
$$ LANGUAGE plpgsql;


CREATE OR REPLACE FUNCTION check_workplace_changes()
RETURNS TRIGGER AS
$$
BEGIN
    IF TG_TABLE_NAME = 'workplace' THEN

        IF TG_OP <> 'DELETE' THEN
            PERFORM check_workplace_type(NEW.address);
        END IF;

    ELSE

        IF TG_OP <> 'INSERT' THEN
            PERFORM check_workplace_type(OLD.address);
        END IF;

        IF TG_OP <> 'DELETE' THEN
            PERFORM check_workplace_type(NEW.address);
        END IF;

    END IF;

    RETURN NULL;
END;
$$ LANGUAGE plpgsql;


CREATE CONSTRAINT TRIGGER tg_check_workplace
AFTER INSERT OR UPDATE OR DELETE ON workplace
DEFERRABLE INITIALLY DEFERRED
FOR EACH ROW
EXECUTE PROCEDURE check_workplace_changes();


CREATE CONSTRAINT TRIGGER tg_check_office
AFTER INSERT OR UPDATE OR DELETE ON office
DEFERRABLE INITIALLY DEFERRED
FOR EACH ROW
EXECUTE PROCEDURE check_workplace_changes();


CREATE CONSTRAINT TRIGGER tg_check_warehouse
AFTER INSERT OR UPDATE OR DELETE ON warehouse
DEFERRABLE INITIALLY DEFERRED
FOR EACH ROW
EXECUTE PROCEDURE check_workplace_changes();


-- ============================================================
-- IC-7: Every order must appear in contains
-- ============================================================

CREATE OR REPLACE FUNCTION check_order_contains()
RETURNS TRIGGER AS
$$
DECLARE
    checked_order INTEGER;
BEGIN

    IF TG_TABLE_NAME = 'order' THEN

        IF TG_OP <> 'DELETE' THEN
            checked_order := NEW.order_no;

            IF EXISTS (
                SELECT 1
                FROM "order"
                WHERE order_no = checked_order
                  AND NOT EXISTS (
                      SELECT 1
                      FROM contains
                      WHERE contains.order_no = checked_order
                  )
            ) THEN
                RAISE EXCEPTION
                    'Order % must contain at least one product',
                    checked_order;
            END IF;
        END IF;

    ELSE

        IF TG_OP <> 'INSERT' THEN
            checked_order := OLD.order_no;

            IF EXISTS (
                SELECT 1
                FROM "order"
                WHERE order_no = checked_order
                  AND NOT EXISTS (
                      SELECT 1
                      FROM contains
                      WHERE contains.order_no = checked_order
                  )
            ) THEN
                RAISE EXCEPTION
                    'Order % must contain at least one product',
                    checked_order;
            END IF;
        END IF;

        IF TG_OP = 'UPDATE' THEN
            checked_order := NEW.order_no;

            IF EXISTS (
                SELECT 1
                FROM "order"
                WHERE order_no = checked_order
                  AND NOT EXISTS (
                      SELECT 1
                      FROM contains
                      WHERE contains.order_no = checked_order
                  )
            ) THEN
                RAISE EXCEPTION
                    'Order % must contain at least one product',
                    checked_order;
            END IF;
        END IF;

    END IF;

    RETURN NULL;
END;
$$ LANGUAGE plpgsql;


CREATE CONSTRAINT TRIGGER tg_check_order_contains
AFTER INSERT OR UPDATE ON "order"
DEFERRABLE INITIALLY DEFERRED
FOR EACH ROW
EXECUTE PROCEDURE check_order_contains();


CREATE CONSTRAINT TRIGGER tg_check_contains_order
AFTER UPDATE OR DELETE ON contains
DEFERRABLE INITIALLY DEFERRED
FOR EACH ROW
EXECUTE PROCEDURE check_order_contains();
