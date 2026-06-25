"""PayPal gateway — a real integration against PayPal's Orders v2 REST API.

Flow (maps onto our REQUIRES_ACTION lifecycle):
  authorize() -> create a PayPal order (intent CAPTURE), return the buyer
                 approval URL as `next_action_url`  -> REQUIRES_ACTION
  (buyer approves on paypal.com, is redirected back to our return_url)
  capture()   -> capture the approved order                          -> CAPTURED
  refund()    -> look up the capture id, then refund it              -> REFUNDED

Sandbox by default. PayPal does not settle SAR/JOD, so amounts are presented in
`Config.PAYPAL_CURRENCY` (USD) — a deliberate sandbox simplification; a real
deployment would apply an FX quote. Card data never touches us (PayPal hosts the
approval), which keeps PCI scope minimal.

Webhooks: this app captures on the return redirect rather than via inbound
webhooks (PayPal can't reach localhost, and webhook verification needs several
transmission headers + a public URL), so `verify_webhook` is a safe no-op here.
"""
import time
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


class PayPalGateway(PaymentGateway):
    name = "paypal"

    def __init__(self) -> None:
        if not Config.paypal_enabled():
            raise RuntimeError(
                "PayPal selected but PAYPAL_CLIENT_ID / PAYPAL_SECRET are unset."
            )
        self._base_url = Config.PAYPAL_BASE_URL
        self._auth = (Config.PAYPAL_CLIENT_ID, Config.PAYPAL_SECRET)
        self._currency = Config.PAYPAL_CURRENCY
        self._token: str | None = None
        self._token_expiry: float = 0.0

    # --- auth --------------------------------------------------------------
    async def _access_token(self, client: httpx.AsyncClient) -> str:
        # Reuse the token until ~60s before it expires.
        if self._token and time.time() < self._token_expiry - 60:
            return self._token
        resp = await client.post(
            "/v1/oauth2/token",
            data={"grant_type": "client_credentials"},
            auth=self._auth,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        resp.raise_for_status()
        body = resp.json()
        self._token = body["access_token"]
        self._token_expiry = time.time() + float(body.get("expires_in", 0))
        return self._token

    async def _client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(base_url=self._base_url, timeout=30)

    # --- lifecycle ---------------------------------------------------------
    async def authorize(self, request: AuthorizationRequest) -> GatewayResult:
        return_url = request.return_url or Config.PAYMENT_RETURN_URL
        cancel_url = f"{Config.PUBLIC_WEB_URL}/products"
        order = {
            "intent": "CAPTURE",
            "purchase_units": [
                {
                    "amount": {
                        "currency_code": self._currency,
                        "value": f"{request.amount:.2f}",
                    },
                    "custom_id": request.reference,
                }
            ],
            "application_context": {
                "brand_name": "Tamatem Store",
                "user_action": "PAY_NOW",
                "return_url": return_url,
                "cancel_url": cancel_url,
            },
        }
        try:
            async with await self._client() as client:
                token = await self._access_token(client)
                resp = await client.post(
                    "/v2/checkout/orders",
                    json=order,
                    headers={
                        "Authorization": f"Bearer {token}",
                        "Content-Type": "application/json",
                        # PayPal's own idempotency mechanism.
                        "PayPal-Request-Id": request.reference,
                    },
                )
        except httpx.HTTPError as exc:
            return GatewayResult(status=PaymentStatus.FAILED, failure_reason=_exc_reason(exc))
        if resp.status_code not in (200, 201):
            return GatewayResult(
                status=PaymentStatus.FAILED, failure_reason=_short_error(resp)
            )
        body = resp.json()
        approval = _link(body, "approve") or _link(body, "payer-action")
        if not approval:
            return GatewayResult(
                status=PaymentStatus.FAILED, failure_reason="no_approval_link"
            )
        return GatewayResult(
            status=PaymentStatus.REQUIRES_ACTION,
            provider_ref=body["id"],
            next_action_url=approval,
        )

    async def capture(self, provider_ref: str, amount: Decimal) -> GatewayResult:
        try:
            async with await self._client() as client:
                token = await self._access_token(client)
                resp = await client.post(
                    f"/v2/checkout/orders/{provider_ref}/capture",
                    headers={
                        "Authorization": f"Bearer {token}",
                        "Content-Type": "application/json",
                    },
                )
        except httpx.HTTPError as exc:
            return GatewayResult(
                status=PaymentStatus.FAILED,
                provider_ref=provider_ref,
                failure_reason=_exc_reason(exc),
            )
        if resp.status_code in (200, 201) and resp.json().get("status") == "COMPLETED":
            return GatewayResult(status=PaymentStatus.CAPTURED, provider_ref=provider_ref)
        return GatewayResult(
            status=PaymentStatus.FAILED,
            provider_ref=provider_ref,
            failure_reason=_short_error(resp),
        )

    async def refund(self, provider_ref: str, amount: Decimal) -> GatewayResult:
        try:
            async with await self._client() as client:
                token = await self._access_token(client)
                auth_header = {"Authorization": f"Bearer {token}"}
                # The order id isn't refundable directly; resolve the capture id first.
                order = await client.get(
                    f"/v2/checkout/orders/{provider_ref}", headers=auth_header
                )
                capture_id = (
                    _capture_id(order.json()) if order.status_code == 200 else None
                )
                if not capture_id:
                    return GatewayResult(
                        status=PaymentStatus.FAILED,
                        provider_ref=provider_ref,
                        failure_reason="capture_not_found",
                    )
                resp = await client.post(
                    f"/v2/payments/captures/{capture_id}/refund",
                    headers={**auth_header, "Content-Type": "application/json"},
                )
        except httpx.HTTPError as exc:
            return GatewayResult(
                status=PaymentStatus.FAILED,
                provider_ref=provider_ref,
                failure_reason=_exc_reason(exc),
            )
        if resp.status_code in (200, 201):
            return GatewayResult(status=PaymentStatus.REFUNDED, provider_ref=provider_ref)
        return GatewayResult(
            status=PaymentStatus.FAILED,
            provider_ref=provider_ref,
            failure_reason=_short_error(resp),
        )

    # --- webhooks (not used in the capture-on-return flow) -----------------
    def verify_webhook(self, payload: bytes, signature: str) -> bool:
        return False

    def parse_webhook(self, body: dict) -> WebhookEvent:
        raise NotImplementedError("PayPal uses capture-on-return in this app")


def _link(body: dict, rel: str) -> str | None:
    for link in body.get("links", []):
        if link.get("rel") == rel:
            return link.get("href")
    return None


def _capture_id(order: dict) -> str | None:
    for unit in order.get("purchase_units", []):
        for capture in unit.get("payments", {}).get("captures", []):
            if capture.get("id"):
                return capture["id"]
    return None


def _short_error(resp: httpx.Response) -> str:
    try:
        body = resp.json()
        return str(body.get("name") or body.get("message") or resp.status_code)
    except Exception:
        return f"http_{resp.status_code}"


def _exc_reason(exc: httpx.HTTPError) -> str:
    if isinstance(exc, httpx.HTTPStatusError):
        # e.g. a 401 from the OAuth token call (bad client id/secret).
        return _short_error(exc.response)
    return type(exc).__name__
