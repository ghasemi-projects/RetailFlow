
from decimal import Decimal


class OrderItem:
    """Represent a single product item within an order."""

    def __init__(
        self,
        product_id: int,
        product_name: str,
        unit_price: Decimal,
        quantity: int,
        discount_percentage: Decimal = Decimal(0),
    ) -> None:
        self.product_id = product_id
        self.product_name = product_name
        self.unit_price = unit_price
        self.quantity = quantity
        self.discount_percentage = discount_percentage

    @property
    def product_id(self) -> int:
        return self._product_id

    @product_id.setter
    def product_id(self, value: int) -> None:
        if isinstance(value, bool) or not isinstance(value, int):
            raise TypeError("Product ID must be an integer.")

        if value <= 0:
            raise ValueError("Product ID must be positive.")

        self._product_id = value

    @property
    def product_name(self) -> str:
        return self._product_name

    @product_name.setter
    def product_name(self, value: str) -> None:
        if not isinstance(value, str):
            raise TypeError("Product name must be a string.")

        value = value.strip()

        if not value:
            raise ValueError("Product name cannot be empty.")

        self._product_name = value

    @property
    def unit_price(self) -> Decimal:
        return self._unit_price

    @unit_price.setter
    def unit_price(self, value: Decimal) -> None:
        if not isinstance(value, Decimal):
            raise TypeError("Unit price must be a Decimal.")

        if not value.is_finite():
            raise ValueError("Unit price must be finite.")

        if value < 0:
            raise ValueError("Unit price cannot be negative.")

        self._unit_price = value

    @property
    def quantity(self) -> int:
        return self._quantity

    @quantity.setter
    def quantity(self, value: int) -> None:
        if isinstance(value, bool) or not isinstance(value, int):
            raise TypeError("Quantity must be an integer.")

        if value <= 0:
            raise ValueError("Quantity must be positive.")

        self._quantity = value

    @property
    def discount_percentage(self) -> Decimal:
        return self._discount_percentage

    @discount_percentage.setter
    def discount_percentage(self, value: Decimal) -> None:
        if not isinstance(value, Decimal):
            raise TypeError("Discount percentage must be a Decimal.")

        if not value.is_finite():
            raise ValueError("Discount percentage must be finite.")

        if not Decimal(0) <= value <= Decimal(100):
            raise ValueError(
                "Discount must be between 0 and 100."
            )

        self._discount_percentage = value

    @property
    def subtotal(self) -> Decimal:
        return self.unit_price * self.quantity

    @property
    def discount_amount(self) -> Decimal:
        return (
            self.subtotal
            * self.discount_percentage
            / Decimal(100)
        )

    @property
    def total(self) -> Decimal:
        return self.subtotal - self.discount_amount
