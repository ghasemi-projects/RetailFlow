
import sqlite3

import pytest

from retailflow.database.connection import get_connection
from retailflow.database.schema import create_tables


@pytest.fixture
def database_path(tmp_path):
    path = tmp_path / "test_schema.db"
    create_tables(path)
    return path


@pytest.fixture
def customer_and_product(database_path):
    connection = get_connection(database_path)

    try:
        customer_cursor = connection.execute(
            """
            INSERT INTO customers (full_name, email, phone)
            VALUES (?, ?, ?)
            """,
            ("Test Customer", "test@example.com", "09123456789"),
        )

        product_cursor = connection.execute(
            """
            INSERT INTO products (name, price, stock)
            VALUES (?, ?, ?)
            """,
            ("Keyboard", "100", 10),
        )

        connection.commit()

        return (
            customer_cursor.lastrowid,
            product_cursor.lastrowid,
        )

    finally:
        connection.close()


def test_create_tables(database_path):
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
        assert "orders" in table_names
        assert "order_items" in table_names

    finally:
        connection.close()


def test_inventory_transaction_requires_existing_product(
    database_path,
):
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
    database_path,
    customer_and_product,
    quantity,
):
    _, product_id = customer_and_product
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
                (product_id, "IN", quantity),
            )

    finally:
        connection.close()


def test_inventory_transaction_rejects_invalid_type(
    database_path,
    customer_and_product,
):
    _, product_id = customer_and_product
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
                (product_id, "INVALID", 5),
            )

    finally:
        connection.close()


def test_product_cannot_be_deleted_with_inventory_history(
    database_path,
    customer_and_product,
):
    _, product_id = customer_and_product
    connection = get_connection(database_path)

    try:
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


def test_order_requires_existing_customer(database_path):
    connection = get_connection(database_path)

    try:
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                "INSERT INTO orders (customer_id) VALUES (?)",
                (999,),
            )

    finally:
        connection.close()


def test_order_item_requires_existing_order(
    database_path,
    customer_and_product,
):
    _, product_id = customer_and_product
    connection = get_connection(database_path)

    try:
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                """
                INSERT INTO order_items (
                    order_id,
                    product_id,
                    product_name,
                    unit_price,
                    quantity
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (999, product_id, "Keyboard", "100", 1),
            )

    finally:
        connection.close()


def test_order_item_requires_existing_product(
    database_path,
    customer_and_product,
):
    customer_id, _ = customer_and_product
    connection = get_connection(database_path)

    try:
        order_cursor = connection.execute(
            "INSERT INTO orders (customer_id) VALUES (?)",
            (customer_id,),
        )

        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                """
                INSERT INTO order_items (
                    order_id,
                    product_id,
                    product_name,
                    unit_price,
                    quantity
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (order_cursor.lastrowid, 999, "Keyboard", "100", 1),
            )

    finally:
        connection.close()


@pytest.mark.parametrize("quantity", [0, -1, -10])
def test_order_item_rejects_invalid_quantity(
    database_path,
    customer_and_product,
    quantity,
):
    customer_id, product_id = customer_and_product
    connection = get_connection(database_path)

    try:
        order_cursor = connection.execute(
            "INSERT INTO orders (customer_id) VALUES (?)",
            (customer_id,),
        )

        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                """
                INSERT INTO order_items (
                    order_id,
                    product_id,
                    product_name,
                    unit_price,
                    quantity
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    order_cursor.lastrowid,
                    product_id,
                    "Keyboard",
                    "100",
                    quantity,
                ),
            )

    finally:
        connection.close()


@pytest.mark.parametrize(
    "discount",
    ["-1", "100.01", "101"],
)
def test_order_item_rejects_invalid_discount(
    database_path,
    customer_and_product,
    discount,
):
    customer_id, product_id = customer_and_product
    connection = get_connection(database_path)

    try:
        order_cursor = connection.execute(
            "INSERT INTO orders (customer_id) VALUES (?)",
            (customer_id,),
        )

        with pytest.raises(sqlite3.IntegrityError):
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
                    order_cursor.lastrowid,
                    product_id,
                    "Keyboard",
                    "100",
                    1,
                    discount,
                ),
            )

    finally:
        connection.close()


def test_order_cannot_be_deleted_with_items(
    database_path,
    customer_and_product,
):
    customer_id, product_id = customer_and_product
    connection = get_connection(database_path)

    try:
        order_cursor = connection.execute(
            "INSERT INTO orders (customer_id) VALUES (?)",
            (customer_id,),
        )

        connection.execute(
            """
            INSERT INTO order_items (
                order_id,
                product_id,
                product_name,
                unit_price,
                quantity
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                order_cursor.lastrowid,
                product_id,
                "Keyboard",
                "100",
                1,
            ),
        )

        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                "DELETE FROM orders WHERE id = ?",
                (order_cursor.lastrowid,),
            )

    finally:
        connection.close()


def test_customer_cannot_be_deleted_with_orders(
    database_path,
    customer_and_product,
):
    customer_id, _ = customer_and_product
    connection = get_connection(database_path)

    try:
        connection.execute(
            "INSERT INTO orders (customer_id) VALUES (?)",
            (customer_id,),
        )

        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                "DELETE FROM customers WHERE id = ?",
                (customer_id,),
            )

    finally:
        connection.close()


def test_product_cannot_be_deleted_with_order_items(
    database_path,
    customer_and_product,
):
    customer_id, product_id = customer_and_product
    connection = get_connection(database_path)

    try:
        order_cursor = connection.execute(
            "INSERT INTO orders (customer_id) VALUES (?)",
            (customer_id,),
        )

        connection.execute(
            """
            INSERT INTO order_items (
                order_id,
                product_id,
                product_name,
                unit_price,
                quantity
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                order_cursor.lastrowid,
                product_id,
                "Keyboard",
                "100",
                1,
            ),
        )

        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                "DELETE FROM products WHERE id = ?",
                (product_id,),
            )

    finally:
        connection.close()


def test_order_rejects_invalid_status(
    database_path,
    customer_and_product,
):
    customer_id, _ = customer_and_product
    connection = get_connection(database_path)

    try:
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                """
                INSERT INTO orders (customer_id, status)
                VALUES (?, ?)
                """,
                (customer_id, "INVALID"),
            )

    finally:
        connection.close()
