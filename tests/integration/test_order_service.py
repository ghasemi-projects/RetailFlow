
import sqlite3
from decimal import Decimal

import pytest

from retailflow.database.connection import get_connection
from retailflow.database.schema import create_tables
from retailflow.exceptions import (
    CustomerNotFoundError,
    InsufficientStockError,
    OrderCannotBeCancelledError,
    OrderNotFoundError,
    ProductNotFoundError,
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
    path = tmp_path / "test_order_service.db"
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
def sample_data(repositories):
    """Create a customer and two products."""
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

    return customer_id, keyboard_id, mouse_id


@pytest.fixture
def service(database_path):
    """Provide an OrderService using the test database."""
    return OrderService(database_path=database_path)


def test_create_order_saves_order_and_reduces_stock(
    service,
    repositories,
    sample_data,
):
    customer_id, keyboard_id, mouse_id = sample_data

    order = Order(
        customer_id=customer_id,
        items=[
            OrderItem(
                product_id=keyboard_id,
                product_name="Incorrect Name",
                unit_price=Decimal(1),
                quantity=3,
            ),
            OrderItem(
                product_id=mouse_id,
                product_name="Incorrect Name",
                unit_price=Decimal(1),
                quantity=2,
            ),
        ],
    )

    order_id = service.create_order(order)

    saved_order = repositories["orders"].get_by_id(order_id)

    assert saved_order is not None
    assert saved_order.customer_id == customer_id
    assert len(saved_order.items) == 2

    assert saved_order.items[0].product_name == "Keyboard"
    assert saved_order.items[0].unit_price == Decimal(100)

    assert saved_order.items[1].product_name == "Mouse"
    assert saved_order.items[1].unit_price == Decimal(50)

    keyboard = repositories["products"].get_by_id(keyboard_id)
    mouse = repositories["products"].get_by_id(mouse_id)

    assert keyboard.stock == 7
    assert mouse.stock == 3


def test_create_order_uses_database_discount(
    service,
    repositories,
    sample_data,
    database_path,
):
    customer_id, keyboard_id, _ = sample_data

    connection = get_connection(database_path)

    try:
        connection.execute(
            """
            UPDATE products
            SET discount_percentage = ?
            WHERE id = ?
            """,
            ("20", keyboard_id),
        )
        connection.commit()
    finally:
        connection.close()

    order = Order(
        customer_id=customer_id,
        items=[
            OrderItem(
                product_id=keyboard_id,
                product_name="Keyboard",
                unit_price=Decimal(100),
                quantity=2,
                discount_percentage=Decimal(0),
            )
        ],
    )

    order_id = service.create_order(order)

    saved_order = repositories["orders"].get_by_id(order_id)

    assert saved_order is not None
    assert saved_order.items[0].discount_percentage == Decimal(20)
    assert saved_order.total == Decimal(160)


def test_create_order_records_inventory_transactions(
    service,
    repositories,
    sample_data,
):
    customer_id, keyboard_id, mouse_id = sample_data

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

    keyboard_transactions = (
        repositories["inventory"].get_by_product_id(keyboard_id)
    )
    mouse_transactions = (
        repositories["inventory"].get_by_product_id(mouse_id)
    )

    assert len(keyboard_transactions) == 1
    assert len(mouse_transactions) == 1

    assert keyboard_transactions[0].transaction_type == "OUT"
    assert keyboard_transactions[0].quantity == 3
    assert keyboard_transactions[0].note == f"Order #{order_id}"

    assert mouse_transactions[0].transaction_type == "OUT"
    assert mouse_transactions[0].quantity == 2
    assert mouse_transactions[0].note == f"Order #{order_id}"


def test_create_order_rejects_missing_customer(
    service,
    sample_data,
):
    _, keyboard_id, _ = sample_data

    order = Order(
        customer_id=999,
        items=[
            OrderItem(
                product_id=keyboard_id,
                product_name="Keyboard",
                unit_price=Decimal(100),
                quantity=1,
            )
        ],
    )

    with pytest.raises(CustomerNotFoundError):
        service.create_order(order)


def test_create_order_rejects_missing_product(
    service,
    sample_data,
):
    customer_id, _, _ = sample_data

    order = Order(
        customer_id=customer_id,
        items=[
            OrderItem(
                product_id=999,
                product_name="Missing Product",
                unit_price=Decimal(100),
                quantity=1,
            )
        ],
    )

    with pytest.raises(ProductNotFoundError):
        service.create_order(order)


def test_create_order_rejects_insufficient_stock(
    service,
    repositories,
    sample_data,
):
    customer_id, keyboard_id, _ = sample_data

    order = Order(
        customer_id=customer_id,
        items=[
            OrderItem(
                product_id=keyboard_id,
                product_name="Keyboard",
                unit_price=Decimal(100),
                quantity=20,
            )
        ],
    )

    with pytest.raises(InsufficientStockError):
        service.create_order(order)

    assert repositories["orders"].get_all() == []

    keyboard = repositories["products"].get_by_id(keyboard_id)

    assert keyboard.stock == 10
    assert repositories["inventory"].get_all() == []


def test_create_order_checks_total_quantity_of_duplicate_products(
    service,
    repositories,
    sample_data,
):
    customer_id, keyboard_id, _ = sample_data

    order = Order(
        customer_id=customer_id,
        items=[
            OrderItem(
                product_id=keyboard_id,
                product_name="Keyboard",
                unit_price=Decimal(100),
                quantity=6,
            ),
            OrderItem(
                product_id=keyboard_id,
                product_name="Keyboard",
                unit_price=Decimal(100),
                quantity=5,
            ),
        ],
    )

    with pytest.raises(InsufficientStockError):
        service.create_order(order)

    assert repositories["orders"].get_all() == []

    keyboard = repositories["products"].get_by_id(keyboard_id)

    assert keyboard.stock == 10


def test_create_order_preserves_duplicate_items_but_deducts_total_stock(
    service,
    repositories,
    sample_data,
):
    customer_id, keyboard_id, _ = sample_data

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

    saved_order = repositories["orders"].get_by_id(order_id)

    assert saved_order is not None
    assert len(saved_order.items) == 2

    keyboard = repositories["products"].get_by_id(keyboard_id)

    assert keyboard.stock == 5

    transactions = (
        repositories["inventory"].get_by_product_id(keyboard_id)
    )

    assert len(transactions) == 1
    assert transactions[0].quantity == 5


def test_create_order_rolls_back_if_inventory_transaction_fails(
    service,
    repositories,
    sample_data,
    database_path,
):
    customer_id, keyboard_id, mouse_id = sample_data

    connection = get_connection(database_path)

    try:
        connection.execute(
            f"""
            CREATE TRIGGER reject_mouse_transaction
            BEFORE INSERT ON inventory_transactions
            WHEN NEW.product_id = {mouse_id}
            BEGIN
                SELECT RAISE(
                    ABORT,
                    'Inventory transaction rejected'
                );
            END;
            """
        )
        connection.commit()
    finally:
        connection.close()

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
                product_id=mouse_id,
                product_name="Mouse",
                unit_price=Decimal(50),
                quantity=1,
            ),
        ],
    )

    with pytest.raises(sqlite3.IntegrityError):
        service.create_order(order)

    assert repositories["orders"].get_all() == []

    keyboard = repositories["products"].get_by_id(keyboard_id)
    mouse = repositories["products"].get_by_id(mouse_id)

    assert keyboard.stock == 10
    assert mouse.stock == 5

    assert repositories["inventory"].get_all() == []


