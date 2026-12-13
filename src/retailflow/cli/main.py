
import sqlite3
from datetime import datetime
from decimal import Decimal, InvalidOperation

from retailflow.database.connection import DATABASE_PATH, get_connection
from retailflow.database.schema import create_tables
from retailflow.exceptions import (
    CustomerNotFoundError,
    InsufficientStockError,
    InvalidOrderStatusTransitionError,
    OrderCannotBeCancelledError,
    OrderNotFoundError,
    ProductNotFoundError,
)
from retailflow.models.customer import Customer
from retailflow.models.order import Order
from retailflow.models.order_item import OrderItem
from retailflow.models.product import Product
from retailflow.models.supplier import Supplier
from retailflow.repositories.customer_repository import CustomerRepository
from retailflow.repositories.order_repository import OrderRepository
from retailflow.repositories.product_repository import ProductRepository
from retailflow.repositories.report_repository import ReportRepository
from retailflow.repositories.supplier_repository import SupplierRepository
from retailflow.services.inventory_service import InventoryService
from retailflow.services.order_service import OrderService


def read_int(prompt: str) -> int:
    """Read an integer from the user."""
    return int(input(prompt).strip())


def read_decimal(prompt: str) -> Decimal:
    """Read a finite decimal value from the user."""
    value = Decimal(input(prompt).strip())

    if not value.is_finite():
        raise ValueError("The value must be finite.")

    return value


def read_optional_text(prompt: str) -> str | None:
    """Read optional text."""
    value = input(prompt).strip()
    return value or None


def show_products(products_repository: ProductRepository) -> None:
    """Display all products with their database IDs."""
    connection = get_connection(products_repository.database_path)

    try:
        rows = connection.execute(
            """
            SELECT id, name, price, stock, discount_percentage
            FROM products
            ORDER BY id
            """
        ).fetchall()

        if not rows:
            print("\nNo products found.")
            return

        print("\n--- Products ---")

        for row in rows:
            print(
                f"ID: {row['id']} | "
                f"Name: {row['name']} | "
                f"Price: {row['price']} | "
                f"Stock: {row['stock']} | "
                f"Discount: {row['discount_percentage']}%"
            )

    finally:
        connection.close()


def show_customers(customers_repository: CustomerRepository) -> None:
    """Display all customers with their database IDs."""
    connection = get_connection(customers_repository.database_path)

    try:
        rows = connection.execute(
            """
            SELECT id, full_name, email, phone
            FROM customers
            ORDER BY id
            """
        ).fetchall()

        if not rows:
            print("\nNo customers found.")
            return

        print("\n--- Customers ---")

        for row in rows:
            print(
                f"ID: {row['id']} | "
                f"Name: {row['full_name']} | "
                f"Email: {row['email']} | "
                f"Phone: {row['phone']}"
            )

    finally:
        connection.close()


def show_suppliers(suppliers_repository: SupplierRepository) -> None:
    """Display all suppliers with their database IDs."""
    connection = get_connection(suppliers_repository.database_path)

    try:
        rows = connection.execute(
            """
            SELECT id, company_name, email, phone, address
            FROM suppliers
            ORDER BY id
            """
        ).fetchall()

        if not rows:
            print("\nNo suppliers found.")
            return

        print("\n--- Suppliers ---")

        for row in rows:
            print(
                f"ID: {row['id']} | "
                f"Company: {row['company_name']} | "
                f"Email: {row['email']} | "
                f"Phone: {row['phone']} | "
                f"Address: {row['address']}"
            )

    finally:
        connection.close()


def show_orders(orders_repository: OrderRepository) -> None:
    """Display all orders and their items."""
    orders = orders_repository.get_all()

    if not orders:
        print("\nNo orders found.")
        return

    print("\n--- Orders ---")

    for order in orders:
        print(
            f"\nOrder ID: {order.order_id} | "
            f"Customer ID: {order.customer_id} | "
            f"Status: {order.status} | "
            f"Created: {order.created_at}"
        )

        for item in order.items:
            print(
                f"  {item.product_name} | "
                f"Quantity: {item.quantity} | "
                f"Unit price: {item.unit_price} | "
                f"Discount: {item.discount_percentage}% | "
                f"Total: {item.total}"
            )

        print(f"  Order total: {order.total}")


