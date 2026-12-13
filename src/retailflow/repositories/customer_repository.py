
import sqlite3

from retailflow.database.connection import DATABASE_PATH, get_connection
from retailflow.models.customer import Customer


class CustomerRepository:
    """Handle database operations for customers."""

    def __init__(self, database_path=DATABASE_PATH) -> None:
        self.database_path = database_path

    def add(self, customer: Customer) -> int:
        """Save a new customer and return its database ID."""
        connection = get_connection(self.database_path)

        try:
            cursor = connection.execute(
                """
                INSERT INTO customers (
                    full_name,
                    email,
                    phone
                )
                VALUES (?, ?, ?)
                """,
                (
                    customer.full_name,
                    customer.email,
                    customer.phone,
                ),
            )

            connection.commit()
            return cursor.lastrowid

        except sqlite3.Error:
            connection.rollback()
            raise

        finally:
            connection.close()

    def get_by_id(self, customer_id: int) -> Customer | None:
        """Find a customer by its database ID."""
        connection = get_connection(self.database_path)

        try:
            row = connection.execute(
                """
                SELECT full_name, email, phone
                FROM customers
                WHERE id = ?
                """,
                (customer_id,),
            ).fetchone()

            if row is None:
                return None

            return Customer(
                full_name=row["full_name"],
                email=row["email"],
                phone=row["phone"],
            )

        finally:
            connection.close()

    def get_all(self) -> list[Customer]:
        """Return all customers from the database."""
        connection = get_connection(self.database_path)

        try:
            rows = connection.execute(
                """
                SELECT full_name, email, phone
                FROM customers
                ORDER BY id
                """
            ).fetchall()

            return [
                Customer(
                    full_name=row["full_name"],
                    email=row["email"],
                    phone=row["phone"],
                )
                for row in rows
            ]

        finally:
            connection.close()

    def update(self, customer_id: int, customer: Customer) -> bool:
        """Update an existing customer."""
        connection = get_connection(self.database_path)

        try:
            cursor = connection.execute(
                """
                UPDATE customers
                SET
                    full_name = ?,
                    email = ?,
                    phone = ?
                WHERE id = ?
                """,
                (
                    customer.full_name,
                    customer.email,
                    customer.phone,
                    customer_id,
                ),
            )

            connection.commit()
            return cursor.rowcount > 0

        except sqlite3.Error:
            connection.rollback()
            raise

        finally:
            connection.close()

    def delete(self, customer_id: int) -> bool:
        """Delete a customer by its database ID."""
        connection = get_connection(self.database_path)

        try:
            cursor = connection.execute(
                "DELETE FROM customers WHERE id = ?",
                (customer_id,),
            )

            connection.commit()
            return cursor.rowcount > 0

        except sqlite3.Error:
            connection.rollback()
            raise

        finally:
            connection.close()
