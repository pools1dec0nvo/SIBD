
import os
import psycopg2


def get_connection():
    """
    Establish a connection to the PostgreSQL database.
    """
    return psycopg2.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        database=os.environ.get("DB_NAME", "project_sibd"),
        user=os.environ.get("DB_USER", "sibd_user"),
        password=os.environ.get("DB_PASSWORD"),
        port=os.environ.get("DB_PORT", "5432")
    )


def execute_query(query, params=None, fetch=False):
    """
    Execute a SQL query using parameterized values.

    If fetch is True, return the query results.
    Otherwise, commit the transaction.
    """
    connection = get_connection()

    try:
        cursor = connection.cursor()
        cursor.execute(query, params)

        if fetch:
            result = cursor.fetchall()
        else:
            result = None

        connection.commit()
        cursor.close()

        return result

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def delete_orders(cursor, order_nos):
    """
    Delete the given orders together with the rows that depend on them.

    Cascading deletes are not allowed, so every dependent table is
    cleaned explicitly. The caller owns the transaction.
    """
    if not order_nos:
        return

    cursor.execute(
        "DELETE FROM pay WHERE order_no = ANY(%s)", (order_nos,)
    )
    cursor.execute(
        "DELETE FROM sale WHERE order_no = ANY(%s)", (order_nos,)
    )
    cursor.execute(
        "DELETE FROM process WHERE order_no = ANY(%s)", (order_nos,)
    )
    cursor.execute(
        "DELETE FROM contains WHERE order_no = ANY(%s)", (order_nos,)
    )
    cursor.execute(
        'DELETE FROM "order" WHERE order_no = ANY(%s)', (order_nos,)
    )
