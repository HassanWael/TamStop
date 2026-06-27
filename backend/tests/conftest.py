from __future__ import annotations

import os
import re
from decimal import Decimal

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import insert, text
from sqlalchemy.ext.asyncio import create_async_engine

import app as app_module
from game_store_api.config import Config
from game_store_api.domain.entities.product import Location
from game_store_api.infrastructure.db import connection
from game_store_api.infrastructure.db.connection import (
    metadata,
    products_table,
    users_table,
)
from game_store_api.infrastructure.security.jwt import create_access_token
from game_store_api.infrastructure.security.password import hash_password

_BASE_URL = Config.DATABASE_URL.rsplit("/", 1)[0]
# "db" resolves inside Docker Compose but not on the host. Default to localhost so
# host runs reach the published port; set TEST_DB_HOST=db to run inside a container
# (`docker compose exec -e TEST_DB_HOST=db backend python -m pytest`).
_TEST_DB_HOST = os.getenv("TEST_DB_HOST")
if _TEST_DB_HOST:
    _BASE_URL = re.sub(r"@[^/:]+:", f"@{_TEST_DB_HOST}:", _BASE_URL)
else:
    _BASE_URL = _BASE_URL.replace("@db:", "@localhost:")
TEST_DB_NAME = "game_store_test"
TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL", f"{_BASE_URL}/{TEST_DB_NAME}")


async def _ensure_test_database() -> None:
    """Create the test database if it doesn't exist (CREATE DATABASE needs autocommit)."""
    maintenance = create_async_engine(f"{_BASE_URL}/postgres", isolation_level="AUTOCOMMIT")
    async with maintenance.connect() as conn:
        exists = await conn.scalar(
            text("SELECT 1 FROM pg_database WHERE datname = :name"), {"name": TEST_DB_NAME}
        )
        if not exists:
            await conn.execute(text(f'CREATE DATABASE "{TEST_DB_NAME}"'))
    await maintenance.dispose()


@pytest_asyncio.fixture
async def engine():
    await _ensure_test_database()
    eng = create_async_engine(TEST_DATABASE_URL)
    async with eng.begin() as conn:
        await conn.run_sync(metadata.create_all)

    # Redirect the unit-of-work engine at the test database for the duration of the test.
    original = connection.engine
    connection.engine = eng
    yield eng
    connection.engine = original

    async with eng.begin() as conn:
        await conn.run_sync(metadata.drop_all)
    await eng.dispose()


@pytest_asyncio.fixture
async def client(engine):
    transport = ASGITransport(app=app_module.app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest_asyncio.fixture
async def seed_user(engine) -> int:
    async with engine.begin() as conn:
        result = await conn.execute(
            insert(users_table)
            .returning(users_table.c.id)
            .values(username="admin", password_hash=hash_password("password"))
        )
        return result.scalar_one()


@pytest_asyncio.fixture
async def seed_products(engine) -> None:
    async with engine.begin() as conn:
        for i in range(1, 16):
            await conn.execute(
                insert(products_table).values(
                    id=i,
                    title=f"Product {i}",
                    description="A test product",
                    price=Decimal("10.00"),
                    location=Location.JO if i % 2 == 1 else Location.SA,
                )
            )


@pytest.fixture
def auth_headers(seed_user) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(str(seed_user))}"}


@pytest.fixture
def admin_headers(seed_user) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(str(seed_user), 'admin')}"}
