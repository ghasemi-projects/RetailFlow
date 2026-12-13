
class OrderNotFoundError(Exception):
    """Raised when an order cannot be found."""


class OrderCannotBeCancelledError(Exception):
    """Raised when an order is not eligible for cancellation."""


class InvalidOrderStatusTransitionError(Exception):
    """Raised when an order status transition is not allowed."""
