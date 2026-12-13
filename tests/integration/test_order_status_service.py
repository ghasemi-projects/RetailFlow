
from decimal import Decimal

import pytest

from retailflow.exceptions import (
    InvalidOrderStatusTransitionError,
    OrderNotFoundError,
)
from retailflow.models.customer import Customer
from retailflow.models.order import Order
from retailflow.models.order_item import OrderItem
from retailflow.models.product import Product
from retailflow.repositories.customer_repository import CustomerRepository
from retailflow.repositories.order_repository import OrderRepository
from retailflow.repositories.product_repository import ProductRepository
from retailflow.services.order_service import OrderService


@pytest.fixture
def database_path(tmp_path):
    from retailflow.database.schema import create_tables

    path = tmp_path / "test.db"
    create_tables(path)
    return path


@pytest.fixture
def repositories(database_path):
    return {
        "customers": CustomerRepository(database_path),
        "products": ProductRepository(database_path),
        "orders": OrderRepository(database_path),
    }


@pytest.fixture
def service(database_path):
    return OrderService(database_path=database_path)


@pytest.fixture
def sample_order_id(service, repositories):
    customer_id = repositories["customers"].add(
        Customer(
            full_name="Test Customer",
            email="status@example.com",
            phone="09123456789",
        )
    )

    product_id = repositories["products"].add(
        Product(
            name="Keyboard",
            price=Decimal(100),
            stock=10,
        )
    )

    order = Order(
        customer_id=customer_id,
        items=[
            OrderItem(
                product_id=product_id,
                product_name="Keyboard",
                unit_price=Decimal(100),
                quantity=1,
            )
        ],
    )

    return service.create_order(order)


@pytest.mark.parametrize(
    ("transitions", "expected_status"),
    [
        (["CONFIRMED"], "CONFIRMED"),
        (["CONFIRMED", "SHIPPED"], "SHIPPED"),
        (
            ["CONFIRMED", "SHIPPED", "DELIVERED"],
            "DELIVERED",
        ),
    ],
)
def test_update_order_status_allows_valid_transitions(
    service,
    repositories,
    sample_order_id,
    transitions,
    expected_status,
):
    for status in transitions:
        service.update_order_status(sample_order_id, status)

    order = repositories["orders"].get_by_id(sample_order_id)

    assert order.status == expected_status


@pytest.mark.parametrize(
    ("setup_statuses", "target_status"),
    [
        ([], "SHIPPED"),
        (["CONFIRMED"], "DELIVERED"),
        (["CONFIRMED", "SHIPPED"], "CONFIRMED"),
        (["CONFIRMED"], "CANCELLED"),
        (["CONFIRMED", "SHIPPED", "DELIVERED"], "CONFIRMED"),
        (["CONFIRMED", "SHIPPED"], "PENDING"),
    ],
)
def test_update_order_status_rejects_invalid_transitions(
    service,
    sample_order_id,
    setup_statuses,
    target_status,
):
    for status in setup_statuses:
        service.update_order_status(sample_order_id, status)

    with pytest.raises(InvalidOrderStatusTransitionError):
        service.update_order_status(sample_order_id, target_status)


def test_update_order_status_rejects_changes_after_delivery(
    service,
    sample_order_id,
):
    service.update_order_status(sample_order_id, "CONFIRMED")
    service.update_order_status(sample_order_id, "SHIPPED")
    service.update_order_status(sample_order_id, "DELIVERED")

    with pytest.raises(InvalidOrderStatusTransitionError):
        service.update_order_status(sample_order_id, "CONFIRMED")


def test_update_order_status_rejects_changes_after_cancellation(
    service,
    sample_order_id,
):
    service.cancel_order(sample_order_id)

    with pytest.raises(InvalidOrderStatusTransitionError):
        service.update_order_status(sample_order_id, "CONFIRMED")


def test_update_order_status_rejects_missing_order(service):
    with pytest.raises(OrderNotFoundError):
        service.update_order_status(9999, "CONFIRMED")


@pytest.mark.parametrize(
    "invalid_status",
    [
        "",
        "UNKNOWN",
        "PROCESSING",
    ],
)
def test_update_order_status_rejects_invalid_status_values(
    service,
    sample_order_id,
    invalid_status,
):
    with pytest.raises(InvalidOrderStatusTransitionError):
        service.update_order_status(sample_order_id, invalid_status)


def test_update_order_status_normalizes_status(
    service,
    repositories,
    sample_order_id,
):
    service.update_order_status(sample_order_id, " confirmed ")

    order = repositories["orders"].get_by_id(sample_order_id)

    assert order.status == "CONFIRMED"


def test_update_order_status_rejects_non_string_status(
    service,
    sample_order_id,
):
    with pytest.raises(TypeError):
        service.update_order_status(sample_order_id, 123)


@pytest.mark.parametrize(
    "invalid_order_id",
    [
        0,
        -1,
        True,
        1.5,
    ],
)
def test_update_order_status_rejects_invalid_order_id(
    service,
    invalid_order_id,
):
    with pytest.raises((TypeError, ValueError)):
        service.update_order_status(invalid_order_id, "CONFIRMED")
