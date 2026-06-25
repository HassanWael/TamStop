"""Selects the payment gateway.

Two levels of selection:
  * a **default** gateway from `PAYMENT_GATEWAY` (`mock` | `hyperpay`) handles the
    regional methods (mada, STC Pay, cards, …);
  * a tiny **router** sends specific methods to specific providers — `paypal` is
    routed to PayPal regardless of the default.

This is a minimal payment-orchestration layer: adding a provider for a method is
local to this file. Nothing in the services or routes needs to know.
"""
from functools import lru_cache

from game_store_api.domain.entities.payment import PaymentMethod
from game_store_api.infrastructure.payments.gateway import PaymentGateway
from game_store_api.infrastructure.payments.mock_gateway import MockGateway


@lru_cache(maxsize=None)
def get_default_gateway() -> PaymentGateway:
    from game_store_api.config import Config

    name = Config.PAYMENT_GATEWAY.lower()
    if name == "mock":
        return MockGateway()
    if name == "hyperpay":
        from game_store_api.infrastructure.payments.hyperpay_gateway import (
            HyperPayGateway,
        )

        return HyperPayGateway()
    raise RuntimeError(f"Unknown PAYMENT_GATEWAY: {Config.PAYMENT_GATEWAY!r}")


@lru_cache(maxsize=None)
def get_paypal_gateway() -> PaymentGateway:
    from game_store_api.infrastructure.payments.paypal_gateway import PayPalGateway

    return PayPalGateway()


def gateway_for_method(method: PaymentMethod) -> PaymentGateway:
    """Route a method to the provider that handles it."""
    if method is PaymentMethod.PAYPAL:
        return get_paypal_gateway()
    return get_default_gateway()
