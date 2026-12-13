
import sqlite3

import pytest

from retailflow.database.connection import get_connection
from retailflow.database.schema import create_tables


def test_create_tables(tmp_path):
    database_path = tmp_path / "test_schema.db"

    create_tables(database_path)

    connection = get_connection(database_path)

    try:
        tables = connection.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            """
        ).fetchall()

        table_names = [row["name"] for row in tables]

        assert "products" in table_names
        assert "customers" in table_names
        assert "suppliers" in table_names
        assert "inventory_transactions" in table_names

    finally:
        connection.close()


def test_inventory_transaction_requires_existing_product(tmp_path):
    database_path = tmp_path / "test_schema.db"
    create_tables(database_path)

    connection = get_connection(database_path)

    try:
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                """
                INSERT INTO inventory_transactions (
                    product_id,
                    transaction_type,
                    quantity
                )
                VALUES (?, ?, ?)
                """,
                (999, "IN", 10),
            )

    finally:
        connection.close()


@pytest.mark.parametrize("quantity", [0, -1, -10])
def test_inventory_transaction_rejects_invalid_quantity(
    tmp_path,
    quantity,
):
    database_path = tmp_path / "test_schema.db"
    create_tables(database_path)

    connection = get_connection(database_path)

    try:
        cursor = connection.execute(
            """
            INSERT INTO products (name, price, stock)
            VALUES (?, ?, ?)
            """,
            ("Keyboard", "100", 10),
        )

        product_id = cursor.lastrowid

        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                """
                INSERT INTO inventory_transactions (
                    product_id,
                    transaction_type,
                    quantity
                )
                VALUES (?, ?, ?)
                """,
                (product_id, "IN", quantity),
            )

    finally:
        connection.close()


def test_inventory_transaction_rejects_invalid_type(tmp_path):
    database_path = tmp_path / "test_schema.db"
    create_tables(database_path)

    connection = get_connection(database_path)

    try:
        cursor = connection.execute(
            """
            INSERT INTO products (name, price, stock)
            VALUES (?, ?, ?)
            """,
            ("Keyboard", "100", 10),
        )

        product_id = cursor.lastrowid

        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                """
                INSERT INTO inventory_transactions (
                    product_id,
                    transaction_type,
                    quantity
                )
                VALUES (?, ?, ?)
                """,
                (product_id, "INVALID", 5),
            )

    finally:
        connection.close()


def test_product_cannot_be_deleted_with_inventory_history(tmp_path):
    database_path = tmp_path / "test_schema.db"
    create_tables(database_path)

    connection = get_connection(database_path)

    try:
        cursor = connection.execute(
            """
            INSERT INTO products (name, price, stock)
            VALUES (?, ?, ?)
            """,
            ("Keyboard", "100", 10),
        )

        product_id = cursor.lastrowid

        connection.execute(
            """
            INSERT INTO inventory_transactions (
                product_id,
                transaction_type,
                quantity
            )
            VALUES (?, ?, ?)
            """,
            (product_id, "IN", 5),
        )

        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                "DELETE FROM products WHERE id = ?",
                (product_id,),
            )

    finally:
        connection.close()
