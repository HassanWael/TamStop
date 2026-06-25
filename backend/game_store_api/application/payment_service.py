import json

from sqlalchemy.ext.asyncio import AsyncConnection

from game_store_api.application.base_service import BaseService
from game_store_api.config import Config
from game_store_api.domain.entities.order import Order
from game_store_api.domain.entities.payment import (
    Currency,
    Payment,
    PaymentMethod,
    PaymentStatus,
    currency_for_location,
    method_supported_in,
    methods_for_location,
)
from game_store_api.domain.entities.payment_event import PaymentEvent
from game_store_api.domain.entities.product import Location
from game_store_api.errors.exceptions import (
    InvalidPaymentState,
    PaymentNotFound,
    ProductNotFound,
    UnsupportedPaymentMethod,
    WebhookVerificationError,
)
from game_store_api.infrastructure.payments.gateway import (
    AuthorizationRequest,
    PaymentGateway,
)
from game_store_api.infrastructure.payments.mock_gateway import MockGateway
from game_store_api.infrastructure.payments.registry import (
    gateway_for_method,
    get_default_gateway,
)
from game_store_api.infrastructure.repo.order_repo import OrderRepo
from game_store_api.infrastructure.repo.payment_event_repo import PaymentEventRepo
from game_store_api.infrastructure.repo.payment_repo import PaymentRepo
from game_store_api.infrastructure.repo.product_repo import ProductRepo
from game_store_api.infrastructure.unit_of_work import uow

# Statuses from which no further automatic transition should happen — used to
# make webhook delivery idempotent (PSPs retry until they get a 2xx).
_TERMINAL = {PaymentStatus.CAPTURED, PaymentStatus.FAILED, PaymentStatus.REFUNDED}


