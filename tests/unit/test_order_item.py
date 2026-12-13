
from decimal import Decimal

import pytest

from retailflow.models.order_item import OrderItem


@pytest.fixture
def order_item() -> OrderItem:
    return OrderItem(
        product_id=1,
        product_name="Keyboard",
        unit_price=Decimal(100),
        quantity=2,
        discount_percentage=Decimal(10),
    )


def test_order_item_creation(order_item: OrderItem) -> None:
    assert order_item.product_id == 1
    assert order_item.product_name == "Keyboard"
    assert order_item.unit_price == Decimal(100)
    assert order_item.quantity == 2
    assert order_item.discount_percentage == Decimal(10)


def test_default_discount_is_zero() -> None:
    item = OrderItem(
        product_id=1,
        product_name="Keyboard",
        unit_price=Decimal(100),
        quantity=2,
    )

    assert item.discount_percentage == Decimal(0)
    assert item.total == Decimal(200)


def test_product_name_is_stripped() -> None:
    item = OrderItem(
        1, " Keyboard ", Decimal(100), 1
    )

    assert item.product_name == "Keyboard"


def test_empty_product_name_is_rejected() -> None:
    with pytest.raises(ValueError):
        OrderItem(1, "   ", Decimal(100), 1)


def test_non_string_product_name_is_rejected() -> None:
    with pytest.raises(TypeError):
        OrderItem(1, 123, Decimal(100), 1)


@pytest.mark.parametrize("product_id", [0, -1])
def test_non_positive_product_id_is_rejected(
    product_id: int,
) -> None:
    with pytest.raises(ValueError):
        OrderItem(product_id, "Keyboard", Decimal(100), 1)


@pytest.mark.parametrize("product_id", [True, 1.5, "1"])
def test_invalid_product_id_type_is_rejected(
    product_id: object,
) -> None:
    with pytest.raises(TypeError):
        OrderItem(product_id, "Keyboard", Decimal(100), 1)


@pytest.mark.parametrize(
    "price",
    [Decimal(-1), Decimal("NaN"), Decimal("Infinity")],
)
def test_invalid_unit_price_value_is_rejected(
    price: Decimal,
) -> None:
    with pytest.raises(ValueError):
        OrderItem(1, "Keyboard", price, 1)


@pytest.mark.parametrize("price", [100, 100.0, "100"])
def test_non_decimal_unit_price_is_rejected(
    price: object,
) -> None:
    with pytest.raises(TypeError):
        OrderItem(1, "Keyboard", price, 1)


@pytest.mark.parametrize("quantity", [0, -1])
def test_non_positive_quantity_is_rejected(
    quantity: int,
) -> None:
    with pytest.raises(ValueError):
        OrderItem(1, "Keyboard", Decimal(100), quantity)


@pytest.mark.parametrize("quantity", [True, 1.5, "2"])
def test_invalid_quantity_type_is_rejected(
    quantity: object,
) -> None:
    with pytest.raises(TypeError):
        OrderItem(1, "Keyboard", Decimal(100), quantity)


@pytest.mark.parametrize(
    "discount",
    [
        Decimal(-1),
        Decimal("100.01"),
        Decimal("NaN"),
        Decimal("Infinity"),
    ],
)
def test_invalid_discount_value_is_rejected(
    discount: Decimal,
) -> None:
    with pytest.raises(ValueError):
        OrderItem(
            1,
            "Keyboard",
            Decimal(100),
            1,
            discount,
        )


@pytest.mark.parametrize("discount", [10, 10.0, "10"])
def test_non_decimal_discount_is_rejected(
    discount: object,
) -> None:
    with pytest.raises(TypeError):
        OrderItem(
            1,
            "Keyboard",
            Decimal(100),
            1,
            discount,
        )


def test_subtotal_calculation(order_item: OrderItem) -> None:
    assert order_item.subtotal == Decimal(200)


def test_discount_amount_calculation(
    order_item: OrderItem,
) -> None:
    assert order_item.discount_amount == Decimal(20)


def test_total_calculation(order_item: OrderItem) -> None:
    assert order_item.total == Decimal(180)


def test_full_discount_results_in_zero_total() -> None:
    item = OrderItem(
        1,
        "Keyboard",
        Decimal(100),
        2,
        Decimal(100),
    )

    assert item.subtotal == Decimal(200)
    assert item.discount_amount == Decimal(200)
    assert item.total == Decimal(0)


def test_zero_price_results_in_zero_total() -> None:
    item = OrderItem(
        1,
        "Free item",
        Decimal(0),
        3,
        Decimal(10),
    )

    assert item.total == Decimal(0)
