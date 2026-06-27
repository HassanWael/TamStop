from typing import Callable

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from starlette.requests import Request

from game_store_api.errors.exceptions import (
    GameStoreError,
    InvalidCredentials,
    InvalidPaymentState,
    NotAuthorized,
    PaymentFailed,
    PaymentNotFound,
    ProductNotFound,
    UnsupportedPaymentMethod,
    WebhookVerificationError,
)


def create_exception_handler(
    status_code: int, default_message: str
) -> Callable[[Request, GameStoreError], JSONResponse]:
    async def exception_handler(_: Request, exc: GameStoreError) -> JSONResponse:
        # 401s advertise the scheme so clients know to send a Bearer token.
        headers = {"WWW-Authenticate": "Bearer"} if status_code == 401 else None
        return JSONResponse(
            status_code=status_code,
            content={"detail": exc.message or default_message},
            headers=headers,
        )

    return exception_handler  # type: ignore[return-value]


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(
        ProductNotFound, create_exception_handler(404, "Not found")  # type: ignore[arg-type]
    )
    app.add_exception_handler(
        InvalidCredentials,
        create_exception_handler(401, "Invalid authentication credentials"),  # type: ignore[arg-type]
    )
    app.add_exception_handler(
        NotAuthorized, create_exception_handler(403, "Forbidden")  # type: ignore[arg-type]
    )
    app.add_exception_handler(
        PaymentNotFound, create_exception_handler(404, "Payment not found")  # type: ignore[arg-type]
    )
    app.add_exception_handler(
        UnsupportedPaymentMethod,
        create_exception_handler(422, "Unsupported payment method"),  # type: ignore[arg-type]
    )
    app.add_exception_handler(
        PaymentFailed, create_exception_handler(402, "Payment failed")  # type: ignore[arg-type]
    )
    app.add_exception_handler(
        InvalidPaymentState,
        create_exception_handler(409, "Invalid payment state"),  # type: ignore[arg-type]
    )
    app.add_exception_handler(
        WebhookVerificationError,
        create_exception_handler(400, "Webhook verification failed"),  # type: ignore[arg-type]
    )
