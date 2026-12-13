
import sqlite3
from decimal import Decimal

import pytest

from retailflow.database.connection import get_connection
from retailflow.database.schema import create_tables
from retailflow.exceptions import (
    OrderCannotBeCancelledError,
    OrderNotFoundError,
)
from retailflow.models.customer import Customer
from retailflow.models.order import Order
from retailflow.models.order_item import OrderItem
from retailflow.models.product import Product
from retailflow.repositories.customer_repository import CustomerRepository
from retailflow.repositories.inventory_repository import InventoryRepository
from retailflow.repositories.order_repository import OrderRepository
from retailflow.repositories.product_repository import ProductRepository
from retailflow.services.order_service import OrderService


@pytest.fixture
def database_path(tmp_path):
    """Create an isolated database for each test."""
    path = tmp_path / "test_order_cancellation.db"
    create_tables(path)
    return path


@pytest.fixture
def repositories(database_path):
    """Create repositories using the test database."""
    return {
        "customers": CustomerRepository(database_path),
        "products": ProductRepository(database_path),
        "inventory": InventoryRepository(database_path),
        "orders": OrderRepository(database_path),
    }


@pytest.fixture
def sample_order(repositories):
    """Create a customer, products, and a saved order."""
    customer_id = repositories["customers"].add(
        Customer(
            full_name="Test Customer",
            email="test@example.com",
            phone="09123456789",
        )
    )

    keyboard_id = repositories["products"].add(
        Product(
            name="Keyboard",
            price=Decimal(100),
            stock=10,
        )
    )

    mouse_id = repositories["products"].add(
        Product(
            name="Mouse",
            price=Decimal(50),
            stock=5,
        )
    )

    service = OrderService(
        database_path=repositories["products"].database_path
    )

    order = Order(
        customer_id=customer_id,
        items=[
            OrderItem(
                product_id=keyboard_id,
                product_name="Keyboard",
                unit_price=Decimal(100),
                quantity=3,
            ),
            OrderItem(
                product_id=mouse_id,
                product_name="Mouse",
                unit_price=Decimal(50),
                quantity=2,
            ),
        ],
    )

    order_id = service.create_order(order)

    return {
        "service": service,
        "order_id": order_id,
        "keyboard_id": keyboard_id,
        "mouse_id": mouse_id,
    }


def test_cancel_order_restores_product_stock(
    repositories,
    sample_order,
):
    service = sample_order["service"]

    service.cancel_order(sample_order["order_id"])

    keyboard = repositories["products"].get_by_id(
        sample_order["keyboard_id"]
    )
    mouse = repositories["products"].get_by_id(
        sample_order["mouse_id"]
    )

    assert keyboard.stock == 10
    assert mouse.stock == 5


def test_cancel_order_updates_status(
    repositories,
    sample_order,
):
    service = sample_order["service"]

    service.cancel_order(sample_order["order_id"])

    saved_order = repositories["orders"].get_by_id(
        sample_order["order_id"]
    )

    assert saved_order is not None
    assert saved_order.status == "CANCELLED"


def test_cancel_order_records_inventory_transactions(
    repositories,
    sample_order,
):
    service = sample_order["service"]

    service.cancel_order(sample_order["order_id"])

    keyboard_transactions = (
        repositories["inventory"].get_by_product_id(
            sample_order["keyboard_id"]
        )
    )

    mouse_transactions = (
        repositories["inventory"].get_by_product_id(
            sample_order["mouse_id"]
        )
    )

    keyboard_in = [
        transaction
        for transaction in keyboard_transactions
        if transaction.transaction_type == "IN"
    ]

    mouse_in = [
        transaction
        for transaction in mouse_transactions
        if transaction.transaction_type == "IN"
    ]

    assert len(keyboard_in) == 1
    assert keyboard_in[0].quantity == 3

    assert len(mouse_in) == 1
    assert mouse_in[0].quantity == 2


def test_cancel_order_rejects_missing_order(
    sample_order,
):
    service = sample_order["service"]

    with pytest.raises(OrderNotFoundError):
        service.cancel_order(999)


