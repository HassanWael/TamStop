from __future__ import annotations

import asyncio
import logging
import os
import sys

# Allow `python scripts/seed_user.py` to resolve the `game_store_api` package regardless of cwd.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game_store_api.config import Config  # noqa: E402
from game_store_api.domain.entities.user import User  # noqa: E402
from game_store_api.infrastructure.repo.user_repo import UserRepo  # noqa: E402
from game_store_api.infrastructure.security.password import hash_password  # noqa: E402
from game_store_api.infrastructure.unit_of_work import unit_of_work  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger("seed_user")


async def seed_user() -> None:
    repo = UserRepo()
    async with unit_of_work() as connection:
        if await repo.fetch_by_username(Config.DEFAULT_USER_USERNAME, connection=connection):
            logger.info(
                "user %r already exists; nothing to do", Config.DEFAULT_USER_USERNAME
            )
            return
        user = User(
            username=Config.DEFAULT_USER_USERNAME,
            password_hash=hash_password(Config.DEFAULT_USER_PASSWORD),
        )
        await repo.insert(user, connection=connection)
        logger.info("seeded default user %r", Config.DEFAULT_USER_USERNAME)


if __name__ == "__main__":
    asyncio.run(seed_user())
