
from datetime import datetime
from decimal import Decimal

import pytest

from retailflow.database.schema import create_tables
from retailflow.models.customer import Customer
from retailflow.models.order import Order
from retailflow.models.order_item import OrderItem
from retailflow.models.product import Product
from retailflow.repositories.customer_repository import CustomerRepository
from retailflow.repositories.order_repository import OrderRepository
from retailflow.repositories.product_repository import ProductRepository
from retailflow.repositories.report_repository import ReportRepository


@pytest.fixture
def database_path(tmp_path):
    """Create an isolated database for each test."""
    path = tmp_path / "test_report_repository.db"
    create_tables(path)
    return path


@pytest.fixture
def repositories(database_path):
    """Create repositories using the test database."""
    return {
        "customers": CustomerRepository(database_path),
        "products": ProductRepository(database_path),
        "orders": OrderRepository(database_path),
        "reports": ReportRepository(database_path),
    }


@pytest.fixture
def sample_data(repositories):
    """Create a customer and products for report tests."""
    customer_id = repositories["customers"].add(
        Customer(
            full_name="Test Customer",
            email="report@example.com",
            phone="09123456789",
        )
    )

    keyboard_id = repositories["products"].add(
        Product(
            name="Keyboard",
            price=Decimal(100),
            stock=10,
        )
    )

    mouse = Product(
        name="Mouse",
        price=Decimal(50),
        stock=5,
    )
    mouse.apply_discount(Decimal(20))
    mouse_id = repositories["products"].add(mouse)

    return customer_id, keyboard_id, mouse_id


def create_order(
    repositories,
    customer_id,
    items,
    created_at=None,
):
    """Create and save an order for report tests."""
    order = Order(
        customer_id=customer_id,
        items=items,
        created_at=created_at or datetime(2026, 12, 10, 12, 0, 0),
    )

    return repositories["orders"].add(order)


def test_get_inventory_valuation(
    repositories,
    sample_data,
):
    total = repositories["reports"].get_inventory_valuation()

    assert total == Decimal(1250)


def test_get_inventory_valuation_returns_zero_for_empty_inventory(
    repositories,
):
    total = repositories["reports"].get_inventory_valuation()

    assert total == Decimal(0)


def test_get_low_stock_products_returns_products_below_threshold(
    repositories,
    sample_data,
):
    _, _, mouse_id = sample_data

    low_stock = repositories["reports"].get_low_stock_products(10)

    assert low_stock == [
        {
            "id": mouse_id,
            "name": "Mouse",
            "stock": 5,
        },
    ]


def test_get_low_stock_products_returns_empty_list_when_none_match(
    repositories,
    sample_data,
):
    low_stock = repositories["reports"].get_low_stock_products(5)

    assert low_stock == []


@pytest.mark.parametrize(
    ("threshold", "exception"),
    [
        (True, TypeError),
        (1.5, TypeError),
        (-1, ValueError),
    ],
)
def test_get_low_stock_products_rejects_invalid_threshold(
    repositories,
    threshold,
    exception,
):
    with pytest.raises(exception):
        repositories["reports"].get_low_stock_products(threshold)


def test_get_top_selling_products_ranks_products_by_units_sold(
    repositories,
    sample_data,
):
    customer_id, keyboard_id, mouse_id = sample_data

    create_order(
        repositories,
        customer_id,
        [
            OrderItem(
                product_id=keyboard_id,
                product_name="Keyboard",
                unit_price=Decimal(100),
                quantity=3,
            ),
            OrderItem(
                product_id=mouse_id,
                product_name="Mouse",
                unit_price=Decimal(50),
                quantity=2,
            ),
        ],
    )

    create_order(
        repositories,
        customer_id,
        [
            OrderItem(
                product_id=keyboard_id,
                product_name="Keyboard",
                unit_price=Decimal(100),
                quantity=4,
            ),
        ],
    )

    top_products = repositories["reports"].get_top_selling_products()

    assert top_products == [
        {
            "product_id": keyboard_id,
            "product_name": "Keyboard",
            "units_sold": 7,
        },
        {
            "product_id": mouse_id,
            "product_name": "Mouse",
            "units_sold": 2,
        },
    ]


def test_get_top_selling_products_excludes_cancelled_orders(
    repositories,
    sample_data,
):
    customer_id, keyboard_id, _ = sample_data

    order_id = create_order(
        repositories,
        customer_id,
        [
            OrderItem(
                product_id=keyboard_id,
                product_name="Keyboard",
                unit_price=Decimal(100),
                quantity=5,
            )
        ],
    )

    repositories["orders"].update_status(order_id, "CANCELLED")

    top_products = repositories["reports"].get_top_selling_products()

    assert top_products == []


