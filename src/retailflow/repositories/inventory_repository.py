
import sqlite3

from retailflow.database.connection import DATABASE_PATH, get_connection
from retailflow.models.inventory_transaction import InventoryTransaction


class InventoryRepository:
    """Handle database operations for inventory transactions."""

    def __init__(self, database_path=DATABASE_PATH) -> None:
        self.database_path = database_path

    def add(self, transaction: InventoryTransaction) -> int:
        """Save an inventory transaction and return its database ID."""
        connection = get_connection(self.database_path)

        try:
            cursor = connection.execute(
                """
                INSERT INTO inventory_transactions (
                    product_id,
                    transaction_type,
                    quantity,
                    note
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    transaction.product_id,
                    transaction.transaction_type,
                    transaction.quantity,
                    transaction.note,
                ),
            )

            connection.commit()
            return cursor.lastrowid

        except sqlite3.Error:
            connection.rollback()
            raise

        finally:
            connection.close()

    def get_by_id(
        self,
        transaction_id: int,
    ) -> InventoryTransaction | None:
        """Find an inventory transaction by its ID."""
        connection = get_connection(self.database_path)

        try:
            row = connection.execute(
                """
                SELECT
                    id,
                    product_id,
                    transaction_type,
                    quantity,
                    note,
                    created_at
                FROM inventory_transactions
                WHERE id = ?
                """,
                (transaction_id,),
            ).fetchone()

            if row is None:
                return None

            return self._build_transaction(row)

        finally:
            connection.close()

    def get_by_product_id(
        self,
        product_id: int,
    ) -> list[InventoryTransaction]:
        """Return all inventory transactions for a product."""
        connection = get_connection(self.database_path)

        try:
            rows = connection.execute(
                """
                SELECT
                    id,
                    product_id,
                    transaction_type,
                    quantity,
                    note,
                    created_at
                FROM inventory_transactions
                WHERE product_id = ?
                ORDER BY id
                """,
                (product_id,),
            ).fetchall()

            return [self._build_transaction(row) for row in rows]

        finally:
            connection.close()

    def get_all(self) -> list[InventoryTransaction]:
        """Return all inventory transactions."""
        connection = get_connection(self.database_path)

        try:
            rows = connection.execute(
                """
                SELECT
                    id,
                    product_id,
                    transaction_type,
                    quantity,
                    note,
                    created_at
                FROM inventory_transactions
                ORDER BY id
                """
            ).fetchall()

            return [self._build_transaction(row) for row in rows]

        finally:
            connection.close()

    @staticmethod
    def _build_transaction(
        row: sqlite3.Row,
    ) -> InventoryTransaction:
        """Convert a database row into an InventoryTransaction object."""
        from datetime import datetime

        return InventoryTransaction(
            transaction_id=row["id"],
            product_id=row["product_id"],
            transaction_type=row["transaction_type"],
            quantity=row["quantity"],
            note=row["note"],
            created_at=datetime.fromisoformat(row["created_at"]),
        )
