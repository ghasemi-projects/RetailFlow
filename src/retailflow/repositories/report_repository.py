
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from retailflow.database.connection import DATABASE_PATH, get_connection


class ReportRepository:
    """Retrieve data for inventory and sales reports."""

    def __init__(
        self,
        database_path: str | Path = DATABASE_PATH,
    ) -> None:
        self.database_path = database_path

    def get_inventory_valuation(self) -> Decimal:
        """Return the total value of current inventory."""
        connection = get_connection(self.database_path)

        try:
            row = connection.execute(
                """
                SELECT price, stock
                FROM products
                """
            ).fetchall()

            return sum(
                (
                    Decimal(product["price"]) * product["stock"]
                    for product in row
                ),
                Decimal(0),
            )

        finally:
            connection.close()

    def get_low_stock_products(
        self,
        threshold: int,
    ) -> list[dict]:
        """Return products whose stock is below the given threshold."""
        if isinstance(threshold, bool) or not isinstance(threshold, int):
            raise TypeError("Threshold must be an integer.")

        if threshold < 0:
            raise ValueError("Threshold cannot be negative.")

        connection = get_connection(self.database_path)

        try:
            rows = connection.execute(
                """
                SELECT id, name, stock
                FROM products
                WHERE stock < ?
                ORDER BY stock, name
                """,
                (threshold,),
            ).fetchall()

            return [dict(row) for row in rows]

        finally:
            connection.close()

    def get_top_selling_products(
        self,
        limit: int = 10,
    ) -> list[dict]:
        """Return products ranked by total units sold."""
        if isinstance(limit, bool) or not isinstance(limit, int):
            raise TypeError("Limit must be an integer.")

        if limit <= 0:
            raise ValueError("Limit must be positive.")

        connection = get_connection(self.database_path)

        try:
            rows = connection.execute(
                """
                SELECT
                    product_id,
                    product_name,
                    SUM(quantity) AS units_sold
                FROM order_items
                INNER JOIN orders
                    ON orders.id = order_items.order_id
                WHERE orders.status != 'CANCELLED'
                GROUP BY product_id, product_name
                ORDER BY units_sold DESC, product_name
                LIMIT ?
                """,
                (limit,),
            ).fetchall()

            return [dict(row) for row in rows]

        finally:
            connection.close()

    def get_sales_report(
        self,
        start_date: datetime,
        end_date: datetime,
    ) -> dict:
        """Return sales totals and order count for a date range."""
        if not isinstance(start_date, datetime):
            raise TypeError("Start date must be a datetime.")

        if not isinstance(end_date, datetime):
            raise TypeError("End date must be a datetime.")

        if start_date > end_date:
            raise ValueError("Start date cannot be after end date.")

        connection = get_connection(self.database_path)

        try:
            rows = connection.execute(
                """
                SELECT
                    order_items.unit_price,
                    order_items.quantity,
                    order_items.discount_percentage,
                    orders.id AS order_id
                FROM orders
                INNER JOIN order_items
                    ON orders.id = order_items.order_id
                WHERE orders.status != 'CANCELLED'
                    AND orders.created_at >= ?
                    AND orders.created_at <= ?
                """,
                (
                    start_date.isoformat(sep=" "),
                    end_date.isoformat(sep=" "),
                ),
            ).fetchall()

            total_sales = Decimal(0)
            order_ids = set()

            for row in rows:
                unit_price = Decimal(row["unit_price"])
                quantity = row["quantity"]
                discount = Decimal(row["discount_percentage"])

                item_total = (
                    unit_price
                    * quantity
                    * (Decimal(100) - discount)
                    / Decimal(100)
                )

                total_sales += item_total
                order_ids.add(row["order_id"])

            return {
                "total_sales": total_sales,
                "orders_count": len(order_ids),
            }

        finally:
            connection.close()
