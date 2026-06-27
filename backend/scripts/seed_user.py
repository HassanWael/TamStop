from __future__ import annotations

import asyncio
import logging
import os
import sys

# Allow `python scripts/seed_user.py` to resolve the `game_store_api` package regardless of cwd.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game_store_api.config import Config  # noqa: E402
from game_store_api.domain.entities.user import Role, User  # noqa: E402
from game_store_api.infrastructure.repo.user_repo import UserRepo  # noqa: E402
from game_store_api.infrastructure.security.password import hash_password  # noqa: E402
from game_store_api.infrastructure.unit_of_work import unit_of_work  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger("seed_user")


async def _ensure_user(repo: UserRepo, username: str, password: str, role: Role) -> None:
    async with unit_of_work() as connection:
        existing = await repo.fetch_by_username(username, connection=connection)
        if existing is not None:
            # Promote/demote an existing account if its role drifted (idempotent).
            if existing.role is not role and existing.id is not None:
                await repo.update(
                    existing.id, {"role": role}, connection=connection
                )
                logger.info("updated %r role -> %s", username, role.value)
            else:
                logger.info("user %r already exists; nothing to do", username)
            return
        await repo.insert(
            User(
                username=username,
                password_hash=hash_password(password),
                role=role,
            ),
            connection=connection,
        )
        logger.info("seeded %s user %r", role.value, username)


async def seed_users() -> None:
    repo = UserRepo()
    await _ensure_user(
        repo, Config.DEFAULT_USER_USERNAME, Config.DEFAULT_USER_PASSWORD, Role.ADMIN
    )
    await _ensure_user(
        repo, Config.SEED_USER_USERNAME, Config.SEED_USER_PASSWORD, Role.USER
    )


if __name__ == "__main__":
    asyncio.run(seed_users())
