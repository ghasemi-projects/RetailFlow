
import sqlite3
from decimal import Decimal
from pathlib import Path

from retailflow.database.connection import DATABASE_PATH, get_connection
from retailflow.models.product import Product


class ProductRepository:
    """Handle database operations for products."""

    def __init__(
        self,
        database_path: str | Path = DATABASE_PATH,
    ) -> None:
        self.database_path = database_path

    def add(self, product: Product) -> int:
        """Save a new product and return its database ID."""
        connection = get_connection(self.database_path)

        try:
            cursor = connection.execute(
                """
                INSERT INTO products (
                    name, price, stock, discount_percentage
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    product.name,
                    str(product.price),
                    product.stock,
                    str(product.discount_percentage),
                ),
            )

            connection.commit()
            return cursor.lastrowid

        except sqlite3.Error:
            connection.rollback()
            raise

        finally:
            connection.close()

    def get_by_id(self, product_id: int) -> Product | None:
        """Find a product by its database ID."""
        connection = get_connection(self.database_path)

        try:
            row = connection.execute(
                """
                SELECT name, price, stock, discount_percentage
                FROM products
                WHERE id = ?
                """,
                (product_id,),
            ).fetchone()

            if row is None:
                return None

            product = Product(
                name=row["name"],
                price=Decimal(row["price"]),
                stock=row["stock"],
            )
            product.apply_discount(
                Decimal(row["discount_percentage"])
            )

            return product

        finally:
            connection.close()

    def get_all(self) -> list[Product]:
        """Return all products from the database."""
        connection = get_connection(self.database_path)

        try:
            rows = connection.execute(
                """
                SELECT name, price, stock, discount_percentage
                FROM products
                ORDER BY id
                """
            ).fetchall()

            products = []

            for row in rows:
                product = Product(
                    name=row["name"],
                    price=Decimal(row["price"]),
                    stock=row["stock"],
                )
                product.apply_discount(
                    Decimal(row["discount_percentage"])
                )
                products.append(product)

            return products

        finally:
            connection.close()

    def update(self, product_id: int, product: Product) -> bool:
        """Update an existing product."""
        connection = get_connection(self.database_path)

        try:
            cursor = connection.execute(
                """
                UPDATE products
                SET
                    name = ?,
                    price = ?,
                    stock = ?,
                    discount_percentage = ?
                WHERE id = ?
                """,
                (
                    product.name,
                    str(product.price),
                    product.stock,
                    str(product.discount_percentage),
                    product_id,
                ),
            )

            connection.commit()
            return cursor.rowcount > 0

        except sqlite3.Error:
            connection.rollback()
            raise

        finally:
            connection.close()

    def delete(self, product_id: int) -> bool:
        """Delete a product by its database ID."""
        connection = get_connection(self.database_path)

        try:
            cursor = connection.execute(
                "DELETE FROM products WHERE id = ?",
                (product_id,),
            )

            connection.commit()
            return cursor.rowcount > 0

        except sqlite3.Error:
            connection.rollback()
            raise

        finally:
            connection.close()
