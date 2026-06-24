from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncConnection

from game_store_api.domain.entities.user import User
from game_store_api.infrastructure.db.connection import users_table
from game_store_api.infrastructure.repo.base_repo import BaseRepo


class UserRepo(BaseRepo[User]):
    def __init__(self) -> None:
        super().__init__(table=users_table, entity=User)

    async def fetch_by_username(
        self, username: str, connection: AsyncConnection
    ) -> User | None:
        stmt = select(self.table).where(self.table.c.username == username)
        result = (await connection.execute(stmt)).fetchone()
        return User(**result._mapping) if result is not None else None
