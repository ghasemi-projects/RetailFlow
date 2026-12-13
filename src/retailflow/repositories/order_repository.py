
import sqlite3
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from retailflow.database.connection import DATABASE_PATH, get_connection
from retailflow.models.order import Order
from retailflow.models.order_item import OrderItem


class OrderRepository:
    """Handle database operations for customer orders."""

    def __init__(
        self,
        database_path: str | Path = DATABASE_PATH,
    ) -> None:
        self.database_path = database_path

    def add(self, order: Order) -> int:
        """Save an order and all its items atomically."""
        connection = get_connection(self.database_path)

        try:
            connection.execute("BEGIN IMMEDIATE")

            order_id = self.add_with_connection(
                connection,
                order,
            )

            connection.commit()
            return order_id

        except Exception:
            connection.rollback()
            raise

        finally:
            connection.close()

    @staticmethod
    def add_with_connection(
        connection: sqlite3.Connection,
        order: Order,
    ) -> int:
        """Save an order using an existing database connection."""
        cursor = connection.execute(
            """
            INSERT INTO orders (customer_id, status, created_at)
            VALUES (?, ?, ?)
            """,
            (
                order.customer_id,
                order.status,
                order.created_at.isoformat(sep=" "),
            ),
        )

        order_id = cursor.lastrowid

        for item in order.items:
            connection.execute(
                """
                INSERT INTO order_items (
                    order_id,
                    product_id,
                    product_name,
                    unit_price,
                    quantity,
                    discount_percentage
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    order_id,
                    item.product_id,
                    item.product_name,
                    str(item.unit_price),
                    item.quantity,
                    str(item.discount_percentage),
                ),
            )

        return order_id

    def get_by_id(self, order_id: int) -> Order | None:
        """Find an order by its database ID."""
        connection = get_connection(self.database_path)

        try:
            return self._get_by_id_with_connection(
                connection,
                order_id,
            )
        finally:
            connection.close()

    def get_by_customer_id(self, customer_id: int) -> list[Order]:
        """Return all orders belonging to a customer."""
        connection = get_connection(self.database_path)

        try:
            rows = connection.execute(
                """
                SELECT id
                FROM orders
                WHERE customer_id = ?
                ORDER BY id
                """,
                (customer_id,),
            ).fetchall()

            orders = []

            for row in rows:
                order = self._get_by_id_with_connection(
                    connection,
                    row["id"],
                )

                if order is not None:
                    orders.append(order)

            return orders

        finally:
            connection.close()

    def get_all(self) -> list[Order]:
        """Return all orders from the database."""
        connection = get_connection(self.database_path)

        try:
            rows = connection.execute(
                """
                SELECT id
                FROM orders
                ORDER BY id
                """
            ).fetchall()

            orders = []

            for row in rows:
                order = self._get_by_id_with_connection(
                    connection,
                    row["id"],
                )

                if order is not None:
                    orders.append(order)

            return orders

        finally:
            connection.close()

    def update_status(self, order_id: int, status: str) -> bool:
        """Update the status of an existing order."""
        if not isinstance(status, str):
            raise TypeError("Order status must be a string.")

        status = status.strip().upper()

        if status not in Order.VALID_STATUSES:
            raise ValueError("Invalid order status.")

        connection = get_connection(self.database_path)

        try:
            cursor = connection.execute(
                """
                UPDATE orders
                SET status = ?
                WHERE id = ?
                """,
                (status, order_id),
            )

            connection.commit()
            return cursor.rowcount > 0

        except sqlite3.Error:
            connection.rollback()
            raise

        finally:
            connection.close()

    @staticmethod
    def update_status_with_connection(
        connection: sqlite3.Connection,
        order_id: int,
        status: str,
    ) -> bool:
        """Update an order status using an existing connection."""
        if not isinstance(status, str):
            raise TypeError("Order status must be a string.")

        status = status.strip().upper()

        if status not in Order.VALID_STATUSES:
            raise ValueError("Invalid order status.")

        cursor = connection.execute(
            """
            UPDATE orders
            SET status = ?
            WHERE id = ?
            """,
            (status, order_id),
        )

        return cursor.rowcount > 0

    @staticmethod
    def _get_by_id_with_connection(
        connection: sqlite3.Connection,
        order_id: int,
    ) -> Order | None:
        """Build an order and its items using an existing connection."""
        row = connection.execute(
            """
            SELECT id, customer_id, status, created_at
            FROM orders
            WHERE id = ?
            """,
            (order_id,),
        ).fetchone()

        if row is None:
            return None

        item_rows = connection.execute(
            """
            SELECT
                product_id,
                product_name,
                unit_price,
                quantity,
                discount_percentage
            FROM order_items
            WHERE order_id = ?
            ORDER BY id
            """,
            (order_id,),
        ).fetchall()

        items = [
            OrderItem(
                product_id=item_row["product_id"],
                product_name=item_row["product_name"],
                unit_price=Decimal(item_row["unit_price"]),
                quantity=item_row["quantity"],
                discount_percentage=Decimal(
                    item_row["discount_percentage"]
                ),
            )
            for item_row in item_rows
        ]

        return Order(
            order_id=row["id"],
            customer_id=row["customer_id"],
            status=row["status"],
            created_at=datetime.fromisoformat(row["created_at"]),
            items=items,
        )
