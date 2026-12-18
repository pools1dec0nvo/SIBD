#!/usr/bin/env python3

import os
import sys
import html
from urllib.parse import parse_qs
from pathlib import Path

import psycopg2

from db import execute_query, get_connection


TEMPLATE_PATH = Path(__file__).parent / "templates" / "base.html"


def render_page(content):
    """Loads the common HTML template."""
    template = TEMPLATE_PATH.read_text(encoding="utf-8")
    return template.replace("{content}", content)


def get_post_data():
    """Reads data submitted through an HTML POST form."""
    content_length = int(os.environ.get("CONTENT_LENGTH", 0))
    body = sys.stdin.read(content_length)
    return parse_qs(body)


def register_payment(order_no, cust_no):
    """
    Turns an order into a sale and registers its payment
    in a single transaction.
    """
    connection = get_connection()

    try:
        with connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO sale (order_no)
                    SELECT %s
                    WHERE NOT EXISTS (
                        SELECT 1 FROM sale WHERE order_no = %s
                    )
                    """,
                    (order_no, order_no)
                )
                cursor.execute(
                    "INSERT INTO pay (order_no, cust_no) VALUES (%s, %s)",
                    (order_no, cust_no)
                )

    finally:
        connection.close()


def main():
    message = ""
    message_type = "success"

    # Process submitted forms.
    if os.environ.get("REQUEST_METHOD") == "POST":
        form = get_post_data()
        action = form.get("action", [""])[0]

        try:
            if action == "pay":
                order_no = int(form.get("order_no", [""])[0])
                cust_no = int(form.get("cust_no", [""])[0])

                register_payment(order_no, cust_no)

                message = "Payment registered successfully."

        except ValueError:
            message = "Please enter valid order and customer numbers."
            message_type = "error"

        except psycopg2.errors.RaiseException as error:
            # Raised by the IC-1 trigger.
            message = error.diag.message_primary
            message_type = "error"

        except psycopg2.IntegrityError:
            message = (
                "Payment could not be registered. Check whether the order "
                "exists and has not already been paid."
            )
            message_type = "error"

        except Exception:
            message = "An unexpected database error occurred."
            message_type = "error"

    # Retrieve unpaid orders.
    unpaid_orders = execute_query(
        """
        SELECT o.order_no, o.date, c.cust_no, c.name
        FROM "order" o
        JOIN customer c ON o.cust_no = c.cust_no
        LEFT JOIN pay p ON o.order_no = p.order_no
        WHERE p.order_no IS NULL
        ORDER BY o.date, o.order_no
        """,
        fetch=True
    )

    # Build options for unpaid orders.
    order_options = ""

    for order_no, order_date, cust_no, customer_name in unpaid_orders:
        order_options += f"""
        <option value="{html.escape(str(order_no), quote=True)}">
            Order #{html.escape(str(order_no))} -
            {html.escape(str(customer_name))} -
            {html.escape(str(order_date))}
        </option>
        """

    if not order_options:
        order_options = '<option value="">No unpaid orders available</option>'

    # Retrieve registered payments.
    payments = execute_query(
        """
        SELECT p.order_no, p.cust_no, c.name, o.date
        FROM pay p
        JOIN customer c ON p.cust_no = c.cust_no
        JOIN "order" o ON p.order_no = o.order_no
        ORDER BY p.order_no
        """,
        fetch=True
    )

    # Build the payments table.
    rows = ""

    for order_no, cust_no, customer_name, order_date in payments:
        rows += f"""
        <tr>
            <td>{html.escape(str(order_no))}</td>
            <td>{html.escape(str(cust_no))}</td>
            <td>{html.escape(str(customer_name))}</td>
            <td>{html.escape(str(order_date))}</td>
        </tr>
        """

    if not rows:
        rows = '<tr><td colspan="4">No payments registered.</td></tr>'

    # Build page content.
    content = f"""
    <h2>Payments</h2>

    <div class="card">
        <h3>Simulate an order payment</h3>

        <form method="POST" action="/payments.py">
            <input type="hidden" name="action" value="pay">

            <label>Unpaid order</label>
            <select name="order_no" required>
                {order_options}
            </select>

            <label>Customer number</label>
            <input type="number" name="cust_no" required>

            <button type="submit">Register payment</button>
        </form>
    </div>

    <div class="card">
        <h3>Registered payments</h3>

        <table>
            <thead>
                <tr>
                    <th>Order number</th>
                    <th>Customer number</th>
                    <th>Customer</th>
                    <th>Order date</th>
                </tr>
            </thead>
            <tbody>
                {rows}
            </tbody>
        </table>
    </div>
    """

    if message:
        content = f"""
        <p class="message {message_type}">
            {html.escape(message)}
        </p>
        """ + content

    page = render_page(content)

    print("Content-Type: text/html; charset=utf-8")
    print()
    print(page)


if __name__ == "__main__":
    main()
