

from retailflow.database.connection import DATABASE_PATH, get_connection
from retailflow.exceptions import (
    InsufficientStockError,
    ProductNotFoundError,
)
from retailflow.models.inventory_transaction import InventoryTransaction
from retailflow.repositories.inventory_repository import InventoryRepository


class InventoryService:
    """Handle inventory operations and their business rules."""

    def __init__(
        self,
        inventory_repository: InventoryRepository | None = None,
        database_path=DATABASE_PATH,
    ) -> None:
        self.database_path = database_path
        self.inventory_repository = (
            inventory_repository
            or InventoryRepository(database_path)
        )

    def stock_in(
        self,
        product_id: int,
        quantity: int,
        note: str | None = None,
    ) -> int:
        """Increase product stock and record an IN transaction."""
        return self._change_stock(
            product_id,
            quantity,
            "IN",
            note,
        )

    def stock_out(
        self,
        product_id: int,
        quantity: int,
        note: str | None = None,
    ) -> int:
        """Decrease product stock and record an OUT transaction."""
        return self._change_stock(
            product_id,
            quantity,
            "OUT",
            note,
        )

    def _change_stock(
        self,
        product_id: int,
        quantity: int,
        transaction_type: str,
        note: str | None,
    ) -> int:
        transaction = InventoryTransaction(
            product_id=product_id,
            transaction_type=transaction_type,
            quantity=quantity,
            note=note,
        )

        connection = get_connection(self.database_path)

        try:
            connection.execute("BEGIN IMMEDIATE")

            current_stock = (
                self.inventory_repository.get_product_stock(
                    connection,
                    product_id,
                )
            )

            if current_stock is None:
                raise ProductNotFoundError(
                    f"Product with ID {product_id} was not found."
                )

            if transaction_type == "OUT" and quantity > current_stock:
                raise InsufficientStockError(
                    f"Insufficient stock. Available: {current_stock}, "
                    f"requested: {quantity}."
                )

            if transaction_type == "IN":
                new_stock = current_stock + quantity
            else:
                new_stock = current_stock - quantity

            self.inventory_repository.update_product_stock(
                connection,
                product_id,
                new_stock,
            )

            transaction_id = (
                self.inventory_repository.add_with_connection(
                    connection,
                    transaction,
                )
            )

            connection.commit()
            return transaction_id

        except Exception:
            connection.rollback()
            raise

        finally:
            connection.close()
