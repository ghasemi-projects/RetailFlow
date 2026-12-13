
from decimal import Decimal


class Product:
    def __init__(self, name: str, price: Decimal, stock: int):
        self.name = name
        self.price = price
        self.stock = stock
        self._discount_percentage = Decimal(0)

    @property
    def name(self) -> str:
        return self._name

    @name.setter
    def name(self, value: str) -> None:
        if not isinstance(value, str):
            raise TypeError("Product name must be a string.")

        value = value.strip()

        if not value:
            raise ValueError("Product name cannot be empty.")

        self._name = value

    @property
    def price(self) -> Decimal:
        return self._price

    @price.setter
    def price(self, value: Decimal) -> None:
        if not isinstance(value, Decimal):
            raise TypeError("Price must be a Decimal.")

        if not value.is_finite():
            raise ValueError("Price must be a finite number.")

        if value < 0:
            raise ValueError("Price cannot be negative.")

        self._price = value

    @property
    def stock(self) -> int:
        return self._stock

    @stock.setter
    def stock(self, value: int) -> None:
        if isinstance(value, bool) or not isinstance(value, int):
            raise TypeError("Stock must be an integer.")

        if value < 0:
            raise ValueError("Stock cannot be negative.")

        self._stock = value

    @property
    def discount_percentage(self) -> Decimal:
        return self._discount_percentage

    @property
    def discounted_price(self) -> Decimal:
        discount_rate = self.discount_percentage / Decimal(100)
        return self.price * (Decimal(1) - discount_rate)

    def add_stock(self, quantity: int) -> None:
        if isinstance(quantity, bool) or not isinstance(quantity, int):
            raise TypeError("Quantity must be an integer.")

        if quantity <= 0:
            raise ValueError("Quantity must be greater than zero.")

        self.stock += quantity

    def remove_stock(self, quantity: int) -> None:
        if isinstance(quantity, bool) or not isinstance(quantity, int):
            raise TypeError("Quantity must be an integer.")

        if quantity <= 0:
            raise ValueError("Quantity must be greater than zero.")

        if quantity > self.stock:
            raise ValueError("Insufficient stock.")

        self.stock -= quantity

    def get_inventory_value(self) -> Decimal:
        return self.price * self.stock

    def apply_discount(self, percentage: Decimal) -> None:
        if not isinstance(percentage, Decimal):
            raise TypeError("Discount percentage must be a Decimal.")

        if not percentage.is_finite():
            raise ValueError("Discount percentage must be finite.")

        if not Decimal(0) <= percentage <= Decimal(100):
            raise ValueError("Discount must be between 0 and 100.")

        self._discount_percentage = percentage
