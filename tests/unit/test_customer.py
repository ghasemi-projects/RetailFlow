
import pytest

from retailflow.models.customer import Customer


def test_customer_creation():
    customer = Customer(
        "Zahra Ghasemi",
        "zahra@example.com",
        "09123456789",
    )

    assert customer.full_name == "Zahra Ghasemi"
    assert customer.email == "zahra@example.com"
    assert customer.phone == "09123456789"


def test_customer_name_whitespace_is_removed():
    customer = Customer(
        "   Zahra Ghasemi   ",
        "zahra@example.com",
        "09123456789",
    )

    assert customer.full_name == "Zahra Ghasemi"


def test_customer_email_is_normalized():
    customer = Customer(
        "Zahra Ghasemi",
        "  ZAHRA@EXAMPLE.COM  ",
        "09123456789",
    )

    assert customer.email == "zahra@example.com"


def test_customer_phone_whitespace_is_removed():
    customer = Customer(
        "Zahra Ghasemi",
        "zahra@example.com",
        " 09123456789 ",
    )

    assert customer.phone == "09123456789"


def test_customers_are_independent():
    customer1 = Customer(
        "Ali Ahmadi",
        "ali@example.com",
        "09123456789",
    )

    customer2 = Customer(
        "Sara Ahmadi",
        "sara@example.com",
        "09123456780",
    )

    customer1.full_name = "Reza Ahmadi"

    assert customer1.full_name == "Reza Ahmadi"
    assert customer2.full_name == "Sara Ahmadi"



def test_empty_customer_name():
    with pytest.raises(ValueError):
        Customer("   ", "zahra@example.com", "09123456789")


def test_invalid_customer_name_type():
    with pytest.raises(TypeError):
        Customer(123, "zahra@example.com", "09123456789")


def test_empty_email():
    with pytest.raises(ValueError):
        Customer("Zahra", "   ", "09123456789")


def test_email_without_at_symbol():
    with pytest.raises(ValueError):
        Customer("Zahra", "zahraexample.com", "09123456789")


def test_invalid_email_type():
    with pytest.raises(TypeError):
        Customer("Zahra", 123, "09123456789")


def test_phone_with_letters():
    with pytest.raises(ValueError):
        Customer("Zahra", "zahra@example.com", "09123abc789")


def test_phone_with_invalid_length():
    with pytest.raises(ValueError):
        Customer("Zahra", "zahra@example.com", "12345")


def test_invalid_phone_type():
    with pytest.raises(TypeError):
        Customer("Zahra", "zahra@example.com", 9123456789)


def test_phone_with_non_ascii_digits():
    with pytest.raises(ValueError):
        Customer("Zahra", "zahra@example.com", "۰۹۱۲۳۴۵۶۷۸۹")


def test_email_without_local_part():
    with pytest.raises(ValueError):
        Customer("Zahra", "@example.com", "09123456789")


def test_email_without_domain():
    with pytest.raises(ValueError):
        Customer("Zahra", "zahra@", "09123456789")


def test_email_without_domain_extension():
    with pytest.raises(ValueError):
        Customer("Zahra", "zahra@example", "09123456789")


def test_email_with_multiple_at_symbols():
    with pytest.raises(ValueError):
        Customer("Zahra", "zahra@@example.com", "09123456789")


def test_email_with_dot_at_domain_boundaries():
    with pytest.raises(ValueError):
        Customer("Zahra", "zahra@.com", "09123456789")

