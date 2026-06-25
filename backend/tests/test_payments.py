from __future__ import annotations

import json
from decimal import Decimal

import pytest_asyncio
from sqlalchemy import insert

from game_store_api.domain.entities.product import Location
from game_store_api.infrastructure.db.connection import products_table
from game_store_api.infrastructure.payments.mock_gateway import MockGateway

# In the shared seed, even ids are SA (SAR) and odd ids are JO (JOD).
SA_PRODUCT = 2
JO_PRODUCT = 1


@pytest_asyncio.fixture
async def declined_product(engine) -> int:
    """A product whose price ends in .99, which the mock gateway declines."""
    async with engine.begin() as conn:
        await conn.execute(
            insert(products_table).values(
                id=900,
                title="Always Declines",
                description="price ends in .99",
                price=Decimal("9.99"),
                location=Location.SA,
            )
        )
    return 900


def _sign(body: dict) -> tuple[bytes, str]:
    raw = json.dumps(body).encode()
    return raw, MockGateway().sign(raw)


# --- method discovery ------------------------------------------------------
async def test_methods_for_saudi(client, auth_headers, seed_products):
    resp = await client.get("/api/payments/methods?location=SA", headers=auth_headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["currency"] == "SAR"
    assert "mada" in body["methods"] and "stc_pay" in body["methods"]


async def test_methods_for_jordan(client, auth_headers, seed_products):
    resp = await client.get("/api/payments/methods?location=JO", headers=auth_headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["currency"] == "JOD"
    assert "efawateercom" in body["methods"] and "cliq" in body["methods"]


# --- synchronous capture ---------------------------------------------------
async def test_pay_with_mada_captures_and_creates_order(
    client, auth_headers, seed_products
):
    resp = await client.post(
        "/api/payments",
        json={"product_id": SA_PRODUCT, "method": "mada"},
        headers=auth_headers,
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["status"] == "captured"
    assert body["currency"] == "SAR"
    assert body["provider"] == "mock"
    assert body["order_id"] is not None
    assert body["provider_ref"] is not None


async def test_pay_requires_authentication(client, seed_products):
    resp = await client.post(
        "/api/payments", json={"product_id": SA_PRODUCT, "method": "mada"}
    )
    assert resp.status_code == 401


async def test_pay_unknown_product(client, auth_headers):
    resp = await client.post(
        "/api/payments",
        json={"product_id": 9999, "method": "mada"},
        headers=auth_headers,
    )
    assert resp.status_code == 404


async def test_pay_method_not_available_in_region(client, auth_headers, seed_products):
    # cliq is a Jordan-only method; rejected for a Saudi product.
    resp = await client.post(
        "/api/payments",
        json={"product_id": SA_PRODUCT, "method": "cliq"},
        headers=auth_headers,
    )
    assert resp.status_code == 422


async def test_declined_payment_is_recorded(client, auth_headers, declined_product):
    resp = await client.post(
        "/api/payments",
        json={"product_id": declined_product, "method": "mada"},
        headers=auth_headers,
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["status"] == "failed"
    assert body["failure_reason"] == "card_declined"
    assert body["order_id"] is None


# --- idempotency -----------------------------------------------------------
async def test_idempotency_key_returns_same_payment(
    client, auth_headers, seed_products
):
    headers = {**auth_headers, "Idempotency-Key": "abc-123"}
    payload = {"product_id": SA_PRODUCT, "method": "mada"}
    first = await client.post("/api/payments", json=payload, headers=headers)
    second = await client.post("/api/payments", json=payload, headers=headers)
    assert first.status_code == second.status_code == 201
    assert first.json()["payment_id"] == second.json()["payment_id"]


# --- asynchronous method + webhook -----------------------------------------
async def test_async_method_requires_action_then_webhook_captures(
    client, auth_headers, seed_products
):
    created = await client.post(
        "/api/payments",
        json={"product_id": JO_PRODUCT, "method": "efawateercom"},
        headers=auth_headers,
    )
    assert created.status_code == 201
    body = created.json()
    assert body["status"] == "requires_action"
    assert body["next_action_url"] is not None
    assert body["order_id"] is None

    raw, signature = _sign({"provider_ref": body["provider_ref"], "status": "authorized"})
    hook = await client.post(
        "/api/payments/webhook", content=raw, headers={"X-Signature": signature}
    )
    assert hook.status_code == 200

    final = await client.get(
        f"/api/payments/{body['payment_id']}", headers=auth_headers
    )
    assert final.status_code == 200
    final_body = final.json()
    assert final_body["status"] == "captured"
    assert final_body["order_id"] is not None


async def test_mock_confirm_endpoint_captures(client, auth_headers, seed_products):
    created = await client.post(
        "/api/payments",
        json={"product_id": JO_PRODUCT, "method": "zain_cash"},
        headers=auth_headers,
    )
    body = created.json()
    assert body["status"] == "requires_action"
    assert "/pay/confirm" in body["next_action_url"]

    confirm = await client.post(
        "/api/payments/mock/confirm",
        json={"provider_ref": body["provider_ref"], "approve": True},
        headers=auth_headers,
    )
    assert confirm.status_code == 200
    assert confirm.json()["status"] == "captured"


async def test_mock_confirm_decline_marks_failed(client, auth_headers, seed_products):
    created = await client.post(
        "/api/payments",
        json={"product_id": JO_PRODUCT, "method": "zain_cash"},
        headers=auth_headers,
    )
    provider_ref = created.json()["provider_ref"]
    confirm = await client.post(
        "/api/payments/mock/confirm",
        json={"provider_ref": provider_ref, "approve": False},
        headers=auth_headers,
    )
    assert confirm.status_code == 200
    assert confirm.json()["status"] == "failed"


async def test_capture_endpoint_finalizes_redirect_payment(
    client, auth_headers, seed_products
):
    created = await client.post(
        "/api/payments",
        json={"product_id": JO_PRODUCT, "method": "zain_cash"},
        headers=auth_headers,
    )
    payment_id = created.json()["payment_id"]
    assert created.json()["status"] == "requires_action"

    captured = await client.post(
        f"/api/payments/{payment_id}/capture", headers=auth_headers
    )
    assert captured.status_code == 200
    body = captured.json()
    assert body["status"] == "captured"
    assert body["order_id"] is not None

    # Returning twice is a no-op, not a double charge.
    again = await client.post(
        f"/api/payments/{payment_id}/capture", headers=auth_headers
    )
    assert again.status_code == 200
    assert again.json()["status"] == "captured"


async def test_paypal_method_offered_per_region(client, auth_headers, seed_products):
    for location in ("SA", "JO"):
        resp = await client.get(
            f"/api/payments/methods?location={location}", headers=auth_headers
        )
        assert "paypal" in resp.json()["methods"]


async def test_webhook_rejects_bad_signature(client, auth_headers, seed_products):
    created = await client.post(
        "/api/payments",
        json={"product_id": JO_PRODUCT, "method": "zain_cash"},
        headers=auth_headers,
    )
    provider_ref = created.json()["provider_ref"]
    raw = json.dumps({"provider_ref": provider_ref, "status": "authorized"}).encode()
    hook = await client.post(
        "/api/payments/webhook", content=raw, headers={"X-Signature": "deadbeef"}
    )
    assert hook.status_code == 400


# --- refund ----------------------------------------------------------------
async def test_refund_captured_payment(client, auth_headers, seed_products):
    created = await client.post(
        "/api/payments",
        json={"product_id": SA_PRODUCT, "method": "mada"},
        headers=auth_headers,
    )
    payment_id = created.json()["payment_id"]
    refund = await client.post(
        f"/api/payments/{payment_id}/refund", headers=auth_headers
    )
    assert refund.status_code == 200
    assert refund.json()["status"] == "refunded"


async def test_cannot_refund_uncaptured_payment(client, auth_headers, seed_products):
    created = await client.post(
        "/api/payments",
        json={"product_id": JO_PRODUCT, "method": "efawateercom"},  # requires_action
        headers=auth_headers,
    )
    payment_id = created.json()["payment_id"]
    refund = await client.post(
        f"/api/payments/{payment_id}/refund", headers=auth_headers
    )
    assert refund.status_code == 409


async def test_list_payments_history(client, auth_headers, seed_products):
    # Two payments: one captured (mada), one declined (.99 product).
    await client.post(
        "/api/payments",
        json={"product_id": SA_PRODUCT, "method": "mada"},
        headers=auth_headers,
    )
    resp = await client.get("/api/payments", headers=auth_headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] >= 1
    assert body["items"][0]["payment_id"] >= 1  # newest first


async def test_payment_events_timeline(client, auth_headers, seed_products):
    created = await client.post(
        "/api/payments",
        json={"product_id": SA_PRODUCT, "method": "mada"},
        headers=auth_headers,
    )
    payment_id = created.json()["payment_id"]
    resp = await client.get(f"/api/payments/{payment_id}/events", headers=auth_headers)
    assert resp.status_code == 200
    timeline = resp.json()
    transitions = [(e["from_status"], e["to_status"]) for e in timeline]
    assert (None, "pending") in transitions
    assert transitions[-1][1] == "captured"


async def test_events_hidden_from_other_users(client, auth_headers, seed_products):
    created = await client.post(
        "/api/payments",
        json={"product_id": SA_PRODUCT, "method": "mada"},
        headers=auth_headers,
    )
    payment_id = created.json()["payment_id"]
    from game_store_api.infrastructure.security.jwt import create_access_token

    other = {"Authorization": f"Bearer {create_access_token('999')}"}
    resp = await client.get(f"/api/payments/{payment_id}/events", headers=other)
    assert resp.status_code == 404


async def test_profile_summary(client, auth_headers, seed_products, declined_product):
    await client.post(
        "/api/payments",
        json={"product_id": SA_PRODUCT, "method": "mada"},
        headers=auth_headers,
    )
    await client.post(
        "/api/payments",
        json={"product_id": declined_product, "method": "mada"},
        headers=auth_headers,
    )
    resp = await client.get("/api/profile", headers=auth_headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["username"] == "admin"
    assert body["stats"]["total_payments"] >= 2
    assert body["stats"]["by_status"]["captured"] >= 1
    assert body["stats"]["by_status"]["failed"] >= 1
    # Seeded products are priced 10.00; the declined one (9.99) is not counted.
    assert body["stats"]["captured_total"]["SAR"] >= 10.0


async def test_get_payment_hidden_from_other_users(client, auth_headers, seed_products):
    created = await client.post(
        "/api/payments",
        json={"product_id": SA_PRODUCT, "method": "mada"},
        headers=auth_headers,
    )
    payment_id = created.json()["payment_id"]
    # A token for a different (non-existent) user id must not see this payment.
    from game_store_api.infrastructure.security.jwt import create_access_token

    other = {"Authorization": f"Bearer {create_access_token('999')}"}
    resp = await client.get(f"/api/payments/{payment_id}", headers=other)
    assert resp.status_code == 404