def add_product(products_repository: ProductRepository) -> None:
    """Create a new product."""
    name = input("Product name: ").strip()
    price = read_decimal("Price: ")
    stock = read_int("Initial stock: ")

    product = Product(
        name=name,
        price=price,
        stock=stock,
    )

    discount = read_decimal("Discount percentage (0-100): ")
    product.apply_discount(discount)

    product_id = products_repository.add(product)

    print(f"\nProduct created successfully. ID: {product_id}")


def update_product(products_repository: ProductRepository) -> None:
    """Update an existing product."""
    product_id = read_int("Product ID: ")

    existing = products_repository.get_by_id(product_id)

    if existing is None:
        print("Product not found.")
        return

    name = input(f"Name [{existing.name}]: ").strip()
    price_text = input(f"Price [{existing.price}]: ").strip()
    stock_text = input(f"Stock [{existing.stock}]: ").strip()
    discount_text = input(
        f"Discount [{existing.discount_percentage}]: "
    ).strip()

    product = Product(
        name=name or existing.name,
        price=Decimal(price_text) if price_text else existing.price,
        stock=int(stock_text) if stock_text else existing.stock,
    )

    discount = (
        Decimal(discount_text)
        if discount_text
        else existing.discount_percentage
    )
    product.apply_discount(discount)

    if products_repository.update(product_id, product):
        print("Product updated successfully.")
    else:
        print("Product could not be updated.")


def delete_product(products_repository: ProductRepository) -> None:
    """Delete a product."""
    product_id = read_int("Product ID to delete: ")

    if products_repository.delete(product_id):
        print("Product deleted successfully.")
    else:
        print("Product not found.")


def add_customer(customers_repository: CustomerRepository) -> None:
    """Create a new customer."""
    customer = Customer(
        full_name=input("Full name: "),
        email=input("Email: "),
        phone=input("Phone (10-15 digits): "),
    )

    customer_id = customers_repository.add(customer)

    print(f"\nCustomer created successfully. ID: {customer_id}")


def update_customer(customers_repository: CustomerRepository) -> None:
    """Update an existing customer."""
    customer_id = read_int("Customer ID: ")

    existing = customers_repository.get_by_id(customer_id)

    if existing is None:
        print("Customer not found.")
        return

    full_name = input(f"Full name [{existing.full_name}]: ").strip()
    email = input(f"Email [{existing.email}]: ").strip()
    phone = input(f"Phone [{existing.phone}]: ").strip()

    customer = Customer(
        full_name=full_name or existing.full_name,
        email=email or existing.email,
        phone=phone or existing.phone,
    )

    if customers_repository.update(customer_id, customer):
        print("Customer updated successfully.")
    else:
        print("Customer could not be updated.")


def delete_customer(customers_repository: CustomerRepository) -> None:
    """Delete a customer."""
    customer_id = read_int("Customer ID to delete: ")

    if customers_repository.delete(customer_id):
        print("Customer deleted successfully.")
    else:
        print("Customer not found.")


def add_supplier(suppliers_repository: SupplierRepository) -> None:
    """Create a new supplier."""
    supplier = Supplier(
        company_name=input("Company name: "),
        email=input("Email: "),
        phone=input("Phone (10-15 digits): "),
        address=input("Address: "),
    )

    supplier_id = suppliers_repository.add(supplier)

    print(f"\nSupplier created successfully. ID: {supplier_id}")


def update_supplier(suppliers_repository: SupplierRepository) -> None:
    """Update an existing supplier."""
    supplier_id = read_int("Supplier ID: ")

    existing = suppliers_repository.get_by_id(supplier_id)

    if existing is None:
        print("Supplier not found.")
        return

    company_name = input(
        f"Company name [{existing.company_name}]: "
    ).strip()
    email = input(f"Email [{existing.email}]: ").strip()
    phone = input(f"Phone [{existing.phone}]: ").strip()
    address = input(f"Address [{existing.address}]: ").strip()

    supplier = Supplier(
        company_name=company_name or existing.company_name,
        email=email or existing.email,
        phone=phone or existing.phone,
        address=address or existing.address,
    )

    if suppliers_repository.update(supplier_id, supplier):
        print("Supplier updated successfully.")
    else:
        print("Supplier could not be updated.")


def delete_supplier(suppliers_repository: SupplierRepository) -> None:
    """Delete a supplier."""
    supplier_id = read_int("Supplier ID to delete: ")

    if suppliers_repository.delete(supplier_id):
        print("Supplier deleted successfully.")
    else:
        print("Supplier not found.")


