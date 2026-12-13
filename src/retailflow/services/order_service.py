
from decimal import Decimal
from typing import ClassVar

from retailflow.database.connection import DATABASE_PATH, get_connection
from retailflow.exceptions import (
    CustomerNotFoundError,
    InsufficientStockError,
    InvalidOrderStatusTransitionError,
    OrderCannotBeCancelledError,
    OrderNotFoundError,
    ProductNotFoundError,
)
from retailflow.models.inventory_transaction import InventoryTransaction
from retailflow.models.order import Order
from retailflow.models.order_item import OrderItem
from retailflow.repositories.inventory_repository import InventoryRepository
from retailflow.repositories.order_repository import OrderRepository


class OrderService:
    """Handle order creation, status changes, and cancellation."""

    CANCELLABLE_STATUSES: ClassVar[set[str]] = {
        "PENDING",
        "CONFIRMED",
    }

    VALID_STATUS_TRANSITIONS: ClassVar[dict[str, str]] = {
        "PENDING": "CONFIRMED",
        "CONFIRMED": "SHIPPED",
        "SHIPPED": "DELIVERED",
    }

    def __init__(
        self,
        order_repository: OrderRepository | None = None,
        inventory_repository: InventoryRepository | None = None,
        database_path=DATABASE_PATH,
    ) -> None:
        self.database_path = database_path

        self.order_repository = (
            order_repository
            or OrderRepository(database_path)
        )

        self.inventory_repository = (
            inventory_repository
            or InventoryRepository(database_path)
        )

    def create_order(self, order: Order) -> int:
        """Create an order and update inventory atomically."""
        if not isinstance(order, Order):
            raise TypeError("Order must be an Order instance.")

        if not order.items:
            raise ValueError("An order must contain at least one item.")

        connection = get_connection(self.database_path)

        try:
            connection.execute("BEGIN IMMEDIATE")

            customer = connection.execute(
                """
                SELECT id
                FROM customers
                WHERE id = ?
                """,
                (order.customer_id,),
            ).fetchone()

            if customer is None:
                raise CustomerNotFoundError(
                    f"Customer with ID {order.customer_id} "
                    "was not found."
                )

            product_data = {}
            requested_quantities = {}

            for item in order.items:
                product_id = item.product_id

                if product_id not in product_data:
                    row = connection.execute(
                        """
                        SELECT
                            id,
                            name,
                            price,
                            stock,
                            discount_percentage
                        FROM products
                        WHERE id = ?
                        """,
                        (product_id,),
                    ).fetchone()

                    if row is None:
                        raise ProductNotFoundError(
                            f"Product with ID {product_id} "
                            "was not found."
                        )

                    product_data[product_id] = row
                    requested_quantities[product_id] = 0

                requested_quantities[product_id] += item.quantity

            for product_id, requested_quantity in (
                requested_quantities.items()
            ):
                available_stock = product_data[product_id]["stock"]

                if requested_quantity > available_stock:
                    raise InsufficientStockError(
                        f"Insufficient stock for product {product_id}. "
                        f"Available: {available_stock}, "
                        f"requested: {requested_quantity}."
                    )

            order_items = []

            for item in order.items:
                product = product_data[item.product_id]

                order_items.append(
                    OrderItem(
                        product_id=item.product_id,
                        product_name=product["name"],
                        unit_price=Decimal(product["price"]),
                        quantity=item.quantity,
                        discount_percentage=Decimal(
                            product["discount_percentage"]
                        ),
                    )
                )

            saved_order = Order(
                customer_id=order.customer_id,
                items=order_items,
                status=order.status,
                created_at=order.created_at,
            )

            order_id = self.order_repository.add_with_connection(
                connection,
                saved_order,
            )

            for product_id, requested_quantity in (
                requested_quantities.items()
            ):
                current_stock = product_data[product_id]["stock"]
                new_stock = current_stock - requested_quantity

                self.inventory_repository.update_product_stock(
                    connection,
                    product_id,
                    new_stock,
                )

                transaction = InventoryTransaction(
                    product_id=product_id,
                    transaction_type="OUT",
                    quantity=requested_quantity,
                    note=f"Order #{order_id}",
                )

                self.inventory_repository.add_with_connection(
                    connection,
                    transaction,
                )

            connection.commit()
            return order_id

        except Exception:
            connection.rollback()
            raise

        finally:
            connection.close()

    def update_order_status(
        self,
        order_id: int,
        new_status: str,
    ) -> None:
        """Move an order to its next allowed status atomically."""
        if isinstance(order_id, bool) or not isinstance(order_id, int):
            raise TypeError("Order ID must be an integer.")

        if order_id <= 0:
            raise ValueError("Order ID must be positive.")

        if not isinstance(new_status, str):
            raise TypeError("Order status must be a string.")

        new_status = new_status.strip().upper()

        if new_status not in Order.VALID_STATUSES:
            raise InvalidOrderStatusTransitionError(
                f"Invalid order status: {new_status!r}."
            )

        connection = get_connection(self.database_path)

        try:
            connection.execute("BEGIN IMMEDIATE")

            order_row = connection.execute(
                """
                SELECT status
                FROM orders
                WHERE id = ?
                """,
                (order_id,),
            ).fetchone()

            if order_row is None:
                raise OrderNotFoundError(
                    f"Order with ID {order_id} was not found."
                )

            current_status = order_row["status"]
            expected_status = self.VALID_STATUS_TRANSITIONS.get(
                current_status
            )

            if expected_status != new_status:
                raise InvalidOrderStatusTransitionError(
                    f"Cannot change order #{order_id} "
                    f"from {current_status} to {new_status}."
                )

            updated = self.order_repository.update_status_with_connection(
                connection,
                order_id,
                new_status,
            )

            if not updated:
                raise OrderNotFoundError(
                    f"Order with ID {order_id} was not found."
                )

            connection.commit()

        except Exception:
            connection.rollback()
            raise

        finally:
            connection.close()

    def cancel_order(self, order_id: int) -> None:
        """Cancel an eligible order and restore its inventory atomically."""
        if isinstance(order_id, bool) or not isinstance(order_id, int):
            raise TypeError("Order ID must be an integer.")

        if order_id <= 0:
            raise ValueError("Order ID must be positive.")

        connection = get_connection(self.database_path)

        try:
            connection.execute("BEGIN IMMEDIATE")

            order_row = connection.execute(
                """
                SELECT id, status
                FROM orders
                WHERE id = ?
                """,
                (order_id,),
            ).fetchone()

            if order_row is None:
                raise OrderNotFoundError(
                    f"Order with ID {order_id} was not found."
                )

            current_status = order_row["status"]

            if current_status not in self.CANCELLABLE_STATUSES:
                raise OrderCannotBeCancelledError(
                    f"Order #{order_id} cannot be cancelled "
                    f"because its status is {current_status}."
                )

            order_items = connection.execute(
                """
                SELECT
                    product_id,
                    SUM(quantity) AS total_quantity
                FROM order_items
                WHERE order_id = ?
                GROUP BY product_id
                """,
                (order_id,),
            ).fetchall()

            if not order_items:
                raise OrderCannotBeCancelledError(
                    f"Order #{order_id} has no items to restore."
                )

            for item in order_items:
                product_id = item["product_id"]
                quantity = item["total_quantity"]

                current_stock = (
                    self.inventory_repository.get_product_stock(
                        connection,
                        product_id,
                    )
                )

                if current_stock is None:
                    raise ProductNotFoundError(
                        f"Product with ID {product_id} "
                        "was not found."
                    )

                new_stock = current_stock + quantity

                self.inventory_repository.update_product_stock(
                    connection,
                    product_id,
                    new_stock,
                )

                transaction = InventoryTransaction(
                    product_id=product_id,
                    transaction_type="IN",
                    quantity=quantity,
                    note=f"Cancellation of order #{order_id}",
                )

                self.inventory_repository.add_with_connection(
                    connection,
                    transaction,
                )

            self.order_repository.update_status_with_connection(
                connection,
                order_id,
                "CANCELLED",
            )

            connection.commit()

        except Exception:
            connection.rollback()
            raise

        finally:
            connection.close()
