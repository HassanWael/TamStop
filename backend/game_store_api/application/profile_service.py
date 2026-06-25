from typing import Any

from sqlalchemy.ext.asyncio import AsyncConnection

from game_store_api.application.base_service import BaseService
from game_store_api.domain.entities.user import User
from game_store_api.errors.exceptions import InvalidCredentials
from game_store_api.infrastructure.repo.payment_repo import PaymentRepo
from game_store_api.infrastructure.repo.user_repo import UserRepo
from game_store_api.infrastructure.unit_of_work import uow


class ProfileService(BaseService):
    def __init__(self) -> None:
        self.user_repo = UserRepo()
        self.payment_repo = PaymentRepo()
        super().__init__()

    @uow
    async def get_profile(
        self, user_id: int, *, connection: AsyncConnection
    ) -> tuple[User, list[dict[str, Any]]]:
        """The account plus a small spend summary (counts + captured totals)."""
        user = await self.user_repo.fetch(user_id, connection=connection)
        if user is None:
            # Token referenced a user that no longer exists.
            raise InvalidCredentials("User not found")
        stats = await self.payment_repo.stats_for_user(user_id, connection=connection)
        return user, stats
