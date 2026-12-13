
from decimal import Decimal

import pytest

from retailflow.database.schema import create_tables
from retailflow.models.product import Product
from retailflow.repositories.product_repository import ProductRepository


@pytest.fixture
def repository(tmp_path):
    database_path = tmp_path / "test_retailflow.db"

    create_tables(database_path)

    return ProductRepository(database_path)


def test_add_product(repository):
    product = Product("Laptop", Decimal(25000), 10)

    product_id = repository.add(product)

    assert isinstance(product_id, int)
    assert product_id > 0


def test_get_product_by_id(repository):
    product = Product("Laptop", Decimal(25000), 10)
    product_id = repository.add(product)

    result = repository.get_by_id(product_id)

    assert result is not None
    assert result.name == "Laptop"
    assert result.price == Decimal(25000)
    assert result.stock == 10


def test_get_by_id_returns_none_for_missing_product(repository):
    result = repository.get_by_id(99999)

    assert result is None


def test_get_all_products(repository):
    repository.add(Product("Laptop", Decimal(25000), 10))
    repository.add(Product("Mouse", Decimal(500), 20))

    products = repository.get_all()

    assert len(products) == 2
    assert products[0].name == "Laptop"
    assert products[1].name == "Mouse"


def test_update_product(repository):
    product = Product("Laptop", Decimal(25000), 10)
    product_id = repository.add(product)

    updated_product = Product("Gaming Laptop", Decimal(35000), 5)

    result = repository.update(product_id, updated_product)

    assert result is True

    saved_product = repository.get_by_id(product_id)

    assert saved_product is not None
    assert saved_product.name == "Gaming Laptop"
    assert saved_product.price == Decimal(35000)
    assert saved_product.stock == 5


def test_update_returns_false_for_missing_product(repository):
    product = Product("Laptop", Decimal(25000), 10)

    result = repository.update(99999, product)

    assert result is False


def test_delete_product(repository):
    product = Product("Laptop", Decimal(25000), 10)
    product_id = repository.add(product)

    result = repository.delete(product_id)

    assert result is True
    assert repository.get_by_id(product_id) is None


def test_delete_returns_false_for_missing_product(repository):
    result = repository.delete(99999)

    assert result is False


def test_discount_is_preserved(repository):
    product = Product("Laptop", Decimal(25000), 10)
    product.apply_discount(Decimal("15.5"))

    product_id = repository.add(product)

    saved_product = repository.get_by_id(product_id)

    assert saved_product is not None
    assert saved_product.discount_percentage == Decimal("15.5")
    assert saved_product.discounted_price == Decimal("21125.000")
