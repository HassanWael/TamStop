"""HyperPay (OPPWA) gateway — a faithful integration skeleton.

HyperPay is one of the dominant PSPs in Saudi Arabia and the wider MENA region
and natively supports mada, STC Pay, Apple Pay and the card schemes — which is
why it's the realistic choice for a Tamatem-style storefront.

This class shows the *real* request/response shape of HyperPay's REST API
(the COPYandPAY "prepare checkout" flow). It is wired against the test host and
talks over HTTP, but needs a sandbox `entity id` + bearer token to run, so the
shipped default gateway stays `mock`. Selecting it is config-only:
`PAYMENT_GATEWAY=hyperpay` plus `HYPERPAY_ENTITY_ID` / `HYPERPAY_ACCESS_TOKEN`.

Docs: https://hyperpay.docs.oppwa.com/
"""
from decimal import Decimal

import httpx

from game_store_api.config import Config
from game_store_api.domain.entities.payment import PaymentStatus
from game_store_api.infrastructure.payments.gateway import (
    AuthorizationRequest,
    GatewayResult,
    PaymentGateway,
    WebhookEvent,
)

# HyperPay encodes the outcome in a result code. 000.000.* / 000.100.1* are the
# documented "successful"/"successfully processed in integrator test" ranges.
_SUCCESS_PREFIXES = ("000.000.", "000.100.1", "000.300.")


class HyperPayGateway(PaymentGateway):
    name = "hyperpay"

    def __init__(self) -> None:
        if not (Config.HYPERPAY_ENTITY_ID and Config.HYPERPAY_ACCESS_TOKEN):
            raise RuntimeError(
                "HyperPay selected but HYPERPAY_ENTITY_ID / HYPERPAY_ACCESS_TOKEN "
                "are unset. Provide sandbox credentials or use PAYMENT_GATEWAY=mock."
            )
        self._base_url = Config.HYPERPAY_BASE_URL
        self._entity_id = Config.HYPERPAY_ENTITY_ID
        self._headers = {"Authorization": f"Bearer {Config.HYPERPAY_ACCESS_TOKEN}"}

    async def authorize(self, request: AuthorizationRequest) -> GatewayResult:
        # COPYandPAY step 1: prepare a checkout; the buyer is then redirected to
        # the hosted widget, so every method resolves to REQUIRES_ACTION here.
        form = {
            "entityId": self._entity_id,
            "amount": f"{request.amount:.2f}",
            "currency": request.currency.value,
            "paymentType": "DB",  # debit (auth+capture); use "PA" for pre-auth
            "merchantTransactionId": request.reference,
        }
        async with httpx.AsyncClient(base_url=self._base_url, timeout=20) as client:
            resp = await client.post("/v1/checkouts", data=form, headers=self._headers)
            resp.raise_for_status()
            body = resp.json()

        checkout_id = body.get("id")
        if not checkout_id:
            return GatewayResult(
                status=PaymentStatus.FAILED,
                failure_reason=body.get("result", {}).get("description", "no_checkout_id"),
            )
        return GatewayResult(
            status=PaymentStatus.REQUIRES_ACTION,
            provider_ref=checkout_id,
            next_action_url=f"{self._base_url}/v1/paymentWidgets.js?checkoutId={checkout_id}",
        )

    async def capture(self, provider_ref: str, amount: Decimal) -> GatewayResult:
        # With paymentType "DB" the funds are already captured; we read back the
        # final status by polling the checkout's resourcePath.
        async with httpx.AsyncClient(base_url=self._base_url, timeout=20) as client:
            resp = await client.get(
                f"/v1/checkouts/{provider_ref}/payment",
                params={"entityId": self._entity_id},
                headers=self._headers,
            )
            resp.raise_for_status()
            body = resp.json()

        code = body.get("result", {}).get("code", "")
        if self._is_success(code):
            return GatewayResult(status=PaymentStatus.CAPTURED, provider_ref=provider_ref)
        return GatewayResult(
            status=PaymentStatus.FAILED,
            provider_ref=provider_ref,
            failure_reason=body.get("result", {}).get("description", code),
        )

    async def refund(self, provider_ref: str, amount: Decimal) -> GatewayResult:
        form = {
            "entityId": self._entity_id,
            "amount": f"{amount:.2f}",
            "paymentType": "RF",  # refund
        }
        async with httpx.AsyncClient(base_url=self._base_url, timeout=20) as client:
            resp = await client.post(
                f"/v1/payments/{provider_ref}", data=form, headers=self._headers
            )
            resp.raise_for_status()
            code = resp.json().get("result", {}).get("code", "")
        if self._is_success(code):
            return GatewayResult(status=PaymentStatus.REFUNDED, provider_ref=provider_ref)
        return GatewayResult(
            status=PaymentStatus.FAILED, provider_ref=provider_ref, failure_reason=code
        )

    def verify_webhook(self, payload: bytes, signature: str) -> bool:
        # HyperPay signs notifications with AES; verifying requires decrypting with
        # the configured webhook secret. Out of scope for the skeleton.
        raise NotImplementedError("HyperPay webhook decryption not implemented")

    def parse_webhook(self, body: dict) -> WebhookEvent:
        code = body.get("payload", {}).get("result", {}).get("code", "")
        status = PaymentStatus.AUTHORIZED if self._is_success(code) else PaymentStatus.FAILED
        return WebhookEvent(provider_ref=body["payload"]["id"], status=status)

    @staticmethod
    def _is_success(code: str) -> bool:
        return code.startswith(_SUCCESS_PREFIXES)
