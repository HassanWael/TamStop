from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Any

from game_store_api.domain.entities.base_entity import BaseEntity
from game_store_api.domain.entities.product import Location


class Currency(str, Enum):
    """ISO-4217 currencies for the two regions the store operates in."""

    JOD = "JOD"  # Jordanian dinar
    SAR = "SAR"  # Saudi riyal


class PaymentMethod(str, Enum):
    """Payment methods, weighted towards the MENA market Tamatem operates in."""

    # International card schemes (available in both regions)
    VISA = "visa"
    MASTERCARD = "mastercard"
    APPLE_PAY = "apple_pay"
    PAYPAL = "paypal"  # global wallet, routed to PayPal (settles in USD)
    # Saudi Arabia
    MADA = "mada"  # KSA domestic debit network
    STC_PAY = "stc_pay"  # KSA digital wallet
    # Jordan
    EFAWATEERCOM = "efawateercom"  # JoPACC bill-payment / voucher rail (async)
    CLIQ = "cliq"  # JoPACC instant account-to-account transfer
    ZAIN_CASH = "zain_cash"  # Jordanian mobile wallet (async redirect)


class PaymentStatus(str, Enum):
    """Lifecycle of a payment. Terminal states: CAPTURED, FAILED, REFUNDED, CANCELLED."""

    PENDING = "pending"  # created, gateway not yet contacted
    REQUIRES_ACTION = "requires_action"  # async: awaiting redirect/voucher confirmation
    AUTHORIZED = "authorized"  # funds held, not yet captured
    CAPTURED = "captured"  # funds captured — the success state
    FAILED = "failed"  # gateway declined or errored
    REFUNDED = "refunded"  # a captured payment was reversed
    CANCELLED = "cancelled"  # abandoned before capture


# --- Region rules -----------------------------------------------------------
# A product's location dictates its settlement currency and the methods a buyer
# in that region can pay with. Centralised here so onboarding a method is a
# one-line change rather than a hunt through the codebase.

_CURRENCY_BY_LOCATION: dict[Location, Currency] = {
    Location.JO: Currency.JOD,
    Location.SA: Currency.SAR,
}

_METHODS_BY_LOCATION: dict[Location, list[PaymentMethod]] = {
    Location.SA: [
        PaymentMethod.MADA,
        PaymentMethod.STC_PAY,
        PaymentMethod.APPLE_PAY,
        PaymentMethod.VISA,
        PaymentMethod.MASTERCARD,
        PaymentMethod.PAYPAL,
    ],
    Location.JO: [
        PaymentMethod.EFAWATEERCOM,
        PaymentMethod.CLIQ,
        PaymentMethod.ZAIN_CASH,
        PaymentMethod.VISA,
        PaymentMethod.MASTERCARD,
        PaymentMethod.APPLE_PAY,
        PaymentMethod.PAYPAL,
    ],
}

# Methods that settle out-of-band (the buyer is redirected to approve), so the
# gateway returns REQUIRES_ACTION and the payment is captured on return/webhook.
_ASYNC_METHODS: frozenset[PaymentMethod] = frozenset(
    {PaymentMethod.EFAWATEERCOM, PaymentMethod.ZAIN_CASH, PaymentMethod.PAYPAL}
)


def currency_for_location(location: Location) -> Currency:
    return _CURRENCY_BY_LOCATION[location]


def methods_for_location(location: Location) -> list[PaymentMethod]:
    return _METHODS_BY_LOCATION[location]


def method_supported_in(method: PaymentMethod, location: Location) -> bool:
    return method in _METHODS_BY_LOCATION[location]


def is_async_method(method: PaymentMethod) -> bool:
    """True if the method confirms asynchronously (REQUIRES_ACTION → webhook)."""
    return method in _ASYNC_METHODS


@dataclass
class Payment(BaseEntity):
    user_id: int
    product_id: int
    amount: Decimal
    currency: Currency
    method: PaymentMethod
    status: PaymentStatus
    provider: str
    provider_ref: str | None
    idempotency_key: str | None
    order_id: int | None
    next_action_url: str | None
    failure_reason: str | None
    updated_at: datetime | None

    def __init__(
        self,
        user_id: int,
        product_id: int,
        amount: Decimal,
        currency: Currency,
        method: PaymentMethod,
        status: PaymentStatus = PaymentStatus.PENDING,
        provider: str = "mock",
        provider_ref: str | None = None,
        idempotency_key: str | None = None,
        order_id: int | None = None,
        next_action_url: str | None = None,
        failure_reason: str | None = None,
        id: int | None = None,
        created_at: datetime | None = None,
        updated_at: datetime | None = None,
    ) -> None:
        self.user_id = user_id
        self.product_id = product_id
        self.amount = amount
        self.currency = currency
        self.method = method
        self.status = status
        self.provider = provider
        self.provider_ref = provider_ref
        self.idempotency_key = idempotency_key
        self.order_id = order_id
        self.next_action_url = next_action_url
        self.failure_reason = failure_reason
        self.updated_at = updated_at
        super().__init__(id, created_at)

    def to_dict(self) -> dict[str, Any]:
        # id/created_at/updated_at are DB-managed, so they are intentionally omitted.
        return {
            "user_id": self.user_id,
            "product_id": self.product_id,
            "amount": self.amount,
            "currency": self.currency,
            "method": self.method,
            "status": self.status,
            "provider": self.provider,
            "provider_ref": self.provider_ref,
            "idempotency_key": self.idempotency_key,
            "order_id": self.order_id,
            "next_action_url": self.next_action_url,
            "failure_reason": self.failure_reason,
        }
