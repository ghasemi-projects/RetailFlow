
import sqlite3
from decimal import Decimal

import pytest

from retailflow.database.connection import get_connection
from retailflow.database.schema import create_tables
from retailflow.models.order import Order
from retailflow.models.order_item import OrderItem
from retailflow.models.product import Product
from retailflow.repositories.order_repository import OrderRepository
from retailflow.repositories.product_repository import ProductRepository


@pytest.fixture
def database_path(tmp_path):
    """Create an isolated database for each test."""
    path = tmp_path / "test_orders.db"
    create_tables(path)

    connection = get_connection(path)

    try:
        connection.execute(
            """
            INSERT INTO customers (full_name, email, phone)
            VALUES (?, ?, ?)
            """,
            ("Test Customer", "test@example.com", "09123456789"),
        )
        connection.commit()
    finally:
        connection.close()

    return path


@pytest.fixture
def customer_and_product(database_path):
    """Create a customer and product for order tests."""
    connection = get_connection(database_path)

    try:
        customer = connection.execute(
            "SELECT id FROM customers WHERE email = ?",
            ("test@example.com",),
        ).fetchone()

        customer_id = customer["id"]
    finally:
        connection.close()

    products = ProductRepository(database_path)

    product_id = products.add(
        Product(
            name="Keyboard",
            price=Decimal(100),
            stock=20,
        )
    )

    return customer_id, product_id


@pytest.fixture
def sample_order(customer_and_product):
    """Create an order containing two items."""
    customer_id, product_id = customer_and_product

    return Order(
        customer_id=customer_id,
        items=[
            OrderItem(
                product_id=product_id,
                product_name="Keyboard",
                unit_price=Decimal(100),
                quantity=2,
                discount_percentage=Decimal(10),
            ),
            OrderItem(
                product_id=product_id,
                product_name="Keyboard",
                unit_price=Decimal(100),
                quantity=1,
            ),
        ],
    )


@pytest.fixture
def repository(database_path):
    """Provide an order repository using the test database."""
    return OrderRepository(database_path)


def test_add_order(repository, sample_order):
    order_id = repository.add(sample_order)

    assert isinstance(order_id, int)
    assert order_id > 0


def test_add_order_saves_all_items(repository, sample_order):
    order_id = repository.add(sample_order)

    saved_order = repository.get_by_id(order_id)

    assert saved_order is not None
    assert len(saved_order.items) == 2
    assert saved_order.items[0].quantity == 2
    assert saved_order.items[1].quantity == 1


def test_add_order_preserves_decimal_values(repository, sample_order):
    order_id = repository.add(sample_order)

    saved_order = repository.get_by_id(order_id)

    assert saved_order is not None
    assert saved_order.items[0].unit_price == Decimal(100)
    assert saved_order.items[0].discount_percentage == Decimal(10)
    assert saved_order.total == Decimal(280)


def test_add_order_rolls_back_if_an_item_fails(
    repository,
    database_path,
    sample_order,
):
    sample_order.items.append(
        OrderItem(
            product_id=999,
            product_name="Missing Product",
            unit_price=Decimal(50),
            quantity=1,
        )
    )

    with pytest.raises(sqlite3.IntegrityError):
        repository.add(sample_order)

    connection = get_connection(database_path)

    try:
        order_count = connection.execute(
            "SELECT COUNT(*) AS count FROM orders"
        ).fetchone()["count"]

        item_count = connection.execute(
            "SELECT COUNT(*) AS count FROM order_items"
        ).fetchone()["count"]
    finally:
        connection.close()

    assert order_count == 0
    assert item_count == 0


def test_get_by_id_returns_none_for_missing_order(repository):
    assert repository.get_by_id(999) is None


def test_get_by_customer_id(repository, sample_order):
    repository.add(sample_order)
    repository.add(sample_order)

    orders = repository.get_by_customer_id(
        sample_order.customer_id
    )

    assert len(orders) == 2

    assert all(
        order.customer_id == sample_order.customer_id
        for order in orders
    )


def test_get_all(repository, sample_order):
    repository.add(sample_order)
    repository.add(sample_order)

    orders = repository.get_all()

    assert len(orders) == 2


def test_update_status(repository, sample_order):
    order_id = repository.add(sample_order)

    result = repository.update_status(
        order_id,
        "confirmed",
    )

    assert result is True

    saved_order = repository.get_by_id(order_id)

    assert saved_order is not None
    assert saved_order.status == "CONFIRMED"


def test_update_status_returns_false_for_missing_order(repository):
    result = repository.update_status(999, "CONFIRMED")

    assert result is False


def test_update_status_rejects_invalid_status(
    repository,
    sample_order,
):
    order_id = repository.add(sample_order)

    with pytest.raises(ValueError):
        repository.update_status(order_id, "INVALID")


def test_update_status_rejects_non_string_status(repository):
    with pytest.raises(TypeError):
        repository.update_status(1, 123)
