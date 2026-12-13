
import sqlite3
from decimal import Decimal

import pytest

from retailflow.database.schema import create_tables
from retailflow.models.inventory_transaction import InventoryTransaction
from retailflow.models.product import Product
from retailflow.repositories.inventory_repository import InventoryRepository
from retailflow.repositories.product_repository import ProductRepository


def create_test_repositories(tmp_path):
    database_path = tmp_path / "test_inventory.db"
    create_tables(database_path)

    return (
        ProductRepository(database_path),
        InventoryRepository(database_path),
    )


def test_add_inventory_transaction(tmp_path):
    products, inventory = create_test_repositories(tmp_path)

    product_id = products.add(
        Product("Keyboard", Decimal(100), 10)
    )

    transaction = InventoryTransaction(
        product_id,
        "IN",
        5,
        "New stock",
    )

    transaction_id = inventory.add(transaction)

    saved = inventory.get_by_id(transaction_id)

    assert saved is not None
    assert saved.transaction_id == transaction_id
    assert saved.product_id == product_id
    assert saved.transaction_type == "IN"
    assert saved.quantity == 5
    assert saved.note == "New stock"


def test_get_by_id_returns_none_for_missing_transaction(tmp_path):
    _, inventory = create_test_repositories(tmp_path)

    assert inventory.get_by_id(999) is None


def test_get_by_product_id(tmp_path):
    products, inventory = create_test_repositories(tmp_path)

    product_id = products.add(
        Product("Keyboard", Decimal(100), 10)
    )

    inventory.add(InventoryTransaction(product_id, "IN", 5))
    inventory.add(InventoryTransaction(product_id, "OUT", 2))

    transactions = inventory.get_by_product_id(product_id)

    assert len(transactions) == 2
    assert transactions[0].transaction_type == "IN"
    assert transactions[1].transaction_type == "OUT"


def test_get_by_product_id_returns_empty_list(tmp_path):
    _, inventory = create_test_repositories(tmp_path)

    assert inventory.get_by_product_id(999) == []


def test_get_all_transactions(tmp_path):
    products, inventory = create_test_repositories(tmp_path)

    first_id = products.add(
        Product("Keyboard", Decimal(100), 10)
    )
    second_id = products.add(
        Product("Mouse", Decimal(50), 20)
    )

    inventory.add(InventoryTransaction(first_id, "IN", 5))
    inventory.add(InventoryTransaction(second_id, "OUT", 3))

    transactions = inventory.get_all()

    assert len(transactions) == 2
    assert transactions[0].product_id == first_id
    assert transactions[1].product_id == second_id


def test_add_transaction_for_missing_product_fails(tmp_path):
    _, inventory = create_test_repositories(tmp_path)

    transaction = InventoryTransaction(999, "IN", 5)

    with pytest.raises(sqlite3.IntegrityError):
        inventory.add(transaction)
