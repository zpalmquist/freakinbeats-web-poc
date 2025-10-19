"""Custom exceptions for the application."""


class ValidationError(Exception):
    """Raised when order data validation fails."""
    pass


class PriceVerificationError(ValidationError):
    """Raised when cart item prices don't match database prices."""
    pass


class ItemNotFoundError(ValidationError):
    """Raised when a cart item's listing is not found in database."""
    pass