class PaymentService(BaseService):
    def __init__(self, default_gateway: PaymentGateway | None = None) -> None:
        self.product_repo = ProductRepo()
        self.payment_repo = PaymentRepo()
        self.event_repo = PaymentEventRepo()
        self.order_repo = OrderRepo()
        # The default gateway handles regional methods and webhooks; specific
        # methods (e.g. paypal) are routed elsewhere via `_gateway_for`.
        # Injectable for tests.
        self.default_gateway = default_gateway or get_default_gateway()
        super().__init__()

    def _gateway_for(self, method: PaymentMethod) -> PaymentGateway:
        gateway = gateway_for_method(method)
        # Honour an injected default (tests) for everything it owns.
        if gateway is get_default_gateway():
            return self.default_gateway
        return gateway

    # --- read-only domain query (no DB) -----------------------------------
    def available_methods(
        self, location: Location
    ) -> tuple[Currency, list[PaymentMethod]]:
        """The settlement currency and payable methods for a region."""
        return currency_for_location(location), methods_for_location(location)

    # --- create ------------------------------------------------------------
    @uow
    async def create_payment(
        self,
        user_id: int,
        product_id: int,
        method: PaymentMethod,
        idempotency_key: str | None = None,
        *,
        connection: AsyncConnection,
    ) -> Payment:
        # Idempotent replay: same user + key always yields the original payment.
        if idempotency_key is not None:
            existing = await self.payment_repo.fetch_by_idempotency_key(
                user_id, idempotency_key, connection=connection
            )
            if existing is not None:
                return existing

        product = await self.product_repo.fetch(product_id, connection=connection)
        if product is None:
            raise ProductNotFound(f"Product {product_id} not found")

        currency = currency_for_location(product.location)
        if not method_supported_in(method, product.location):
            raise UnsupportedPaymentMethod(
                f"{method.value} is not available in {product.location.value}"
            )

        gateway = self._gateway_for(method)
        payment = await self.payment_repo.insert(
            Payment(
                user_id=user_id,
                product_id=product_id,
                amount=product.price,
                currency=currency,
                method=method,
                status=PaymentStatus.PENDING,
                provider=gateway.name,
                idempotency_key=idempotency_key,
            ),
            connection=connection,
        )
        assert payment is not None and payment.id is not None
        await self._record_event(
            payment.id, "created", None, PaymentStatus.PENDING, None, connection
        )

        reference = idempotency_key or f"pay_{payment.id}"
        result = await gateway.authorize(
            AuthorizationRequest(
                amount=payment.amount,
                currency=currency,
                method=method,
                reference=reference,
                # Where the buyer returns after approving an async/redirect method.
                return_url=f"{Config.PUBLIC_WEB_URL}/pay/return?payment_id={payment.id}",
            )
        )

        if result.status is PaymentStatus.FAILED:
            # A decline is a normal, recorded outcome — return the FAILED payment
            # (the route surfaces it) rather than raising and losing the audit row.
            return await self._transition(
                payment,
                PaymentStatus.FAILED,
                connection,
                event_type="authorization_failed",
                provider_ref=result.provider_ref,
                failure_reason=result.failure_reason,
            )

        if result.status is PaymentStatus.REQUIRES_ACTION:
            # Async method: hand the buyer a redirect URL; a webhook finishes it.
            return await self._transition(
                payment,
                PaymentStatus.REQUIRES_ACTION,
                connection,
                event_type="requires_action",
                provider_ref=result.provider_ref,
                next_action_url=result.next_action_url,
            )

        # Synchronous method authorized — capture and fulfil immediately.
        payment = await self._transition(
            payment,
            PaymentStatus.AUTHORIZED,
            connection,
            event_type="authorized",
            provider_ref=result.provider_ref,
        )
        return await self._capture_and_fulfil(payment, gateway, connection)

    # --- read --------------------------------------------------------------
    @uow
    async def get_payment(
        self, user_id: int, payment_id: int, *, connection: AsyncConnection
    ) -> Payment:
        payment = await self.payment_repo.fetch(payment_id, connection=connection)
        if payment is None or payment.user_id != user_id:
            raise PaymentNotFound(f"Payment {payment_id} not found")
        return payment

    @uow
    async def list_payments(
        self,
        user_id: int,
        page: int = 1,
        page_size: int = 20,
        *,
        connection: AsyncConnection,
    ) -> tuple[list[Payment], int]:
        """A user's payment history (newest first), paginated."""
        offset = (page - 1) * page_size
        return await self.payment_repo.list_for_user(
            user_id, connection=connection, limit=page_size, offset=offset
        )

    @uow
    async def get_events(
        self, user_id: int, payment_id: int, *, connection: AsyncConnection
    ) -> list[PaymentEvent]:
        """The audit timeline of one payment (ownership-checked)."""
        payment = await self.payment_repo.fetch(payment_id, connection=connection)
        if payment is None or payment.user_id != user_id:
            raise PaymentNotFound(f"Payment {payment_id} not found")
        return await self.event_repo.list_for_payment(payment_id, connection=connection)

    # --- refund ------------------------------------------------------------
    @uow
    async def refund(
        self, user_id: int, payment_id: int, *, connection: AsyncConnection
    ) -> Payment:
        payment = await self.payment_repo.fetch(payment_id, connection=connection)
        if payment is None or payment.user_id != user_id:
            raise PaymentNotFound(f"Payment {payment_id} not found")
        if payment.status is not PaymentStatus.CAPTURED:
            raise InvalidPaymentState(
                f"Only captured payments can be refunded (status={payment.status.value})"
            )

        assert payment.provider_ref is not None
        gateway = self._gateway_for(payment.method)
        result = await gateway.refund(payment.provider_ref, payment.amount)
        if result.status is not PaymentStatus.REFUNDED:
            raise InvalidPaymentState("Refund was not accepted by the provider")
        return await self._transition(
            payment, PaymentStatus.REFUNDED, connection, event_type="refunded"
        )

    # --- capture on return (redirect methods, incl. PayPal) ---------------
    @uow
    async def capture_pending(
        self, user_id: int, payment_id: int, *, connection: AsyncConnection
    ) -> Payment:
        """Capture a redirect payment after the buyer approves and returns.

        Idempotent: a payment already captured is returned unchanged.
        """
        payment = await self.payment_repo.fetch(payment_id, connection=connection)
        if payment is None or payment.user_id != user_id:
            raise PaymentNotFound(f"Payment {payment_id} not found")
        if payment.status is PaymentStatus.CAPTURED:
            return payment  # buyer returned twice — no-op
        if payment.status not in (PaymentStatus.REQUIRES_ACTION, PaymentStatus.AUTHORIZED):
            raise InvalidPaymentState(
                f"Payment {payment_id} cannot be captured (status={payment.status.value})"
            )

        gateway = self._gateway_for(payment.method)
        if payment.status is PaymentStatus.REQUIRES_ACTION:
            payment = await self._transition(
                payment, PaymentStatus.AUTHORIZED, connection, event_type="authorized"
            )
        return await self._capture_and_fulfil(payment, gateway, connection)

    # --- webhook (async confirmation) -------------------------------------
    @uow
    async def handle_webhook(
        self,
        payload: bytes,
        signature: str,
        *,
        connection: AsyncConnection,
    ) -> Payment | None:
        # Webhooks are delivered by the default gateway (the regional PSP); PayPal
        # uses capture-on-return, not this endpoint.
        if not self.default_gateway.verify_webhook(payload, signature):
            raise WebhookVerificationError("Invalid webhook signature")

        event = self.default_gateway.parse_webhook(json.loads(payload))
        payment = await self.payment_repo.fetch_by_provider_ref(
            event.provider_ref, connection=connection
        )
        if payment is None:
            return None  # unknown reference — ack and ignore
        if payment.status in _TERMINAL or payment.status is PaymentStatus.PENDING:
            return payment  # redelivery or out-of-order event — idempotent no-op

        if event.status is PaymentStatus.AUTHORIZED:
            payment = await self._transition(
                payment, PaymentStatus.AUTHORIZED, connection, event_type="authorized"
            )
            return await self._capture_and_fulfil(
                payment, self.default_gateway, connection
            )

        return await self._transition(
            payment,
            PaymentStatus.FAILED,
            connection,
            event_type="authorization_failed",
            failure_reason=event.failure_reason,
        )

    # --- demo helper -------------------------------------------------------
    async def simulate_async_confirmation(
        self, provider_ref: str, approve: bool
    ) -> Payment | None:
        """Stand in for the buyer finishing payment on the PSP-hosted page.

        Only valid with the mock gateway: it builds and *signs* the same webhook
        the real PSP would send, then feeds it through the normal verified
        webhook path — so the security flow is exercised, not bypassed.
        """
        if not isinstance(self.default_gateway, MockGateway):
            raise PaymentNotFound("Confirmation simulation requires the mock gateway")
        body = {
            "provider_ref": provider_ref,
            "status": "authorized" if approve else "failed",
        }
        raw = json.dumps(body).encode()
        return await self.handle_webhook(raw, self.default_gateway.sign(raw))

    # --- internals ---------------------------------------------------------
    async def _capture_and_fulfil(
        self, payment: Payment, gateway: PaymentGateway, connection: AsyncConnection
    ) -> Payment:
        """Capture authorized funds and, on success, create the backing order."""
        assert payment.id is not None and payment.provider_ref is not None
        result = await gateway.capture(payment.provider_ref, payment.amount)
        if result.status is not PaymentStatus.CAPTURED:
            return await self._transition(
                payment,
                PaymentStatus.FAILED,
                connection,
                event_type="capture_failed",
                failure_reason=result.failure_reason,
            )

        order = await self.order_repo.insert(
            Order(
                user_id=payment.user_id,
                product_id=payment.product_id,
                price=payment.amount,
                currency=payment.currency,
            ),
            connection=connection,
        )
        assert order is not None
        return await self._transition(
            payment,
            PaymentStatus.CAPTURED,
            connection,
            event_type="captured",
            order_id=order.id,
        )

    async def _transition(
        self,
        payment: Payment,
        to_status: PaymentStatus,
        connection: AsyncConnection,
        *,
        event_type: str,
        detail: str | None = None,
        **changes: object,
    ) -> Payment:
        """Persist a status change plus its audit event, atomically."""
        assert payment.id is not None
        updated = await self.payment_repo.update(
            payment.id, {"status": to_status, **changes}, connection=connection
        )
        assert updated is not None
        await self._record_event(
            payment.id, event_type, payment.status, to_status, detail, connection
        )
        return updated

    async def _record_event(
        self,
        payment_id: int,
        event_type: str,
        from_status: PaymentStatus | None,
        to_status: PaymentStatus | None,
        detail: str | None,
        connection: AsyncConnection,
    ) -> None:
        await self.event_repo.insert(
            PaymentEvent(
                payment_id=payment_id,
                event_type=event_type,
                from_status=from_status.value if from_status else None,
                to_status=to_status.value if to_status else None,
                detail=detail,
            ),
            connection=connection,
        )
