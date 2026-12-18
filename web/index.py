#!/usr/bin/env python3

import html

from db import execute_query
from common import render_page



def get_dashboard_data():

    # General statistics
    stats = execute_query("""
        SELECT
            (SELECT COUNT(*) FROM customer),
            (SELECT COUNT(*) FROM "order"),
            (SELECT COUNT(*) FROM product),
            (SELECT COUNT(*)
             FROM "order" o
             LEFT JOIN pay p ON o.order_no = p.order_no
             WHERE p.order_no IS NULL)
    """, fetch=True)[0]

    # Paid and unpaid orders
    payment_stats = execute_query("""
        SELECT
            COUNT(*) FILTER (WHERE p.order_no IS NOT NULL),
            COUNT(*) FILTER (WHERE p.order_no IS NULL)
        FROM "order" o
        LEFT JOIN pay p ON o.order_no = p.order_no
    """, fetch=True)[0]

    # Orders per month in 2026
    monthly_orders = execute_query("""
        SELECT
            m.month,
            COUNT(o.order_no)
        FROM generate_series(1, 12) AS m(month)
        LEFT JOIN "order" o
            ON EXTRACT(MONTH FROM o.date) = m.month
            AND o.date >= DATE '2026-01-01'
            AND o.date < DATE '2027-01-01'
        GROUP BY m.month
        ORDER BY m.month
    """, fetch=True)

    # Monthly revenue from paid orders in 2026
    monthly_sales = execute_query("""
        SELECT
            m.month,
            COALESCE(SUM(co.qty * p.price), 0)
        FROM generate_series(1, 12) AS m(month)
        LEFT JOIN "order" o
            ON EXTRACT(MONTH FROM o.date) = m.month
            AND o.date >= DATE '2026-01-01'
            AND o.date < DATE '2027-01-01'
        LEFT JOIN pay pa ON pa.order_no = o.order_no
        LEFT JOIN contains co ON co.order_no = o.order_no
        LEFT JOIN product p ON p.sku = co.sku
        WHERE pa.order_no IS NOT NULL OR o.order_no IS NULL
        GROUP BY m.month
        ORDER BY m.month
    """, fetch=True)

    return stats, payment_stats, monthly_orders, monthly_sales


def create_bar_chart(data, value_suffix=""):

    months = [
        "Jan", "Feb", "Mar", "Apr", "May", "Jun",
        "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"
    ]

    values = [float(row[1]) for row in data]
    maximum = max(values, default=0)

    bars = ""

    for i, value in enumerate(values):
        height = (value / maximum * 100) if maximum > 0 else 0

        bars += f"""
        <div class="chart-column">
            <div class="chart-value">
                {value:,.2f}{value_suffix}
            </div>
            <div class="chart-bar-area">
                <div class="chart-bar"
                     style="height: {height}%;">
                </div>
            </div>
            <span class="chart-month">{months[i]}</span>
        </div>
        """

    return bars


def create_payment_chart(paid, unpaid):

    total = paid + unpaid

    if total == 0:
        paid_percentage = 0
    else:
        paid_percentage = paid / total * 100

    return f"""
    <div class="payment-chart-content">
        <div class="donut-chart"
             style="background: conic-gradient(
                #2f7d6d 0% {paid_percentage}%,
                #e6a15c {paid_percentage}% 100%
             );">
            <div class="donut-hole">
                <strong>{total}</strong>
                <span>Orders</span>
            </div>
        </div>

        <div class="chart-legend">
            <div>
                <span class="legend-dot paid-dot"></span>
                Paid
                <strong>{paid}</strong>
            </div>
            <div>
                <span class="legend-dot unpaid-dot"></span>
                Unpaid
                <strong>{unpaid}</strong>
            </div>
        </div>
    </div>
    """


def main():

    try:
        stats, payment_stats, monthly_orders, monthly_sales = (
            get_dashboard_data()
        )

        customers, orders, products, unpaid_orders = stats
        paid, unpaid = payment_stats

        order_bars = create_bar_chart(monthly_orders)
        sales_bars = create_bar_chart(monthly_sales, " €")

        payment_chart = create_payment_chart(paid, unpaid)

        content = f"""
        <section class="dashboard-welcome">
            <h2>Dashboard Overview</h2>
            <p>
                Welcome to AmaVinted. Here's an overview
                of your sales activity.
            </p>
        </section>

        <section class="stats-grid">
            <div class="stat-card">
                <span>TOTAL CUSTOMERS</span>
                <h2>{customers}</h2>
                <p>Registered customers</p>
            </div>

            <div class="stat-card">
                <span>TOTAL ORDERS</span>
                <h2>{orders}</h2>
                <p>Orders registered</p>
            </div>

            <div class="stat-card">
                <span>TOTAL PRODUCTS</span>
                <h2>{products}</h2>
                <p>Available products</p>
            </div>

            <div class="stat-card">
                <span>UNPAID ORDERS</span>
                <h2>{unpaid_orders}</h2>
                <p>Awaiting payment</p>
            </div>
        </section>

        <section class="charts-grid">

            <div class="chart-card">
                <h3>Orders per month</h3>
                <p class="chart-subtitle">
                    Monthly order activity · 2026
                </p>
                <div class="bar-chart">
                    {order_bars}
                </div>
            </div>

            <div class="chart-card">
                <h3>Payment status</h3>
                <p class="chart-subtitle">
                    Paid vs unpaid orders
                </p>
                {payment_chart}
            </div>

        </section>

        <section class="chart-card">
            <h3>Monthly revenue</h3>
            <p class="chart-subtitle">
                Revenue from paid orders · 2026
            </p>
            <div class="bar-chart">
                {sales_bars}
            </div>
        </section>
        """

    except Exception as error:
        content = f"""
        <section class="card">
            <h2>Dashboard unavailable</h2>
            <p>Could not load dashboard data.</p>
            <p>{html.escape(str(error))}</p>
        </section>
        """

    page = render_page(content)

    print("Content-Type: text/html; charset=utf-8")
    print()
    print(page)


if __name__ == "__main__":
    main()