def change_inventory(
    inventory_service: InventoryService,
    products_repository: ProductRepository,
    transaction_type: str,
) -> None:
    """Increase or decrease product stock."""
    show_products(products_repository)

    product_id = read_int("\nProduct ID: ")
    quantity = read_int("Quantity: ")
    note = read_optional_text("Note (optional): ")

    if transaction_type == "IN":
        transaction_id = inventory_service.stock_in(
            product_id,
            quantity,
            note,
        )
    else:
        transaction_id = inventory_service.stock_out(
            product_id,
            quantity,
            note,
        )

    print(
        f"\nInventory updated successfully. "
        f"Transaction ID: {transaction_id}"
    )


def create_order(
    order_service: OrderService,
    customers_repository: CustomerRepository,
    products_repository: ProductRepository,
) -> None:
    """Create an order interactively."""
    show_customers(customers_repository)
    customer_id = read_int("\nCustomer ID: ")

    if customers_repository.get_by_id(customer_id) is None:
        print("Customer not found.")
        return

    items = []

    show_products(products_repository)

    print("\nEnter product details. Enter 0 as product ID to finish.")

    while True:
        product_id = read_int("\nProduct ID (0 to finish): ")

        if product_id == 0:
            break

        product = products_repository.get_by_id(product_id)

        if product is None:
            print("Product not found.")
            continue

        quantity = read_int("Quantity: ")

        items.append(
            OrderItem(
                product_id=product_id,
                product_name=product.name,
                unit_price=product.price,
                quantity=quantity,
                discount_percentage=product.discount_percentage,
            )
        )

        print("Item added.")

    if not items:
        print("No items were added. Order was not created.")
        return

    order = Order(
        customer_id=customer_id,
        items=items,
    )

    order_id = order_service.create_order(order)

    print(f"\nOrder created successfully. Order ID: {order_id}")


def change_order_status(order_service: OrderService) -> None:
    """Move an order to its next valid status."""
    order_id = read_int("Order ID: ")

    print("Allowed status transitions:")
    print("PENDING -> CONFIRMED")
    print("CONFIRMED -> SHIPPED")
    print("SHIPPED -> DELIVERED")

    new_status = input("New status: ").strip().upper()

    order_service.update_order_status(order_id, new_status)

    print("Order status updated successfully.")


def cancel_order(order_service: OrderService) -> None:
    """Cancel an eligible order."""
    order_id = read_int("Order ID to cancel: ")

    confirmation = input(
        f"Are you sure you want to cancel order #{order_id}? (y/n): "
    ).strip().lower()

    if confirmation != "y":
        print("Cancellation aborted.")
        return

    order_service.cancel_order(order_id)

    print("Order cancelled successfully. Inventory restored.")


def show_inventory_valuation(report_repository: ReportRepository) -> None:
    """Display total inventory value."""
    value = report_repository.get_inventory_valuation()

    print(f"\nTotal inventory valuation: {value}")


def show_low_stock_report(report_repository: ReportRepository) -> None:
    """Display products below a stock threshold."""
    threshold = read_int("Stock threshold: ")

    products = report_repository.get_low_stock_products(threshold)

    if not products:
        print("No products below this threshold.")
        return

    print("\n--- Low Stock Products ---")

    for product in products:
        print(
            f"ID: {product['id']} | "
            f"Name: {product['name']} | "
            f"Stock: {product['stock']}"
        )


def show_top_selling_report(report_repository: ReportRepository) -> None:
    """Display top-selling products."""
    limit = read_int("Number of products to display: ")

    products = report_repository.get_top_selling_products(limit)

    if not products:
        print("No sales data available.")
        return

    print("\n--- Top Selling Products ---")

    for index, product in enumerate(products, start=1):
        print(
            f"{index}. {product['product_name']} | "
            f"Units sold: {product['units_sold']}"
        )


def show_sales_report(report_repository: ReportRepository) -> None:
    """Display sales totals for a date range."""
    print("Enter dates in ISO format: YYYY-MM-DD HH:MM:SS")

    start_date = datetime.fromisoformat(
        input("Start date: ").strip()
    )
    end_date = datetime.fromisoformat(
        input("End date: ").strip()
    )

    report = report_repository.get_sales_report(
        start_date,
        end_date,
    )

    print("\n--- Sales Report ---")
    print(f"Total sales: {report['total_sales']}")
    print(f"Number of orders: {report['orders_count']}")


