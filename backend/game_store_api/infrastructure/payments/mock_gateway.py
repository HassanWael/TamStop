"""A self-contained gateway that simulates a PSP — no network, no credentials.

It exercises the full lifecycle (authorize → capture → refund), redirects async
methods, and signs/verifies webhooks with real HMAC-SHA256, so the whole payment
flow is demonstrable and testable end-to-end.

Test conventions (mirroring real PSP "magic amounts"):
  * any amount whose minor units end in **.99** is declined at authorization.
  * async methods (eFAWATEERcom, Zain Cash) return REQUIRES_ACTION with a
    redirect URL and settle later via a webhook.
"""
import hashlib
import hmac
from decimal import Decimal

from game_store_api.config import Config
from game_store_api.domain.entities.payment import PaymentStatus, is_async_method
from game_store_api.infrastructure.payments.gateway import (
    AuthorizationRequest,
    GatewayResult,
    PaymentGateway,
    WebhookEvent,
)


class MockGateway(PaymentGateway):
    name = "mock"

    def __init__(self, webhook_secret: str | None = None) -> None:
        self._secret = (webhook_secret or Config.PAYMENT_WEBHOOK_SECRET).encode()

    async def authorize(self, request: AuthorizationRequest) -> GatewayResult:
        provider_ref = f"mock_{request.reference}"

        if self._is_declined(request.amount):
            return GatewayResult(
                status=PaymentStatus.FAILED,
                provider_ref=provider_ref,
                failure_reason="card_declined",
            )

        if is_async_method(request.method):
            # The buyer must be redirected to complete payment out-of-band; we
            # confirm later when the gateway calls our webhook. In place of a real
            # PSP-hosted page, redirect to the app's simulated checkout.
            return GatewayResult(
                status=PaymentStatus.REQUIRES_ACTION,
                provider_ref=provider_ref,
                next_action_url=f"{Config.PUBLIC_WEB_URL}/pay/confirm?ref={provider_ref}",
            )

        return GatewayResult(
            status=PaymentStatus.AUTHORIZED, provider_ref=provider_ref
        )

    async def capture(self, provider_ref: str, amount: Decimal) -> GatewayResult:
        return GatewayResult(status=PaymentStatus.CAPTURED, provider_ref=provider_ref)

    async def refund(self, provider_ref: str, amount: Decimal) -> GatewayResult:
        return GatewayResult(status=PaymentStatus.REFUNDED, provider_ref=provider_ref)

    def verify_webhook(self, payload: bytes, signature: str) -> bool:
        expected = hmac.new(self._secret, payload, hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected, signature or "")

    def parse_webhook(self, body: dict) -> WebhookEvent:
        authorized = str(body.get("status", "")).lower() == "authorized"
        return WebhookEvent(
            provider_ref=str(body["provider_ref"]),
            status=PaymentStatus.AUTHORIZED if authorized else PaymentStatus.FAILED,
            failure_reason=None if authorized else str(body.get("reason", "declined")),
        )

    @staticmethod
    def _is_declined(amount: Decimal) -> bool:
        return int(amount * 100) % 100 == 99

    def sign(self, payload: bytes) -> str:
        """Helper used by tests/tools to produce a valid webhook signature."""
        return hmac.new(self._secret, payload, hashlib.sha256).hexdigest()
