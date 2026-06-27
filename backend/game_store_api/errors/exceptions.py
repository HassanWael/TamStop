class GameStoreError(Exception):
    """Base exception for all domain/application errors."""

    def __init__(
        self, message: str = "Service is unavailable", name: str = "GameStore"
    ) -> None:
        self.message = message
        self.name = name
        super().__init__(self.message, self.name)


class ProductNotFound(GameStoreError):
    """The requested product id does not exist."""


class InvalidCredentials(GameStoreError):
    """Login failed: unknown user or wrong password."""


class NotAuthorized(GameStoreError):
    """Authenticated, but lacking the role required for this action."""


class PaymentNotFound(GameStoreError):
    """The requested payment id does not exist (or belongs to another user)."""


class UnsupportedPaymentMethod(GameStoreError):
    """The chosen method is not available for the product's region."""


class PaymentFailed(GameStoreError):
    """The gateway declined the payment (e.g. card_declined)."""


class InvalidPaymentState(GameStoreError):
    """The operation is not allowed from the payment's current status."""


class WebhookVerificationError(GameStoreError):
    """A webhook payload failed signature verification."""
