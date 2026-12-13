
import sqlite3

import pytest

from retailflow.database.schema import create_tables
from retailflow.models.supplier import Supplier
from retailflow.repositories.supplier_repository import SupplierRepository


@pytest.fixture
def repository(tmp_path):
    database_path = tmp_path / "test_retailflow.db"

    create_tables(database_path)

    return SupplierRepository(database_path)


def test_add_supplier(repository):
    supplier = Supplier(
        "Tech Solutions",
        "info@techsolutions.com",
        "09123456789",
        "Tehran, Iran",
    )

    supplier_id = repository.add(supplier)

    assert isinstance(supplier_id, int)
    assert supplier_id > 0


def test_get_supplier_by_id(repository):
    supplier = Supplier(
        "Tech Solutions",
        "info@techsolutions.com",
        "09123456789",
        "Tehran, Iran",
    )

    supplier_id = repository.add(supplier)

    result = repository.get_by_id(supplier_id)

    assert result is not None
    assert result.company_name == "Tech Solutions"
    assert result.email == "info@techsolutions.com"
    assert result.phone == "09123456789"
    assert result.address == "Tehran, Iran"


def test_get_by_id_returns_none_for_missing_supplier(repository):
    result = repository.get_by_id(99999)

    assert result is None


def test_get_all_suppliers(repository):
    repository.add(
        Supplier(
            "Tech Solutions",
            "info@techsolutions.com",
            "09123456789",
            "Tehran, Iran",
        )
    )

    repository.add(
        Supplier(
            "Global Parts",
            "sales@globalparts.com",
            "09351234567",
            "Shiraz, Iran",
        )
    )

    suppliers = repository.get_all()

    assert len(suppliers) == 2
    assert suppliers[0].company_name == "Tech Solutions"
    assert suppliers[1].company_name == "Global Parts"


def test_update_supplier(repository):
    supplier = Supplier(
        "Tech Solutions",
        "info@techsolutions.com",
        "09123456789",
        "Tehran, Iran",
    )

    supplier_id = repository.add(supplier)

    updated_supplier = Supplier(
        "Advanced Tech",
        "contact@advancedtech.com",
        "09351234567",
        "Isfahan, Iran",
    )

    result = repository.update(supplier_id, updated_supplier)

    assert result is True

    saved_supplier = repository.get_by_id(supplier_id)

    assert saved_supplier is not None
    assert saved_supplier.company_name == "Advanced Tech"
    assert saved_supplier.email == "contact@advancedtech.com"
    assert saved_supplier.phone == "09351234567"
    assert saved_supplier.address == "Isfahan, Iran"


def test_update_returns_false_for_missing_supplier(repository):
    supplier = Supplier(
        "Tech Solutions",
        "info@techsolutions.com",
        "09123456789",
        "Tehran, Iran",
    )

    result = repository.update(99999, supplier)

    assert result is False


def test_delete_supplier(repository):
    supplier = Supplier(
        "Tech Solutions",
        "info@techsolutions.com",
        "09123456789",
        "Tehran, Iran",
    )

    supplier_id = repository.add(supplier)

    result = repository.delete(supplier_id)

    assert result is True
    assert repository.get_by_id(supplier_id) is None


def test_delete_returns_false_for_missing_supplier(repository):
    result = repository.delete(99999)

    assert result is False


def test_duplicate_email_is_rejected(repository):
    repository.add(
        Supplier(
            "Tech Solutions",
            "info@techsolutions.com",
            "09123456789",
            "Tehran, Iran",
        )
    )

    duplicate_supplier = Supplier(
        "Global Parts",
        "info@techsolutions.com",
        "09351234567",
        "Shiraz, Iran",
    )

    with pytest.raises(sqlite3.IntegrityError):
        repository.add(duplicate_supplier)


def test_update_with_duplicate_email_is_rejected(repository):
    first_supplier_id = repository.add(
        Supplier(
            "Tech Solutions",
            "info@techsolutions.com",
            "09123456789",
            "Tehran, Iran",
        )
    )

    repository.add(
        Supplier(
            "Global Parts",
            "sales@globalparts.com",
            "09351234567",
            "Shiraz, Iran",
        )
    )

    updated_supplier = Supplier(
        "Advanced Tech",
        "sales@globalparts.com",
        "09111111111",
        "Isfahan, Iran",
    )

    with pytest.raises(sqlite3.IntegrityError):
        repository.update(first_supplier_id, updated_supplier)