@pytest.mark.parametrize(
    ("limit", "exception"),
    [
        (True, TypeError),
        (1.5, TypeError),
        (0, ValueError),
        (-1, ValueError),
    ],
)
def test_get_top_selling_products_rejects_invalid_limit(
    repositories,
    limit,
    exception,
):
    with pytest.raises(exception):
        repositories["reports"].get_top_selling_products(limit)


def test_get_top_selling_products_respects_limit(
    repositories,
    sample_data,
):
    customer_id, keyboard_id, mouse_id = sample_data

    create_order(
        repositories,
        customer_id,
        [
            OrderItem(
                product_id=keyboard_id,
                product_name="Keyboard",
                unit_price=Decimal(100),
                quantity=3,
            ),
            OrderItem(
                product_id=mouse_id,
                product_name="Mouse",
                unit_price=Decimal(50),
                quantity=2,
            ),
        ],
    )

    top_products = repositories["reports"].get_top_selling_products(1)

    assert len(top_products) == 1
    assert top_products[0]["product_id"] == keyboard_id
    assert top_products[0]["units_sold"] == 3


def test_get_sales_report_calculates_total_sales(
    repositories,
    sample_data,
):
    customer_id, keyboard_id, mouse_id = sample_data

    create_order(
        repositories,
        customer_id,
        [
            OrderItem(
                product_id=keyboard_id,
                product_name="Keyboard",
                unit_price=Decimal(100),
                quantity=2,
                discount_percentage=Decimal(10),
            ),
            OrderItem(
                product_id=mouse_id,
                product_name="Mouse",
                unit_price=Decimal(50),
                quantity=3,
                discount_percentage=Decimal(20),
            ),
        ],
    )

    report = repositories["reports"].get_sales_report(
        datetime(2026, 12, 10, 0, 0, 0),
        datetime(2026, 12, 10, 23, 59, 59),
    )

    assert report == {
        "total_sales": Decimal(300),
        "orders_count": 1,
    }


def test_get_sales_report_excludes_cancelled_orders(
    repositories,
    sample_data,
):
    customer_id, keyboard_id, _ = sample_data

    order_id = create_order(
        repositories,
        customer_id,
        [
            OrderItem(
                product_id=keyboard_id,
                product_name="Keyboard",
                unit_price=Decimal(100),
                quantity=2,
            )
        ],
    )

    repositories["orders"].update_status(order_id, "CANCELLED")

    report = repositories["reports"].get_sales_report(
        datetime(2026, 12, 10, 0, 0, 0),
        datetime(2026, 12, 10, 23, 59, 59),
    )

    assert report == {
        "total_sales": Decimal(0),
        "orders_count": 0,
    }


def test_get_sales_report_excludes_orders_outside_date_range(
    repositories,
    sample_data,
):
    customer_id, keyboard_id, _ = sample_data

    create_order(
        repositories,
        customer_id,
        [
            OrderItem(
                product_id=keyboard_id,
                product_name="Keyboard",
                unit_price=Decimal(100),
                quantity=2,
            )
        ],
        created_at=datetime(2026, 12, 9, 12, 0, 0),
    )

    report = repositories["reports"].get_sales_report(
        datetime(2026, 12, 10, 0, 0, 0),
        datetime(2026, 12, 10, 23, 59, 59),
    )

    assert report == {
        "total_sales": Decimal(0),
        "orders_count": 0,
    }


def test_get_sales_report_counts_each_order_once(
    repositories,
    sample_data,
):
    customer_id, keyboard_id, mouse_id = sample_data

    create_order(
        repositories,
        customer_id,
        [
            OrderItem(
                product_id=keyboard_id,
                product_name="Keyboard",
                unit_price=Decimal(100),
                quantity=2,
            ),
            OrderItem(
                product_id=mouse_id,
                product_name="Mouse",
                unit_price=Decimal(50),
                quantity=1,
            ),
        ],
    )

    report = repositories["reports"].get_sales_report(
        datetime(2026, 12, 10, 0, 0, 0),
        datetime(2026, 12, 10, 23, 59, 59),
    )

    assert report["orders_count"] == 1


@pytest.mark.parametrize(
    ("start_date", "end_date", "exception"),
    [
        (
            "2026-12-10",
            datetime(2026, 12, 10),
            TypeError,
        ),
        (
            datetime(2026, 12, 10),
            "2026-12-11",
            TypeError,
        ),
        (
            datetime(2026, 12, 11),
            datetime(2026, 12, 10),
            ValueError,
        ),
    ],
)
def test_get_sales_report_rejects_invalid_dates(
    repositories,
    start_date,
    end_date,
    exception,
):
    with pytest.raises(exception):
        repositories["reports"].get_sales_report(
            start_date,
            end_date,
        )
