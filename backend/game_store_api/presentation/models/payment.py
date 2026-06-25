from datetime import datetime

from pydantic import BaseModel

from game_store_api.domain.entities.payment import (
    Currency,
    Payment,
    PaymentMethod,
    PaymentStatus,
)
from game_store_api.domain.entities.payment_event import PaymentEvent
from game_store_api.domain.entities.product import Location


class CreatePaymentRequest(BaseModel):
    product_id: int
    method: PaymentMethod


class MockConfirmRequest(BaseModel):
    """Simulates the buyer approving/declining on the (mock) hosted page."""

    provider_ref: str
    approve: bool = True


class PaymentResponse(BaseModel):
    payment_id: int
    product_id: int
    amount: float
    currency: Currency
    method: PaymentMethod
    status: PaymentStatus
    provider: str
    provider_ref: str | None
    # Set only when status is REQUIRES_ACTION — the buyer must be redirected here.
    next_action_url: str | None
    failure_reason: str | None
    order_id: int | None
    created_at: datetime

    @classmethod
    def from_entity(cls, payment: Payment) -> "PaymentResponse":
        assert payment.id is not None and payment.created_at is not None
        return cls(
            payment_id=payment.id,
            product_id=payment.product_id,
            amount=float(payment.amount),
            currency=payment.currency,
            method=payment.method,
            status=payment.status,
            provider=payment.provider,
            provider_ref=payment.provider_ref,
            next_action_url=payment.next_action_url,
            failure_reason=payment.failure_reason,
            order_id=payment.order_id,
            created_at=payment.created_at,
        )


class PaymentMethodsResponse(BaseModel):
    """The settlement currency and the methods payable in a given region."""

    location: Location
    currency: Currency
    methods: list[PaymentMethod]


class PaymentPageResponse(BaseModel):
    items: list[PaymentResponse]
    page: int
    page_size: int
    total: int


class PaymentEventResponse(BaseModel):
    """One entry in a payment's audit timeline."""

    event_type: str
    from_status: str | None
    to_status: str | None
    detail: str | None
    created_at: datetime

    @classmethod
    def from_entity(cls, event: PaymentEvent) -> "PaymentEventResponse":
        assert event.created_at is not None
        return cls(
            event_type=event.event_type,
            from_status=event.from_status,
            to_status=event.to_status,
            detail=event.detail,
            created_at=event.created_at,
        )
