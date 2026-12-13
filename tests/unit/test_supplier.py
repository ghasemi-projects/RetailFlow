
import pytest

from retailflow.models.supplier import Supplier


def test_supplier_creation():
    supplier = Supplier(
        "Tech Solutions",
        "INFO@EXAMPLE.COM",
        "09123456789",
        "Tehran, Iran",
    )

    assert supplier.company_name == "Tech Solutions"
    assert supplier.email == "info@example.com"
    assert supplier.phone == "09123456789"
    assert supplier.address == "Tehran, Iran"


def test_company_name_whitespace_is_removed():
    supplier = Supplier(
        "  Tech Solutions  ",
        "info@example.com",
        "09123456789",
        "Tehran, Iran",
    )

    assert supplier.company_name == "Tech Solutions"


def test_email_is_normalized():
    supplier = Supplier(
        "Tech Solutions",
        "  INFO@EXAMPLE.COM  ",
        "09123456789",
        "Tehran, Iran",
    )

    assert supplier.email == "info@example.com"


def test_phone_whitespace_is_removed():
    supplier = Supplier(
        "Tech Solutions",
        "info@example.com",
        " 09123456789 ",
        "Tehran, Iran",
    )

    assert supplier.phone == "09123456789"


def test_address_whitespace_is_removed():
    supplier = Supplier(
        "Tech Solutions",
        "info@example.com",
        "09123456789",
        "  Tehran, Iran  ",
    )

    assert supplier.address == "Tehran, Iran"


def test_suppliers_are_independent():
    supplier1 = Supplier(
        "Company One",
        "one@example.com",
        "09123456789",
        "Tehran",
    )

    supplier2 = Supplier(
        "Company Two",
        "two@example.com",
        "09987654321",
        "Shiraz",
    )

    supplier1.company_name = "Updated Company"

    assert supplier2.company_name == "Company Two"


@pytest.mark.parametrize("name", ["", "   "])
def test_empty_company_name(name):
    with pytest.raises(ValueError):
        Supplier(name, "info@example.com", "09123456789", "Tehran")


def test_invalid_company_name_type():
    with pytest.raises(TypeError):
        Supplier(123, "info@example.com", "09123456789", "Tehran")


@pytest.mark.parametrize(
    "email",
    [
        "",
        "   ",
        "infoexample.com",
        "@example.com",
        "info@",
        "info@example",
        "info@@example.com",
        "info@.com",
        "info@example.",
    ],
)
def test_invalid_email(email):
    with pytest.raises(ValueError):
        Supplier("Tech Solutions", email, "09123456789", "Tehran")


def test_invalid_email_type():
    with pytest.raises(TypeError):
        Supplier("Tech Solutions", 123, "09123456789", "Tehran")


@pytest.mark.parametrize(
    "phone",
    [
        "0912345678A",
        "123456789",
        "1234567890123456",
        "۱۲۳۴۵۶۷۸۹۰",
    ],
)
def test_invalid_phone(phone):
    with pytest.raises(ValueError):
        Supplier("Tech Solutions", "info@example.com", phone, "Tehran")


def test_invalid_phone_type():
    with pytest.raises(TypeError):
        Supplier("Tech Solutions", "info@example.com", 9123456789, "Tehran")


@pytest.mark.parametrize("address", ["", "   "])
def test_empty_address(address):
    with pytest.raises(ValueError):
        Supplier(
            "Tech Solutions",
            "info@example.com",
            "09123456789",
            address,
        )


def test_invalid_address_type():
    with pytest.raises(TypeError):
        Supplier(
            "Tech Solutions",
            "info@example.com",
            "09123456789",
            123,
        )
