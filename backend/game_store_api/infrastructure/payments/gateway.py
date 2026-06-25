"""PSP-agnostic payment gateway interface.

The application layer talks only to this abstraction, never to a concrete
provider. Onboarding a new PSP (HyperPay, Checkout.com, Stripe, …) is therefore
a matter of implementing `PaymentGateway` and registering it — no changes to
the service, routes or domain. This is the seam the JD's "evaluate and onboard
new payment providers" responsibility lives behind.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from decimal import Decimal

from game_store_api.domain.entities.payment import (
    Currency,
    PaymentMethod,
    PaymentStatus,
)


@dataclass
class AuthorizationRequest:
    """What the service hands a gateway to start a charge."""

    amount: Decimal
    currency: Currency
    method: PaymentMethod
    reference: str  # our internal correlation id (the idempotency key)
    return_url: str | None = None  # where async methods redirect the buyer back


@dataclass
class GatewayResult:
    """A gateway's answer to authorize / capture / refund.

    `status` is the resulting payment status; `next_action_url` is only set when
    `status is REQUIRES_ACTION` (the buyer must be redirected to complete the
    payment out-of-band, e.g. eFAWATEERcom or Zain Cash).
    """

    status: PaymentStatus
    provider_ref: str | None = None
    next_action_url: str | None = None
    failure_reason: str | None = None


@dataclass
class WebhookEvent:
    """The normalized outcome a gateway extracts from a webhook payload."""

    provider_ref: str
    status: PaymentStatus  # AUTHORIZED (proceed to capture) or FAILED
    failure_reason: str | None = None


class PaymentGateway(ABC):
    """The contract every PSP integration implements."""

    #: Stored on each payment row so a payment can always be traced to its PSP.
    name: str = "abstract"

    @abstractmethod
    async def authorize(self, request: AuthorizationRequest) -> GatewayResult:
        """Place a hold on funds. Returns AUTHORIZED, REQUIRES_ACTION or FAILED."""

    @abstractmethod
    async def capture(self, provider_ref: str, amount: Decimal) -> GatewayResult:
        """Capture previously authorized funds. Returns CAPTURED or FAILED."""

    @abstractmethod
    async def refund(self, provider_ref: str, amount: Decimal) -> GatewayResult:
        """Reverse a captured payment. Returns REFUNDED or FAILED."""

    @abstractmethod
    def verify_webhook(self, payload: bytes, signature: str) -> bool:
        """True if `signature` authenticates the raw `payload` (anti-spoofing)."""

    @abstractmethod
    def parse_webhook(self, body: dict) -> WebhookEvent:
        """Normalize a provider-specific webhook body into a WebhookEvent."""
