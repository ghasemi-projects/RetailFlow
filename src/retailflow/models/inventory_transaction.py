
from datetime import datetime
from typing import ClassVar


class InventoryTransaction:
    """Represent an inventory stock movement."""

    VALID_TYPES: ClassVar[set[str]] = {"IN", "OUT"}

    def __init__(
        self,
        product_id: int,
        transaction_type: str,
        quantity: int,
        note: str | None = None,
        transaction_id: int | None = None,
        created_at: datetime | None = None,
    ) -> None:
        self.transaction_id = transaction_id
        self.product_id = product_id
        self.transaction_type = transaction_type
        self.quantity = quantity
        self.note = note
        self.created_at = created_at or datetime.now()

    @property
    def transaction_id(self) -> int | None:
        return self._transaction_id

    @transaction_id.setter
    def transaction_id(self, value: int | None) -> None:
        if value is not None:
            if isinstance(value, bool) or not isinstance(value, int):
                raise TypeError("Transaction ID must be an integer.")

            if value <= 0:
                raise ValueError("Transaction ID must be positive.")

        self._transaction_id = value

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
    def transaction_type(self) -> str:
        return self._transaction_type

    @transaction_type.setter
    def transaction_type(self, value: str) -> None:
        if not isinstance(value, str):
            raise TypeError("Transaction type must be a string.")

        value = value.strip().upper()

        if value not in self.VALID_TYPES:
            raise ValueError("Transaction type must be IN or OUT.")

        self._transaction_type = value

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
    def note(self) -> str | None:
        return self._note

    @note.setter
    def note(self, value: str | None) -> None:
        if value is not None and not isinstance(value, str):
            raise TypeError("Note must be a string or None.")

        if isinstance(value, str):
            value = value.strip() or None

        self._note = value

    @property
    def created_at(self) -> datetime:
        return self._created_at

    @created_at.setter
    def created_at(self, value: datetime) -> None:
        if not isinstance(value, datetime):
            raise TypeError("Created at must be a datetime.")

        self._created_at = value
