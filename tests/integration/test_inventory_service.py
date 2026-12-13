
import sqlite3
from decimal import Decimal

import pytest

from retailflow.database.schema import create_tables
from retailflow.exceptions import (
    InsufficientStockError,
    ProductNotFoundError,
)
from retailflow.models.product import Product
from retailflow.repositories.product_repository import ProductRepository
from retailflow.services.inventory_service import InventoryService


def create_test_service(tmp_path):
    database_path = tmp_path / "test_inventory_service.db"
    create_tables(database_path)

    products = ProductRepository(database_path)
    service = InventoryService(database_path=database_path)

    return products, service


def test_stock_in_increases_product_stock(tmp_path):
    products, service = create_test_service(tmp_path)
    product_id = products.add(
        Product("Keyboard", Decimal(100), 10)
    )

    transaction_id = service.stock_in(product_id, 5, "New stock")

    product = products.get_by_id(product_id)

    assert product.stock == 15
    assert transaction_id > 0


def test_stock_out_decreases_product_stock(tmp_path):
    products, service = create_test_service(tmp_path)
    product_id = products.add(
        Product("Keyboard", Decimal(100), 10)
    )

    transaction_id = service.stock_out(product_id, 4, "Customer order")

    product = products.get_by_id(product_id)

    assert product.stock == 6
    assert transaction_id > 0


def test_stock_in_records_inventory_transaction(tmp_path):
    products, service = create_test_service(tmp_path)
    product_id = products.add(
        Product("Keyboard", Decimal(100), 10)
    )

    transaction_id = service.stock_in(product_id, 5)

    transaction = service.inventory_repository.get_by_id(transaction_id)

    assert transaction is not None
    assert transaction.product_id == product_id
    assert transaction.transaction_type == "IN"
    assert transaction.quantity == 5


def test_stock_out_records_inventory_transaction(tmp_path):
    products, service = create_test_service(tmp_path)
    product_id = products.add(
        Product("Keyboard", Decimal(100), 10)
    )

    transaction_id = service.stock_out(product_id, 3)

    transaction = service.inventory_repository.get_by_id(transaction_id)

    assert transaction is not None
    assert transaction.product_id == product_id
    assert transaction.transaction_type == "OUT"
    assert transaction.quantity == 3


def test_stock_out_rejects_insufficient_stock(tmp_path):
    products, service = create_test_service(tmp_path)
    product_id = products.add(
        Product("Keyboard", Decimal(100), 3)
    )

    with pytest.raises(InsufficientStockError):
        service.stock_out(product_id, 5)

    product = products.get_by_id(product_id)
    transactions = service.inventory_repository.get_by_product_id(
        product_id
    )

    assert product.stock == 3
    assert transactions == []


def test_stock_operation_rejects_missing_product(tmp_path):
    _, service = create_test_service(tmp_path)

    with pytest.raises(ProductNotFoundError):
        service.stock_in(999, 5)

    assert service.inventory_repository.get_all() == []


@pytest.mark.parametrize("quantity", [0, -1, -5])
def test_stock_operation_rejects_invalid_quantity(
    tmp_path,
    quantity,
):
    products, service = create_test_service(tmp_path)
    product_id = products.add(
        Product("Keyboard", Decimal(100), 10)
    )

    with pytest.raises(ValueError):
        service.stock_in(product_id, quantity)

    product = products.get_by_id(product_id)
    transactions = service.inventory_repository.get_by_product_id(
        product_id
    )

    assert product.stock == 10
    assert transactions == []


@pytest.mark.parametrize("quantity", [True, False])
def test_stock_operation_rejects_boolean_quantity(
    tmp_path,
    quantity,
):
    products, service = create_test_service(tmp_path)
    product_id = products.add(
        Product("Keyboard", Decimal(100), 10)
    )

    with pytest.raises(TypeError):
        service.stock_in(product_id, quantity)

    product = products.get_by_id(product_id)

    assert product.stock == 10
    assert service.inventory_repository.get_by_product_id(product_id) == []


def test_stock_out_can_remove_exact_available_stock(tmp_path):
    products, service = create_test_service(tmp_path)
    product_id = products.add(
        Product("Keyboard", Decimal(100), 10)
    )

    transaction_id = service.stock_out(product_id, 10)

    product = products.get_by_id(product_id)
    transaction = service.inventory_repository.get_by_id(transaction_id)

    assert product.stock == 0
    assert transaction is not None
    assert transaction.transaction_type == "OUT"
    assert transaction.quantity == 10


def test_stock_in_rolls_back_when_transaction_insert_fails(tmp_path):
    products, service = create_test_service(tmp_path)
    product_id = products.add(
        Product("Keyboard", Decimal(100), 10)
    )

    def failing_insert(connection, transaction):
        raise sqlite3.IntegrityError("Simulated database failure")

    service.inventory_repository.add_with_connection = failing_insert

    with pytest.raises(sqlite3.IntegrityError):
        service.stock_in(product_id, 5)

    product = products.get_by_id(product_id)
    transactions = service.inventory_repository.get_by_product_id(
        product_id
    )

    assert product.stock == 10
    assert transactions == []