def test_create_order_rejects_empty_order(
    service,
    sample_data,
):
    customer_id, _, _ = sample_data

    order = Order(customer_id=customer_id)

    with pytest.raises(ValueError):
        service.create_order(order)


def test_cancel_order_restores_stock_and_updates_status(
    service,
    repositories,
    sample_data,
):
    customer_id, keyboard_id, mouse_id = sample_data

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

    service.cancel_order(order_id)

    saved_order = repositories["orders"].get_by_id(order_id)

    assert saved_order is not None
    assert saved_order.status == "CANCELLED"

    keyboard = repositories["products"].get_by_id(keyboard_id)
    mouse = repositories["products"].get_by_id(mouse_id)

    assert keyboard.stock == 10
    assert mouse.stock == 5


def test_cancel_order_records_inventory_in_transactions(
    service,
    repositories,
    sample_data,
):
    customer_id, keyboard_id, mouse_id = sample_data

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

    service.cancel_order(order_id)

    keyboard_transactions = (
        repositories["inventory"].get_by_product_id(keyboard_id)
    )
    mouse_transactions = (
        repositories["inventory"].get_by_product_id(mouse_id)
    )

    assert len(keyboard_transactions) == 2
    assert len(mouse_transactions) == 2

    assert keyboard_transactions[0].transaction_type == "OUT"
    assert keyboard_transactions[1].transaction_type == "IN"
    assert keyboard_transactions[1].quantity == 3
    assert keyboard_transactions[1].note == (
        f"Cancellation of order #{order_id}"
    )

    assert mouse_transactions[0].transaction_type == "OUT"
    assert mouse_transactions[1].transaction_type == "IN"
    assert mouse_transactions[1].quantity == 2
    assert mouse_transactions[1].note == (
        f"Cancellation of order #{order_id}"
    )


