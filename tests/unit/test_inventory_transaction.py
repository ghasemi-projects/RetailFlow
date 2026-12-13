
from datetime import datetime

import pytest

from retailflow.models.inventory_transaction import InventoryTransaction


def test_transaction_creation():
    transaction = InventoryTransaction(1, "IN", 10)

    assert transaction.product_id == 1
    assert transaction.transaction_type == "IN"
    assert transaction.quantity == 10
    assert transaction.note is None
    assert isinstance(transaction.created_at, datetime)


def test_transaction_type_is_normalized():
    transaction = InventoryTransaction(1, " in ", 5)

    assert transaction.transaction_type == "IN"


@pytest.mark.parametrize("transaction_type", ["INVALID", "", "ADD"])
def test_invalid_transaction_type(transaction_type):
    with pytest.raises(ValueError):
        InventoryTransaction(1, transaction_type, 5)


@pytest.mark.parametrize("quantity", [0, -1, -10])
def test_invalid_quantity(quantity):
    with pytest.raises(ValueError):
        InventoryTransaction(1, "IN", quantity)


@pytest.mark.parametrize("quantity", [1.5, "5", True])
def test_invalid_quantity_type(quantity):
    with pytest.raises(TypeError):
        InventoryTransaction(1, "IN", quantity)


@pytest.mark.parametrize("product_id", [0, -1])
def test_invalid_product_id(product_id):
    with pytest.raises(ValueError):
        InventoryTransaction(product_id, "IN", 5)


def test_invalid_product_id_type():
    with pytest.raises(TypeError):
        InventoryTransaction("1", "IN", 5)


def test_note_is_trimmed():
    transaction = InventoryTransaction(
        1,
        "OUT",
        3,
        note="  Customer order  ",
    )

    assert transaction.note == "Customer order"


def test_empty_note_becomes_none():
    transaction = InventoryTransaction(1, "IN", 5, note="   ")

    assert transaction.note is None


def test_transaction_id_can_be_none():
    transaction = InventoryTransaction(1, "IN", 5)

    assert transaction.transaction_id is None


def test_transaction_id_must_be_positive():
    with pytest.raises(ValueError):
        InventoryTransaction(
            1,
            "IN",
            5,
            transaction_id=0,
        )


def test_created_at_must_be_datetime():
    with pytest.raises(TypeError):
        InventoryTransaction(
            1,
            "IN",
            5,
            created_at="2026-12-13",
        )
