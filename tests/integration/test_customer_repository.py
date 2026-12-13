
import sqlite3

import pytest

from retailflow.database.schema import create_tables
from retailflow.models.customer import Customer
from retailflow.repositories.customer_repository import CustomerRepository


@pytest.fixture
def repository(tmp_path):
    database_path = tmp_path / "test_retailflow.db"

    create_tables(database_path)

    return CustomerRepository(database_path)


def test_add_customer(repository):
    customer = Customer(
        "Ali Ahmadi",
        "ali@example.com",
        "09123456789",
    )

    customer_id = repository.add(customer)

    assert isinstance(customer_id, int)
    assert customer_id > 0


def test_get_customer_by_id(repository):
    customer = Customer(
        "Ali Ahmadi",
        "ali@example.com",
        "09123456789",
    )

    customer_id = repository.add(customer)

    result = repository.get_by_id(customer_id)

    assert result is not None
    assert result.full_name == "Ali Ahmadi"
    assert result.email == "ali@example.com"
    assert result.phone == "09123456789"


def test_get_by_id_returns_none_for_missing_customer(repository):
    result = repository.get_by_id(99999)

    assert result is None


def test_get_all_customers(repository):
    repository.add(
        Customer("Ali Ahmadi", "ali@example.com", "09123456789")
    )

    repository.add(
        Customer("Sara Mohammadi", "sara@example.com", "09351234567")
    )

    customers = repository.get_all()

    assert len(customers) == 2
    assert customers[0].full_name == "Ali Ahmadi"
    assert customers[1].full_name == "Sara Mohammadi"


def test_update_customer(repository):
    customer = Customer(
        "Ali Ahmadi",
        "ali@example.com",
        "09123456789",
    )

    customer_id = repository.add(customer)

    updated_customer = Customer(
        "Ali Rezaei",
        "alireza@example.com",
        "09351234567",
    )

    result = repository.update(customer_id, updated_customer)

    assert result is True

    saved_customer = repository.get_by_id(customer_id)

    assert saved_customer is not None
    assert saved_customer.full_name == "Ali Rezaei"
    assert saved_customer.email == "alireza@example.com"
    assert saved_customer.phone == "09351234567"


def test_update_returns_false_for_missing_customer(repository):
    customer = Customer(
        "Ali Ahmadi",
        "ali@example.com",
        "09123456789",
    )

    result = repository.update(99999, customer)

    assert result is False


def test_delete_customer(repository):
    customer = Customer(
        "Ali Ahmadi",
        "ali@example.com",
        "09123456789",
    )

    customer_id = repository.add(customer)

    result = repository.delete(customer_id)

    assert result is True
    assert repository.get_by_id(customer_id) is None


def test_delete_returns_false_for_missing_customer(repository):
    result = repository.delete(99999)

    assert result is False


def test_duplicate_email_is_rejected(repository):
    repository.add(
        Customer("Ali Ahmadi", "ali@example.com", "09123456789")
    )

    duplicate_customer = Customer(
        "Sara Mohammadi",
        "ali@example.com",
        "09351234567",
    )

    with pytest.raises(sqlite3.IntegrityError):
        repository.add(duplicate_customer)


def test_update_with_duplicate_email_is_rejected(repository):
    first_customer_id = repository.add(
        Customer("Ali Ahmadi", "ali@example.com", "09123456789")
    )

    repository.add(
        Customer("Sara Mohammadi", "sara@example.com", "09351234567")
    )

    updated_customer = Customer(
        "Ali Rezaei",
        "sara@example.com",
        "09111111111",
    )

    with pytest.raises(sqlite3.IntegrityError):
        repository.update(first_customer_id, updated_customer)
