from __future__ import annotations

import pytest_asyncio
from sqlalchemy import insert

from game_store_api.domain.entities.user import Role
from game_store_api.infrastructure.db.connection import users_table
from game_store_api.infrastructure.security.password import hash_password

SA_PRODUCT = 2


@pytest_asyncio.fixture
async def seed_admin(engine) -> None:
    """A real admin account in the DB, for end-to-end login → role tests."""
    async with engine.begin() as conn:
        await conn.execute(
            insert(users_table).values(
                username="boss",
                password_hash=hash_password("secret"),
                role=Role.ADMIN.value,
            )
        )


async def test_stats_requires_authentication(client, seed_products):
    resp = await client.get("/api/admin/stats")
    assert resp.status_code == 401


async def test_stats_forbidden_for_regular_user(client, auth_headers, seed_products):
    resp = await client.get("/api/admin/stats", headers=auth_headers)
    assert resp.status_code == 403


async def test_stats_ok_for_admin(client, admin_headers, seed_products):
    await client.post(
        "/api/payments",
        json={"product_id": SA_PRODUCT, "method": "mada"},
        headers=admin_headers,
    )
    resp = await client.get("/api/admin/stats", headers=admin_headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["users"]["total"] >= 1
    assert body["payments_total"] >= 1
    assert body["by_status"]["captured"] >= 1
    assert 0.0 <= body["success_rate"] <= 1.0
    assert body["captured_total"]["SAR"] >= 10.0
    assert isinstance(body["recent_payments"], list)
    assert body["recent_payments"][0]["username"] == "admin"


async def test_login_role_drives_access(client, seed_admin, seed_user, seed_products):
    # A real admin account logs in and reaches the dashboard.
    admin_login = await client.post(
        "/api/auth/login", json={"username": "boss", "password": "secret"}
    )
    admin_token = admin_login.json()["access_token"]
    ok = await client.get(
        "/api/admin/stats", headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert ok.status_code == 200

    # The seeded regular user (role defaults to "user") is forbidden.
    user_login = await client.post(
        "/api/auth/login", json={"username": "admin", "password": "password"}
    )
    user_token = user_login.json()["access_token"]
    forbidden = await client.get(
        "/api/admin/stats", headers={"Authorization": f"Bearer {user_token}"}
    )
    assert forbidden.status_code == 403
