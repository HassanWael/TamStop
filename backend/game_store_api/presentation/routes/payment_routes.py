from fastapi import APIRouter, Header, Query, status
from starlette.requests import Request

from game_store_api.application.payment_service import PaymentService
from game_store_api.domain.entities.product import Location
from game_store_api.errors.exceptions import PaymentNotFound
from game_store_api.presentation.models.payment import (
    CreatePaymentRequest,
    MockConfirmRequest,
    PaymentEventResponse,
    PaymentMethodsResponse,
    PaymentPageResponse,
    PaymentResponse,
)

payment_router = APIRouter(prefix="/api/payments", tags=["payments"])

payment_service = PaymentService()


# Declared before "/{payment_id}" so the literal path wins over the id matcher.
@payment_router.get("/methods", response_model=PaymentMethodsResponse)
async def list_methods(location: Location = Query(...)) -> PaymentMethodsResponse:
    """Methods + settlement currency available to a buyer in `location`."""
    currency, methods = payment_service.available_methods(location)
    return PaymentMethodsResponse(
        location=location, currency=currency, methods=methods
    )


@payment_router.get("", response_model=PaymentPageResponse)
async def list_payments(
    request: Request,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
) -> PaymentPageResponse:
    """The current user's payment history (newest first)."""
    items, total = await payment_service.list_payments(
        user_id=request.state.user_id, page=page, page_size=page_size
    )
    return PaymentPageResponse(
        items=[PaymentResponse.from_entity(p) for p in items],
        page=page,
        page_size=page_size,
        total=total,
    )


@payment_router.post(
    "", response_model=PaymentResponse, status_code=status.HTTP_201_CREATED
)
async def create_payment(
    body: CreatePaymentRequest,
    request: Request,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
) -> PaymentResponse:
    """Pay for a product. The response `status` reflects the outcome:
    `captured` (done), `requires_action` (redirect to `next_action_url`), or
    `failed`. Send an `Idempotency-Key` to make retries safe.
    """
    payment = await payment_service.create_payment(
        user_id=request.state.user_id,
        product_id=body.product_id,
        method=body.method,
        idempotency_key=idempotency_key,
    )
    return PaymentResponse.from_entity(payment)


@payment_router.post("/webhook")
async def payments_webhook(
    request: Request,
    x_signature: str = Header(default="", alias="X-Signature"),
) -> dict[str, bool]:
    """Receive asynchronous PSP notifications (HMAC-verified, no user session)."""
    raw = await request.body()
    await payment_service.handle_webhook(raw, x_signature)
    return {"received": True}


@payment_router.post("/mock/confirm", response_model=PaymentResponse)
async def mock_confirm(body: MockConfirmRequest, request: Request) -> PaymentResponse:
    """Simulate the buyer completing an async payment on the PSP-hosted page.

    Backs the local `/pay/confirm` checkout simulation; mock gateway only.
    """
    payment = await payment_service.simulate_async_confirmation(
        body.provider_ref, body.approve
    )
    if payment is None:
        raise PaymentNotFound("No payment matches that reference")
    return PaymentResponse.from_entity(payment)


@payment_router.get("/{payment_id}", response_model=PaymentResponse)
async def get_payment(payment_id: int, request: Request) -> PaymentResponse:
    payment = await payment_service.get_payment(
        user_id=request.state.user_id, payment_id=payment_id
    )
    return PaymentResponse.from_entity(payment)


@payment_router.get("/{payment_id}/events", response_model=list[PaymentEventResponse])
async def payment_events(payment_id: int, request: Request) -> list[PaymentEventResponse]:
    """The audit timeline for one payment (created → … → captured/failed/refunded)."""
    events = await payment_service.get_events(
        user_id=request.state.user_id, payment_id=payment_id
    )
    return [PaymentEventResponse.from_entity(e) for e in events]


@payment_router.post("/{payment_id}/capture", response_model=PaymentResponse)
async def capture_payment(payment_id: int, request: Request) -> PaymentResponse:
    """Finalize a redirect payment after the buyer approves and returns (e.g. PayPal)."""
    payment = await payment_service.capture_pending(
        user_id=request.state.user_id, payment_id=payment_id
    )
    return PaymentResponse.from_entity(payment)


@payment_router.post("/{payment_id}/refund", response_model=PaymentResponse)
async def refund_payment(payment_id: int, request: Request) -> PaymentResponse:
    payment = await payment_service.refund(
        user_id=request.state.user_id, payment_id=payment_id
    )
    return PaymentResponse.from_entity(payment)
