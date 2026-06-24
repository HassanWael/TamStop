from __future__ import annotations


async def test_login_success(client, seed_user):
    resp = await client.post(
        "/api/auth/login", json={"username": "admin", "password": "password"}
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]


async def test_login_wrong_password(client, seed_user):
    resp = await client.post(
        "/api/auth/login", json={"username": "admin", "password": "wrong"}
    )
    assert resp.status_code == 401


async def test_login_unknown_user(client):
    resp = await client.post(
        "/api/auth/login", json={"username": "ghost", "password": "x"}
    )
    assert resp.status_code == 401


async def test_products_require_authentication(client):
    resp = await client.get("/api/products")
    assert resp.status_code == 401
