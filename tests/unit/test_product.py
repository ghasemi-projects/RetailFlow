
from decimal import Decimal

import pytest

from retailflow.models.product import Product


def test_product_creation():
    product = Product("Laptop", Decimal(1500), 10)

    assert product.name == "Laptop"
    assert product.price == Decimal(1500)
    assert product.stock == 10


def test_product_price_update():
    product = Product("Laptop", Decimal(1500), 10)

    product.price = Decimal(2000)

    assert product.price == Decimal(2000)


def test_products_are_independent():
    product1 = Product("Laptop", Decimal(1500), 10)
    product2 = Product("Mobile", Decimal(800), 20)

    product1.price = Decimal(2000)

    assert product1.price == Decimal(2000)
    assert product2.price == Decimal(800)


def test_negative_price():
    with pytest.raises(ValueError):
        Product("Laptop", Decimal(-100), 10)


def test_invalid_price_type():
    with pytest.raises(TypeError):
        Product("Laptop", "expensive", 10)


def test_negative_stock():
    with pytest.raises(ValueError):
        Product("Laptop", Decimal(1500), -5)


def test_product_name_whitespace_is_removed():
    product = Product("   Laptop   ", Decimal(1500), 10)

    assert product.name == "Laptop"


def test_empty_product_name():
    with pytest.raises(ValueError):
        Product("   ", Decimal(1500), 10)


def test_invalid_product_name_type():
    with pytest.raises(TypeError):
        Product(123, Decimal(1500), 10)


def test_price_rejects_float():
    with pytest.raises(TypeError):
        Product("Laptop", 1500.50, 10)


def test_price_rejects_nan():
    with pytest.raises(ValueError):
        Product("Laptop", Decimal("NaN"), 10)


def test_price_rejects_infinity():
    with pytest.raises(ValueError):
        Product("Laptop", Decimal("Infinity"), 10)


def test_add_stock():
    product = Product("Laptop", Decimal(1500), 10)

    product.add_stock(5)

    assert product.stock == 15


def test_remove_stock():
    product = Product("Laptop", Decimal(1500), 10)

    product.remove_stock(3)

    assert product.stock == 7


def test_remove_more_than_available_stock():
    product = Product("Laptop", Decimal(1500), 10)

    with pytest.raises(ValueError, match="Insufficient stock"):
        product.remove_stock(15)


def test_add_stock_with_invalid_quantity():
    product = Product("Laptop", Decimal(1500), 10)

    with pytest.raises(ValueError):
        product.add_stock(0)


def test_remove_stock_with_invalid_quantity():
    product = Product("Laptop", Decimal(1500), 10)

    with pytest.raises(ValueError):
        product.remove_stock(-2)


def test_get_inventory_value():
    product = Product("Laptop", Decimal("1500.50"), 10)

    assert product.get_inventory_value() == Decimal("15005.00")


def test_inventory_value_after_stock_removal():
    product = Product("Laptop", Decimal(1500), 10)

    product.remove_stock(4)

    assert product.get_inventory_value() == Decimal(9000)


def test_apply_discount():
    product = Product("Laptop", Decimal(1500), 10)

    product.apply_discount(Decimal(10))

    assert product.price == Decimal(1500)
    assert product.discount_percentage == Decimal(10)
    assert product.discounted_price == Decimal(1350)


def test_apply_full_discount():
    product = Product("Laptop", Decimal(1500), 10)

    product.apply_discount(Decimal(100))

    assert product.discounted_price == Decimal(0)


def test_apply_zero_discount():
    product = Product("Laptop", Decimal(1500), 10)

    product.apply_discount(Decimal(0))

    assert product.discounted_price == Decimal(1500)


def test_discount_greater_than_100():
    product = Product("Laptop", Decimal(1500), 10)

    with pytest.raises(ValueError):
        product.apply_discount(Decimal(110))


def test_negative_discount():
    product = Product("Laptop", Decimal(1500), 10)

    with pytest.raises(ValueError):
        product.apply_discount(Decimal(-10))


def test_invalid_discount_type():
    product = Product("Laptop", Decimal(1500), 10)

    with pytest.raises(TypeError):
        product.apply_discount(10)

def test_discounted_price_updates_when_base_price_changes():
    product = Product("Laptop", Decimal(1500), 10)
    product.apply_discount(Decimal(10))

    product.price = Decimal(2000)

    assert product.price == Decimal(2000)
    assert product.discounted_price == Decimal(1800)


def test_new_discount_replaces_previous_discount():
    product = Product("Laptop", Decimal(1500), 10)

    product.apply_discount(Decimal(10))
    product.apply_discount(Decimal(20))

    assert product.discount_percentage == Decimal(20)
    assert product.discounted_price == Decimal(1200)