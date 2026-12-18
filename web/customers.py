#!/usr/bin/env python3

import sys
import html
from urllib.parse import parse_qs

import psycopg2
from db import execute_query
from pathlib import Path


TEMPLATE_PATH = Path(__file__).parent / "templates" / "base.html"


def render_page(content):
    """Loads the common HTML template and inserts the page content."""
    template = TEMPLATE_PATH.read_text(encoding="utf-8")
    return template.replace("{content}", content)


def get_form_data():
    """Reads data submitted through an HTML POST form."""
    content_length = int(sys.environ.get("CONTENT_LENGTH", 0)) if hasattr(sys, "environ") else 0
    return {}


def get_post_data():
    """Reads POST form data from the CGI request."""
    import os

    content_length = int(os.environ.get("CONTENT_LENGTH", 0))
    body = sys.stdin.read(content_length)
    return parse_qs(body)


def main():
    message = ""
    message_type = "success"

    # Process submitted forms.
    if sys.argv is not None:
        import os

        if os.environ.get("REQUEST_METHOD") == "POST":
            form = get_post_data()
            action = form.get("action", [""])[0]

            try:
                if action == "add":
                    cust_no = int(form.get("cust_no", [""])[0])
                    name = form.get("name", [""])[0].strip()
                    email = form.get("email", [""])[0].strip()
                    phone = form.get("phone", [""])[0].strip() or None
                    address = form.get("address", [""])[0].strip() or None

                    if not name or not email:
                        raise ValueError("Name and email are required.")

                    execute_query(
                        """
                        INSERT INTO customer (cust_no, name, email, phone, address)
                        VALUES (%s, %s, %s, %s, %s)
                        """,
                        (cust_no, name, email, phone, address)
                    )

                    message = "Customer registered successfully."

                elif action == "delete":
                    cust_no = int(form.get("cust_no", [""])[0])

                    execute_query(
                        "DELETE FROM customer WHERE cust_no = %s",
                        (cust_no,)
                    )

                    message = "Customer removed successfully."

            except ValueError as error:
                message = str(error)
                message_type = "error"

            except psycopg2.IntegrityError:
                message = (
                    "Operation failed. The customer number or email may already exist, "
                    "or the customer may have associated orders."
                )
                message_type = "error"

            except Exception:
                message = "An unexpected database error occurred."
                message_type = "error"

    # Retrieve all customers.
    customers = execute_query(
        """
        SELECT cust_no, name, email, phone, address
        FROM customer
        ORDER BY cust_no
        """,
        fetch=True
    )

    # Build the customers table.
    rows = ""

    for customer in customers:
        cust_no, name, email, phone, address = customer

        rows += f"""
        <tr>
            <td>{html.escape(str(cust_no))}</td>
            <td>{html.escape(str(name))}</td>
            <td>{html.escape(str(email))}</td>
            <td>{html.escape(str(phone or ""))}</td>
            <td>{html.escape(str(address or ""))}</td>
            <td>
                <form method="POST" action="/customers.py"
                      onsubmit="return confirm('Remove this customer?');">
                    <input type="hidden" name="action" value="delete">
                    <input type="hidden" name="cust_no"
                           value="{html.escape(str(cust_no), quote=True)}">
                    <button type="submit" class="danger">Remove</button>
                </form>
            </td>
        </tr>
        """

    if not rows:
        rows = '<tr><td colspan="6">No customers registered.</td></tr>'

    # Build the page content.
    content = f"""
    <h2>Customers</h2>

    <div class="card">
        <h3>Register a new customer</h3>

        <form method="POST" action="/customers.py">
            <input type="hidden" name="action" value="add">

            <label>Customer number</label>
            <input type="number" name="cust_no" required>

            <label>Name</label>
            <input type="text" name="name" maxlength="80" required>

            <label>Email</label>
            <input type="email" name="email" maxlength="254" required>

            <label>Phone</label>
            <input type="text" name="phone" maxlength="15">

            <label>Address</label>
            <input type="text" name="address" maxlength="255">

            <button type="submit">Register customer</button>
        </form>
    </div>

    <div class="card">
        <h3>Registered customers</h3>

        <table>
            <thead>
                <tr>
                    <th>Number</th>
                    <th>Name</th>
                    <th>Email</th>
                    <th>Phone</th>
                    <th>Address</th>
                    <th>Action</th>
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
