
import sqlite3

from retailflow.database.connection import DATABASE_PATH, get_connection
from retailflow.models.supplier import Supplier


class SupplierRepository:
    """Handle database operations for suppliers."""

    def __init__(self, database_path=DATABASE_PATH) -> None:
        self.database_path = database_path

    def add(self, supplier: Supplier) -> int:
        """Save a new supplier and return its database ID."""
        connection = get_connection(self.database_path)

        try:
            cursor = connection.execute(
                """
                INSERT INTO suppliers (
                    company_name,
                    email,
                    phone,
                    address
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    supplier.company_name,
                    supplier.email,
                    supplier.phone,
                    supplier.address,
                ),
            )

            connection.commit()
            return cursor.lastrowid

        except sqlite3.Error:
            connection.rollback()
            raise

        finally:
            connection.close()

    def get_by_id(self, supplier_id: int) -> Supplier | None:
        """Find a supplier by its database ID."""
        connection = get_connection(self.database_path)

        try:
            row = connection.execute(
                """
                SELECT company_name, email, phone, address
                FROM suppliers
                WHERE id = ?
                """,
                (supplier_id,),
            ).fetchone()

            if row is None:
                return None

            return Supplier(
                company_name=row["company_name"],
                email=row["email"],
                phone=row["phone"],
                address=row["address"],
            )

        finally:
            connection.close()

    def get_all(self) -> list[Supplier]:
        """Return all suppliers from the database."""
        connection = get_connection(self.database_path)

        try:
            rows = connection.execute(
                """
                SELECT company_name, email, phone, address
                FROM suppliers
                ORDER BY id
                """
            ).fetchall()

            return [
                Supplier(
                    company_name=row["company_name"],
                    email=row["email"],
                    phone=row["phone"],
                    address=row["address"],
                )
                for row in rows
            ]

        finally:
            connection.close()

    def update(self, supplier_id: int, supplier: Supplier) -> bool:
        """Update an existing supplier."""
        connection = get_connection(self.database_path)

        try:
            cursor = connection.execute(
                """
                UPDATE suppliers
                SET
                    company_name = ?,
                    email = ?,
                    phone = ?,
                    address = ?
                WHERE id = ?
                """,
                (
                    supplier.company_name,
                    supplier.email,
                    supplier.phone,
                    supplier.address,
                    supplier_id,
                ),
            )

            connection.commit()
            return cursor.rowcount > 0

        except sqlite3.Error:
            connection.rollback()
            raise

        finally:
            connection.close()

    def delete(self, supplier_id: int) -> bool:
        """Delete a supplier by its database ID."""
        connection = get_connection(self.database_path)

        try:
            cursor = connection.execute(
                "DELETE FROM suppliers WHERE id = ?",
                (supplier_id,),
            )

            connection.commit()
            return cursor.rowcount > 0

        except sqlite3.Error:
            connection.rollback()
            raise

        finally:
            connection.close()
