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
