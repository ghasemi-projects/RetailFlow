
from datetime import datetime
from decimal import Decimal

import pytest

from retailflow.models.order import Order
from retailflow.models.order_item import OrderItem


@pytest.fixture
def first_item() -> OrderItem:
    return OrderItem(
        product_id=1,
        product_name="Keyboard",
        unit_price=Decimal(100),
        quantity=2,
        discount_percentage=Decimal(10),
    )


@pytest.fixture
def second_item() -> OrderItem:
    return OrderItem(
        product_id=2,
        product_name="Mouse",
        unit_price=Decimal(50),
        quantity=1,
    )


@pytest.fixture
def order(
    first_item: OrderItem,
    second_item: OrderItem,
) -> Order:
    return Order(
        customer_id=1,
        items=[first_item, second_item],
    )


def test_order_creation(order: Order) -> None:
    assert order.customer_id == 1
    assert len(order.items) == 2
    assert order.status == "PENDING"
    assert order.order_id is None
    assert isinstance(order.created_at, datetime)


def test_order_can_be_created_without_items() -> None:
    order = Order(customer_id=1)

    assert order.items == []
    assert order.total == Decimal(0)


def test_order_items_are_independent_between_instances() -> None:
    first_order = Order(customer_id=1)
    second_order = Order(customer_id=2)

    first_order.add_item(
        OrderItem(1, "Keyboard", Decimal(100), 1)
    )

    assert len(first_order.items) == 1
    assert second_order.items == []


@pytest.mark.parametrize("customer_id", [0, -1])
def test_invalid_customer_id_value_is_rejected(
    customer_id: int,
) -> None:
    with pytest.raises(ValueError):
        Order(customer_id=customer_id)


@pytest.mark.parametrize("customer_id", [True, 1.5, "1"])
def test_invalid_customer_id_type_is_rejected(
    customer_id: object,
) -> None:
    with pytest.raises(TypeError):
        Order(customer_id=customer_id)


def test_invalid_order_id_value_is_rejected() -> None:
    with pytest.raises(ValueError):
        Order(customer_id=1, order_id=0)


@pytest.mark.parametrize("order_id", [True, 1.5, "1"])
def test_invalid_order_id_type_is_rejected(
    order_id: object,
) -> None:
    with pytest.raises(TypeError):
        Order(customer_id=1, order_id=order_id)


def test_valid_order_id_is_accepted() -> None:
    order = Order(customer_id=1, order_id=10)

    assert order.order_id == 10


@pytest.mark.parametrize(
    "status",
    [
        "PENDING",
        "CONFIRMED",
        "SHIPPED",
        "DELIVERED",
        "CANCELLED",
    ],
)
def test_valid_order_statuses_are_accepted(
    status: str,
) -> None:
    order = Order(customer_id=1, status=status)

    assert order.status == status


def test_order_status_is_normalized() -> None:
    order = Order(customer_id=1, status=" confirmed ")

    assert order.status == "CONFIRMED"


def test_invalid_order_status_is_rejected() -> None:
    with pytest.raises(ValueError):
        Order(customer_id=1, status="INVALID")


def test_non_string_order_status_is_rejected() -> None:
    with pytest.raises(TypeError):
        Order(customer_id=1, status=123)


def test_invalid_items_type_is_rejected() -> None:
    with pytest.raises(TypeError):
        Order(customer_id=1, items="invalid")


def test_invalid_item_in_list_is_rejected() -> None:
    with pytest.raises(TypeError):
        Order(customer_id=1, items=["invalid"])


def test_invalid_created_at_type_is_rejected() -> None:
    with pytest.raises(TypeError):
        Order(customer_id=1, created_at="2026-12-13")


def test_total_calculation(order: Order) -> None:
    assert order.total == Decimal(230)


def test_add_item(
    order: Order,
) -> None:
    new_item = OrderItem(
        3,
        "Monitor",
        Decimal(200),
        1,
    )

    order.add_item(new_item)

    assert len(order.items) == 3
    assert order.total == Decimal(430)


def test_add_invalid_item_is_rejected(
    order: Order,
) -> None:
    with pytest.raises(TypeError):
        order.add_item("invalid")


def test_remove_item(order: Order) -> None:
    order.remove_item(1)

    assert len(order.items) == 1
    assert order.items[0].product_id == 2
    assert order.total == Decimal(50)


def test_remove_nonexistent_item_is_rejected(
    order: Order,
) -> None:
    with pytest.raises(ValueError):
        order.remove_item(999)


@pytest.mark.parametrize("product_id", [True, 1.5, "1"])
def test_remove_item_with_invalid_product_id_type_is_rejected(
    order: Order,
    product_id: object,
) -> None:
    with pytest.raises(TypeError):
        order.remove_item(product_id)


def test_order_total_updates_after_item_removal(
    order: Order,
) -> None:
    original_total = order.total

    order.remove_item(2)

    assert original_total == Decimal(230)
    assert order.total == Decimal(180)


def test_order_total_updates_after_item_quantity_change(
    order: Order,
) -> None:
    order.items[0].quantity = 3

    assert order.total == Decimal(320)
