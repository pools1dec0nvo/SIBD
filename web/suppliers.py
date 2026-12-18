#!/usr/bin/env python3

import os
import html

import psycopg2

from db import execute_query, get_connection
from common import render_page, get_post_data, get_page, pager, PAGE_SIZE


def delete_supplier(tin):
    """
    Deletes a supplier together with its deliveries
    in a single transaction.
    Returns False if the supplier does not exist.
    """
    connection = get_connection()

    try:
        with connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    "DELETE FROM delivery WHERE tin = %s", (tin,)
                )
                cursor.execute(
                    "DELETE FROM supplier WHERE tin = %s RETURNING tin",
                    (tin,)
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
                tin = form.get("tin", [""])[0].strip()
                name = form.get("name", [""])[0].strip()
                address = form.get("address", [""])[0].strip()
                sku = form.get("sku", [""])[0].strip()
                contract_date = form.get("date", [""])[0].strip()

                if not all([tin, name, address, sku, contract_date]):
                    raise ValueError("All fields are required.")

                execute_query(
                    """
                    INSERT INTO supplier (tin, name, address, sku, date)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (tin, name, address, sku, contract_date)
                )

                message = "Supplier registered successfully."

            elif action == "delete":
                tin = form.get("tin", [""])[0].strip()

                if not tin:
                    raise ValueError("Supplier TIN is required.")

                if delete_supplier(tin):
                    message = "Supplier removed successfully."
                else:
                    message = "Supplier not found."
                    message_type = "error"

        except ValueError as error:
            message = str(error)
            message_type = "error"

        except psycopg2.IntegrityError:
            message = (
                "Operation failed. The TIN may already exist "
                "or the product may not exist."
            )
            message_type = "error"

        except Exception:
            message = "An unexpected database error occurred."
            message_type = "error"

    # Retrieve the requested page of suppliers.
    total = execute_query(
        "SELECT COUNT(*) FROM supplier",
        fetch=True
    )[0][0]
    page, offset = get_page(total)

    suppliers = execute_query(
        """
        SELECT tin, name, address, sku, date
        FROM supplier
        ORDER BY tin
        OFFSET %s ROWS
        FETCH FIRST %s ROWS ONLY
        """,
        (offset, PAGE_SIZE),
        fetch=True
    )

    # Build the suppliers table.
    rows = ""

    for supplier in suppliers:
        tin, name, address, sku, contract_date = supplier

        safe_tin = html.escape(str(tin), quote=True)

        rows += f"""
        <tr>
            <td>{html.escape(str(tin))}</td>
            <td>{html.escape(str(name or ""))}</td>
            <td>{html.escape(str(address or ""))}</td>
            <td>{html.escape(str(sku or ""))}</td>
            <td>{html.escape(str(contract_date or ""))}</td>
            <td>
                <form method="POST" action="/suppliers.py"
                      onsubmit="return confirm('Remove this supplier?');">
                    <input type="hidden" name="action" value="delete">
                    <input type="hidden" name="tin" value="{safe_tin}">
                    <button type="submit" class="danger">Remove</button>
                </form>
            </td>
        </tr>
        """

    if not rows:
        rows = '<tr><td colspan="6">No suppliers registered.</td></tr>'

    # Build page content.
    content = f"""
    <h2>Suppliers</h2>

    <div class="card">
        <h3>Register a new supplier</h3>

        <form method="POST" action="/suppliers.py">
            <input type="hidden" name="action" value="add">

            <label>Tax Identification Number (TIN)</label>
            <input type="text" name="tin" maxlength="20" required>

            <label>Name</label>
            <input type="text" name="name" maxlength="200" required>

            <label>Address</label>
            <input type="text" name="address" maxlength="255" required>

            <label>Product SKU</label>
            <input type="text" name="sku" maxlength="25" required>

            <label>Contract date</label>
            <input type="date" name="date" required>

            <button type="submit">Register supplier</button>
        </form>
    </div>

    <div class="card">
        <h3>Registered suppliers</h3>

        <table>
            <thead>
                <tr>
                    <th>TIN</th>
                    <th>Name</th>
                    <th>Address</th>
                    <th>Product SKU</th>
                    <th>Contract date</th>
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