def run_menu(title: str, actions: dict[str, tuple[str, object]]) -> None:
    """Display a submenu and execute the selected action."""
    while True:
        print(f"\n===== {title} =====")

        for key, (description, _) in actions.items():
            print(f"{key}. {description}")

        print("0. Back")

        choice = input("Choose an option: ").strip()

        if choice == "0":
            return

        selected = actions.get(choice)

        if selected is None:
            print("Invalid option.")
            continue

        try:
            selected[1]()
        except (
            ValueError,
            TypeError,
            InvalidOperation,
            sqlite3.IntegrityError,
            sqlite3.Error,
            ProductNotFoundError,
            CustomerNotFoundError,
            InsufficientStockError,
            OrderNotFoundError,
            OrderCannotBeCancelledError,
            InvalidOrderStatusTransitionError,
        ) as error:
            print(f"\nError: {error}")


def main() -> None:
    """Initialize the application and run the main menu."""
    create_tables(DATABASE_PATH)

    products = ProductRepository(DATABASE_PATH)
    customers = CustomerRepository(DATABASE_PATH)
    suppliers = SupplierRepository(DATABASE_PATH)
    orders = OrderRepository(DATABASE_PATH)
    reports = ReportRepository(DATABASE_PATH)

    inventory_service = InventoryService(
        database_path=DATABASE_PATH,
    )
    order_service = OrderService(
        database_path=DATABASE_PATH,
    )

    product_menu = {
        "1": ("List products", lambda: show_products(products)),
        "2": ("Add product", lambda: add_product(products)),
        "3": ("Update product", lambda: update_product(products)),
        "4": ("Delete product", lambda: delete_product(products)),
    }

    customer_menu = {
        "1": ("List customers", lambda: show_customers(customers)),
        "2": ("Add customer", lambda: add_customer(customers)),
        "3": ("Update customer", lambda: update_customer(customers)),
        "4": ("Delete customer", lambda: delete_customer(customers)),
    }

    supplier_menu = {
        "1": ("List suppliers", lambda: show_suppliers(suppliers)),
        "2": ("Add supplier", lambda: add_supplier(suppliers)),
        "3": ("Update supplier", lambda: update_supplier(suppliers)),
        "4": ("Delete supplier", lambda: delete_supplier(suppliers)),
    }

    inventory_menu = {
        "1": (
            "Stock in",
            lambda: change_inventory(
                inventory_service,
                products,
                "IN",
            ),
        ),
        "2": (
            "Stock out",
            lambda: change_inventory(
                inventory_service,
                products,
                "OUT",
            ),
        ),
    }

    order_menu = {
        "1": ("List orders", lambda: show_orders(orders)),
        "2": (
            "Create order",
            lambda: create_order(
                order_service,
                customers,
                products,
            ),
        ),
        "3": (
            "Update order status",
            lambda: change_order_status(order_service),
        ),
        "4": (
            "Cancel order",
            lambda: cancel_order(order_service),
        ),
    }

    report_menu = {
        "1": (
            "Inventory valuation",
            lambda: show_inventory_valuation(reports),
        ),
        "2": (
            "Low stock report",
            lambda: show_low_stock_report(reports),
        ),
        "3": (
            "Top selling products",
            lambda: show_top_selling_report(reports),
        ),
        "4": (
            "Sales report",
            lambda: show_sales_report(reports),
        ),
    }

    main_menu = {
        "1": ("Products", lambda: run_menu("Products", product_menu)),
        "2": ("Customers", lambda: run_menu("Customers", customer_menu)),
        "3": ("Suppliers", lambda: run_menu("Suppliers", supplier_menu)),
        "4": ("Inventory", lambda: run_menu("Inventory", inventory_menu)),
        "5": ("Orders", lambda: run_menu("Orders", order_menu)),
        "6": ("Reports", lambda: run_menu("Reports", report_menu)),
    }

    print("\nWelcome to RetailFlow!")

    while True:
        print("\n========== RETAILFLOW ==========")

        for key, (description, _) in main_menu.items():
            print(f"{key}. {description}")

        print("0. Exit")

        choice = input("Choose an option: ").strip()

        if choice == "0":
            print("\nThank you for using RetailFlow.")
            break

        selected = main_menu.get(choice)

        if selected is None:
            print("Invalid option.")
            continue

        try:
            selected[1]()
        except (
            ValueError,
            TypeError,
            InvalidOperation,
            sqlite3.IntegrityError,
            sqlite3.Error,
            ProductNotFoundError,
            CustomerNotFoundError,
            InsufficientStockError,
            OrderNotFoundError,
            OrderCannotBeCancelledError,
            InvalidOrderStatusTransitionError,
        ) as error:
            print(f"\nError: {error}")


if __name__ == "__main__":
    main()
