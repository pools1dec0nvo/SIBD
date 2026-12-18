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


def create_order(order_no, cust_no, order_date, selected_products):
    """
    Creates an order and its products in a single transaction.
    If any operation fails, all changes are rolled back.
    """
    connection = get_connection()

    try:
        with connection:
            with connection.cursor() as cursor:

                # Insert the order.
                cursor.execute(
                    """
                    INSERT INTO "order" (order_no, cust_no, date)
                    VALUES (%s, %s, %s)
                    """,
                    (order_no, cust_no, order_date)
                )

                # Insert all products belonging to the order.
                for sku, quantity in selected_products:
                    cursor.execute(
                        """
                        INSERT INTO contains (order_no, sku, qty)
                        VALUES (%s, %s, %s)
                        """,
                        (order_no, sku, quantity)
                    )

        # The transaction is committed when the context exits successfully.

    finally:
        connection.close()


def main():
    message = ""
    message_type = "success"

    # Retrieve customers and products for the forms.
    customers = execute_query(
        """
        SELECT cust_no, name
        FROM customer
        ORDER BY cust_no
        """,
        fetch=True
    )

    products = execute_query(
        """
        SELECT sku, name, price
        FROM product
        ORDER BY sku
        """,
        fetch=True
    )

    # Process submitted forms.
    if os.environ.get("REQUEST_METHOD") == "POST":
        form = get_post_data()
        action = form.get("action", [""])[0]

        try:
            if action == "add":
                order_no = int(form.get("order_no", [""])[0])
                cust_no = int(form.get("cust_no", [""])[0])
                order_date = form.get("date", [""])[0]

                if not order_date:
                    raise ValueError("Order date is required.")

                # Collect products with a positive quantity.
                selected_products = []

                for sku, name, price in products:
                    quantity_text = form.get(
                        "qty_" + sku, ["0"]
                    )[0].strip()

                    if not quantity_text:
                        quantity_text = "0"

                    quantity = int(quantity_text)

                    if quantity < 0:
                        raise ValueError(
                            "Product quantities cannot be negative."
                        )

                    if quantity > 0:
                        selected_products.append((sku, quantity))

                if not selected_products:
                    raise ValueError(
                        "An order must contain at least one product."
                    )

                create_order(
                    order_no,
                    cust_no,
                    order_date,
                    selected_products
                )

                message = "Order registered successfully."

        except ValueError as error:
            message = str(error)
            message_type = "error"

        except psycopg2.IntegrityError:
            message = (
                "Order could not be registered. Check whether the order "
                "number and customer exist and whether all products are valid."
            )
            message_type = "error"

        except Exception:
            message = "An unexpected database error occurred."
            message_type = "error"

    # Retrieve existing orders and their customers.
    orders = execute_query(
        """
        SELECT
            o.order_no,
            o.date,
            c.name,
            COUNT(co.sku) AS product_count
        FROM "order" o
        JOIN customer c ON o.cust_no = c.cust_no
        LEFT JOIN contains co ON o.order_no = co.order_no
        GROUP BY o.order_no, o.date, c.name
        ORDER BY o.date DESC, o.order_no
        """,
        fetch=True
    )

    # Build customer options.
    customer_options = ""

    for cust_no, name in customers:
        customer_options += f"""
        <option value="{html.escape(str(cust_no), quote=True)}">
            {html.escape(str(name))} (#{html.escape(str(cust_no))})
        </option>
        """

    # Build product quantity inputs.
    product_inputs = ""

    for sku, name, price in products:
        safe_sku = html.escape(str(sku), quote=True)

        product_inputs += f"""
        <div class="product-order-row">
            <label>
                {html.escape(str(name))}
                ({html.escape(str(sku))}) -
                {html.escape(str(price))} €
            </label>

            <input
                type="number"
                name="qty_{safe_sku}"
                min="0"
                step="1"
                value="0"
            >
        </div>
        """

    # Build the orders table.
    rows = ""

    for order in orders:
        order_no, order_date, customer_name, product_count = order

        rows += f"""
        <tr>
            <td>{html.escape(str(order_no))}</td>
            <td>{html.escape(str(customer_name))}</td>
            <td>{html.escape(str(order_date))}</td>
            <td>{html.escape(str(product_count))}</td>
        </tr>
        """

    if not rows:
        rows = '<tr><td colspan="4">No orders registered.</td></tr>'

    # Build page content.
    content = f"""
    <h2>Orders</h2>

    <div class="card">
        <h3>Place a new order</h3>

        <form method="POST" action="/orders.py">
            <input type="hidden" name="action" value="add">

            <label>Order number</label>
            <input type="number" name="order_no" required>

            <label>Customer</label>
            <select name="cust_no" required>
                <option value="">Select a customer</option>
                {customer_options}
            </select>

            <label>Order date</label>
            <input type="date" name="date" required>

            <h4>Select products and quantities</h4>

            {product_inputs}

            <button type="submit">Place order</button>
        </form>
    </div>

    <div class="card">
        <h3>Registered orders</h3>

        <table>
            <thead>
                <tr>
                    <th>Order number</th>
                    <th>Customer</th>
                    <th>Date</th>
                    <th>Number of products</th>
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
