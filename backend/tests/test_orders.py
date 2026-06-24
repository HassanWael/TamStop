from __future__ import annotations


async def test_purchase_success(client, auth_headers, seed_products):
    resp = await client.post(
        "/api/orders", json={"product_id": 1}, headers=auth_headers
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["product_id"] == 1
    assert body["order_id"] >= 1
    assert body["price"] == 10.0
    assert "created_at" in body


async def test_purchase_requires_authentication(client, seed_products):
    resp = await client.post("/api/orders", json={"product_id": 1})
    assert resp.status_code == 401


async def test_purchase_unknown_product(client, auth_headers):
    resp = await client.post(
        "/api/orders", json={"product_id": 9999}, headers=auth_headers
    )
    assert resp.status_code == 404