def test_cancel_order_cannot_be_cancelled_twice(
    repositories,
    sample_order,
):
    service = sample_order["service"]
    order_id = sample_order["order_id"]

    service.cancel_order(order_id)

    with pytest.raises(OrderCannotBeCancelledError):
        service.cancel_order(order_id)

    keyboard = repositories["products"].get_by_id(
        sample_order["keyboard_id"]
    )

    assert keyboard.stock == 10


def test_cancel_order_rejects_shipped_order(
    repositories,
    sample_order,
):
    service = sample_order["service"]
    order_id = sample_order["order_id"]

    repositories["orders"].update_status(
        order_id,
        "SHIPPED",
    )

    with pytest.raises(OrderCannotBeCancelledError):
        service.cancel_order(order_id)

    keyboard = repositories["products"].get_by_id(
        sample_order["keyboard_id"]
    )

    assert keyboard.stock == 7


def test_cancel_order_rolls_back_if_inventory_transaction_fails(
    repositories,
    sample_order,
    database_path,
):
    service = sample_order["service"]
    order_id = sample_order["order_id"]
    mouse_id = sample_order["mouse_id"]

    connection = get_connection(database_path)

    try:
        connection.execute(
            f"""
            CREATE TRIGGER reject_cancellation_transaction
            BEFORE INSERT ON inventory_transactions
            WHEN NEW.product_id = {mouse_id}
            AND NEW.transaction_type = 'IN'
            BEGIN
                SELECT RAISE(
                    ABORT,
                    'Cancellation transaction rejected'
                );
            END;
            """
        )
        connection.commit()
    finally:
        connection.close()

    with pytest.raises(sqlite3.IntegrityError):
        service.cancel_order(order_id)

    saved_order = repositories["orders"].get_by_id(order_id)

    assert saved_order is not None
    assert saved_order.status == "PENDING"

    keyboard = repositories["products"].get_by_id(
        sample_order["keyboard_id"]
    )
    mouse = repositories["products"].get_by_id(mouse_id)

    assert keyboard.stock == 7
    assert mouse.stock == 3

    keyboard_transactions = (
        repositories["inventory"].get_by_product_id(
            sample_order["keyboard_id"]
        )
    )

    mouse_transactions = (
        repositories["inventory"].get_by_product_id(mouse_id)
    )

    assert not any(
        transaction.transaction_type == "IN"
        for transaction in keyboard_transactions
    )

    assert not any(
        transaction.transaction_type == "IN"
        for transaction in mouse_transactions
    )


def test_cancel_order_restores_duplicate_product_quantity(
    repositories,
    database_path,
):
    customer_id = repositories["customers"].add(
        Customer(
            full_name="Duplicate Test",
            email="duplicate@example.com",
            phone="09123456789",
        )
    )

    keyboard_id = repositories["products"].add(
        Product(
            name="Keyboard",
            price=Decimal(100),
            stock=10,
        )
    )

    service = OrderService(database_path=database_path)

    order = Order(
        customer_id=customer_id,
        items=[
            OrderItem(
                product_id=keyboard_id,
                product_name="Keyboard",
                unit_price=Decimal(100),
                quantity=2,
            ),
            OrderItem(
                product_id=keyboard_id,
                product_name="Keyboard",
                unit_price=Decimal(100),
                quantity=3,
            ),
        ],
    )

    order_id = service.create_order(order)

    keyboard = repositories["products"].get_by_id(keyboard_id)
    assert keyboard.stock == 5

    service.cancel_order(order_id)

    keyboard = repositories["products"].get_by_id(keyboard_id)
    assert keyboard.stock == 10

    transactions = (
        repositories["inventory"].get_by_product_id(keyboard_id)
    )

    incoming_transactions = [
        transaction
        for transaction in transactions
        if transaction.transaction_type == "IN"
    ]

    assert len(incoming_transactions) == 1
    assert incoming_transactions[0].quantity == 5
