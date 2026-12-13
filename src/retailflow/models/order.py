
from datetime import datetime
from decimal import Decimal
from typing import ClassVar

from retailflow.models.order_item import OrderItem


class Order:
    """Represent a customer order containing multiple items."""

    VALID_STATUSES: ClassVar[set[str]] = {
        "PENDING",
        "CONFIRMED",
        "SHIPPED",
        "DELIVERED",
        "CANCELLED",
    }

    def __init__(
        self,
        customer_id: int,
        items: list[OrderItem] | None = None,
        status: str = "PENDING",
        order_id: int | None = None,
        created_at: datetime | None = None,
    ) -> None:
        self.order_id = order_id
        self.customer_id = customer_id
        self.items = items if items is not None else []
        self.status = status
        self.created_at = (
            created_at if created_at is not None else datetime.now()
        )

    @property
    def order_id(self) -> int | None:
        return self._order_id

    @order_id.setter
    def order_id(self, value: int | None) -> None:
        if value is not None:
            if isinstance(value, bool) or not isinstance(value, int):
                raise TypeError("Order ID must be an integer.")

            if value <= 0:
                raise ValueError("Order ID must be positive.")

        self._order_id = value

    @property
    def customer_id(self) -> int:
        return self._customer_id

    @customer_id.setter
    def customer_id(self, value: int) -> None:
        if isinstance(value, bool) or not isinstance(value, int):
            raise TypeError("Customer ID must be an integer.")

        if value <= 0:
            raise ValueError("Customer ID must be positive.")

        self._customer_id = value

    @property
    def items(self) -> list[OrderItem]:
        return self._items

    @items.setter
    def items(self, value: list[OrderItem]) -> None:
        if not isinstance(value, list):
            raise TypeError("Order items must be a list.")

        if not all(isinstance(item, OrderItem) for item in value):
            raise TypeError("Every item must be an OrderItem.")

        self._items = value

    @property
    def status(self) -> str:
        return self._status

    @status.setter
    def status(self, value: str) -> None:
        if not isinstance(value, str):
            raise TypeError("Order status must be a string.")

        value = value.strip().upper()

        if value not in self.VALID_STATUSES:
            raise ValueError("Invalid order status.")

        self._status = value

    @property
    def created_at(self) -> datetime:
        return self._created_at

    @created_at.setter
    def created_at(self, value: datetime) -> None:
        if not isinstance(value, datetime):
            raise TypeError("Created at must be a datetime.")

        self._created_at = value

    @property
    def total(self) -> Decimal:
        return sum(
            (item.total for item in self.items),
            Decimal(0),
        )

    def add_item(self, item: OrderItem) -> None:
        if not isinstance(item, OrderItem):
            raise TypeError("Item must be an OrderItem.")

        self.items.append(item)

    def remove_item(self, product_id: int) -> None:
        if isinstance(product_id, bool) or not isinstance(product_id, int):
            raise TypeError("Product ID must be an integer.")

        for index, item in enumerate(self.items):
            if item.product_id == product_id:
                del self.items[index]
                return

        raise ValueError("Product not found in order.")
