#!/usr/bin/env python3

import os
import html
from decimal import Decimal, InvalidOperation

import psycopg2

from db import execute_query, get_connection, delete_orders
from common import render_page, get_post_data, get_page, pager, PAGE_SIZE


def delete_product(sku):
    """
    Deletes a product in a single transaction.

    Order lines with the product are removed, orders left empty are
    removed too (every order must contain a product) and supplier
    contracts for the product are detached.
    Returns False if the product does not exist.
    """
    connection = get_connection()

    try:
        with connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT order_no FROM contains WHERE sku = %s",
                    (sku,)
                )
                affected_orders = [row[0] for row in cursor.fetchall()]

                cursor.execute(
                    "DELETE FROM contains WHERE sku = %s", (sku,)
                )

                cursor.execute(
                    """
                    SELECT o.order_no
                    FROM "order" o
                    WHERE o.order_no = ANY(%s)
                      AND NOT EXISTS (
                          SELECT *
                          FROM contains c
                          WHERE c.order_no = o.order_no
                      )
                    """,
                    (affected_orders,)
                )
                empty_orders = [row[0] for row in cursor.fetchall()]

                delete_orders(cursor, empty_orders)

                cursor.execute(
                    "UPDATE supplier SET sku = NULL WHERE sku = %s",
                    (sku,)
                )

                cursor.execute(
                    "DELETE FROM product WHERE sku = %s RETURNING sku",
                    (sku,)
                )
                return cursor.fetchone() is not None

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
            if action == "add":
                sku = form.get("sku", [""])[0].strip()
                name = form.get("name", [""])[0].strip()
                description = form.get("description", [""])[0].strip() or None
                price_text = form.get("price", [""])[0].strip()
                ean_text = form.get("ean", [""])[0].strip()

                if not sku or not name or not price_text:
                    raise ValueError("SKU, name and price are required.")

                try:
                    price = Decimal(price_text)
                except InvalidOperation:
                    raise ValueError("Please enter a valid price.")

                if not price.is_finite() or price <= 0:
                    raise ValueError("Price must be a positive number.")

                ean = ean_text or None

                execute_query(
                    """
                    INSERT INTO product (sku, name, description, price, ean)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (sku, name, description, price, ean)
                )

                message = "Product registered successfully."

            elif action == "update":
                sku = form.get("sku", [""])[0].strip()
                description = form.get("description", [""])[0].strip() or None
                price_text = form.get("price", [""])[0].strip()

                if not sku or not price_text:
                    raise ValueError("SKU and price are required.")

                try:
                    price = Decimal(price_text)
                except InvalidOperation:
                    raise ValueError("Please enter a valid price.")

                if not price.is_finite() or price <= 0:
                    raise ValueError("Price must be a positive number.")

                result = execute_query(
                    """
                    UPDATE product
                    SET price = %s, description = %s
                    WHERE sku = %s
                    RETURNING sku
                    """,
                    (price, description, sku),
                    fetch=True
                )

                if result:
                    message = "Product updated successfully."
                else:
                    message = "Product not found."
                    message_type = "error"

            elif action == "delete":
                sku = form.get("sku", [""])[0].strip()

                if delete_product(sku):
                    message = "Product removed successfully."
                else:
                    message = "Product not found."
                    message_type = "error"

        except ValueError as error:
            message = str(error)
            message_type = "error"

        except psycopg2.IntegrityError:
            message = (
                "Operation failed. The SKU or EAN may already exist."
            )
            message_type = "error"

        except Exception:
            message = "An unexpected database error occurred."
            message_type = "error"

    # Retrieve the requested page of products.
    total = execute_query(
        "SELECT COUNT(*) FROM product",
        fetch=True
    )[0][0]
    page, offset = get_page(total)

    products = execute_query(
        """
        SELECT sku, name, description, price, ean
        FROM product
        ORDER BY sku
        OFFSET %s ROWS
        FETCH FIRST %s ROWS ONLY
        """,
        (offset, PAGE_SIZE),
        fetch=True
    )

    # Build the products table.
    rows = ""

    for product in products:
        sku, name, description, price, ean = product

        safe_sku = html.escape(str(sku), quote=True)

        rows += f"""
        <tr>
            <td>{html.escape(str(sku))}</td>
            <td>{html.escape(str(name))}</td>
            <td>{html.escape(str(description or ""))}</td>
            <td>{html.escape(str(price))} €</td>
            <td>{html.escape(str(ean or ""))}</td>
            <td>
                <form method="POST" action="/products.py">
                    <input type="hidden" name="action" value="update">
                    <input type="hidden" name="sku" value="{safe_sku}">

                    <input type="number" name="price"
                           step="0.01" min="0.01"
                           value="{html.escape(str(price), quote=True)}"
                           required>

                    <input type="text" name="description"
                           value="{html.escape(str(description or ""), quote=True)}"
                           placeholder="New description">

                    <button type="submit">Update</button>
                </form>
            </td>
            <td>
                <form method="POST" action="/products.py"
                      onsubmit="return confirm('Remove this product?');">
                    <input type="hidden" name="action" value="delete">
                    <input type="hidden" name="sku" value="{safe_sku}">
                    <button type="submit" class="danger">Remove</button>
                </form>
            </td>
        </tr>
        """

    if not rows:
        rows = '<tr><td colspan="7">No products registered.</td></tr>'

    # Build page content.
    content = f"""
    <h2>Products</h2>

    <div class="card">
        <h3>Register a new product</h3>

        <form method="POST" action="/products.py">
            <input type="hidden" name="action" value="add">

            <label>SKU</label>
            <input type="text" name="sku" maxlength="25" required>

            <label>Name</label>
            <input type="text" name="name" maxlength="200" required>

            <label>Description</label>
            <input type="text" name="description">

            <label>Price (€)</label>
            <input type="number" name="price"
                   step="0.01" min="0.01" required>

            <label>EAN</label>
            <input type="number" name="ean">

            <button type="submit">Register product</button>
        </form>
    </div>

    <div class="card">
        <h3>Registered products</h3>

        <table>
            <thead>
                <tr>
                    <th>SKU</th>
                    <th>Name</th>
                    <th>Description</th>
                    <th>Price</th>
                    <th>EAN</th>
                    <th>Update</th>
                    <th>Action</th>
                </tr>
            </thead>
            <tbody>
                {rows}
            </tbody>
        </table>

        {pager(page, total)}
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
