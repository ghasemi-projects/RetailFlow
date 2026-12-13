
class ProductNotFoundError(Exception):
    """Raised when an inventory operation references a missing product."""


class InsufficientStockError(Exception):
    """Raised when the requested stock removal exceeds available stock."""