def test_cancel_order_restores_total_quantity_of_duplicate_products(
    service,
    repositories,
    sample_data,
):
    customer_id, keyboard_id, _ = sample_data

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

    service.cancel_order(order_id)

    keyboard = repositories["products"].get_by_id(keyboard_id)

    assert keyboard.stock == 10

    transactions = (
        repositories["inventory"].get_by_product_id(keyboard_id)
    )

    assert len(transactions) == 2
    assert transactions[1].transaction_type == "IN"
    assert transactions[1].quantity == 5


def test_cancel_order_rejects_missing_order(
    service,
):
    with pytest.raises(OrderNotFoundError):
        service.cancel_order(999)


def test_cancel_order_rejects_already_cancelled_order(
    service,
    repositories,
    sample_data,
):
    customer_id, keyboard_id, _ = sample_data

    order = Order(
        customer_id=customer_id,
        items=[
            OrderItem(
                product_id=keyboard_id,
                product_name="Keyboard",
                unit_price=Decimal(100),
                quantity=2,
            )
        ],
    )

    order_id = service.create_order(order)

    service.cancel_order(order_id)

    with pytest.raises(OrderCannotBeCancelledError):
        service.cancel_order(order_id)

    keyboard = repositories["products"].get_by_id(keyboard_id)

    assert keyboard.stock == 10

    transactions = (
        repositories["inventory"].get_by_product_id(keyboard_id)
    )

    assert len(transactions) == 2


@pytest.mark.parametrize(
    "status",
    ["SHIPPED", "DELIVERED"],
)
def test_cancel_order_rejects_non_cancellable_statuses(
    service,
    repositories,
    sample_data,
    database_path,
    status,
):
    customer_id, keyboard_id, _ = sample_data

    order = Order(
        customer_id=customer_id,
        items=[
            OrderItem(
                product_id=keyboard_id,
                product_name="Keyboard",
                unit_price=Decimal(100),
                quantity=2,
            )
        ],
    )

    order_id = service.create_order(order)

    connection = get_connection(database_path)

    try:
        connection.execute(
            """
            UPDATE orders
            SET status = ?
            WHERE id = ?
            """,
            (status, order_id),
        )
        connection.commit()
    finally:
        connection.close()

    with pytest.raises(OrderCannotBeCancelledError):
        service.cancel_order(order_id)

    saved_order = repositories["orders"].get_by_id(order_id)

    assert saved_order is not None
    assert saved_order.status == status

    keyboard = repositories["products"].get_by_id(keyboard_id)

    assert keyboard.stock == 8

    transactions = (
        repositories["inventory"].get_by_product_id(keyboard_id)
    )

    assert len(transactions) == 1


def test_cancel_order_rolls_back_if_inventory_transaction_fails(
    service,
    repositories,
    sample_data,
    database_path,
):
    customer_id, keyboard_id, mouse_id = sample_data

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
                product_id=mouse_id,
                product_name="Mouse",
                unit_price=Decimal(50),
                quantity=1,
            ),
        ],
    )

    order_id = service.create_order(order)

    connection = get_connection(database_path)

    try:
        connection.execute(
            f"""
            CREATE TRIGGER reject_mouse_in_transaction
            BEFORE INSERT ON inventory_transactions
            WHEN NEW.product_id = {mouse_id}
                AND NEW.transaction_type = 'IN'
            BEGIN
                SELECT RAISE(
                    ABORT,
                    'Inventory transaction rejected'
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

    keyboard = repositories["products"].get_by_id(keyboard_id)
    mouse = repositories["products"].get_by_id(mouse_id)

    assert keyboard.stock == 8
    assert mouse.stock == 4

    keyboard_transactions = (
        repositories["inventory"].get_by_product_id(keyboard_id)
    )
    mouse_transactions = (
        repositories["inventory"].get_by_product_id(mouse_id)
    )

    assert len(keyboard_transactions) == 1
    assert len(mouse_transactions) == 1

    assert keyboard_transactions[0].transaction_type == "OUT"
    assert mouse_transactions[0].transaction_type == "OUT"
