from sqlalchemy.ext.asyncio import AsyncConnection

from game_store_api.application.base_service import BaseService
from game_store_api.errors.exceptions import InvalidCredentials
from game_store_api.infrastructure.repo.user_repo import UserRepo
from game_store_api.infrastructure.security.jwt import create_access_token
from game_store_api.infrastructure.security.password import verify_password
from game_store_api.infrastructure.unit_of_work import uow


class AuthService(BaseService):
    def __init__(self) -> None:
        self.user_repo = UserRepo()
        super().__init__()

    @uow
    async def login(
        self, username: str, password: str, *, connection: AsyncConnection
    ) -> str:
        user = await self.user_repo.fetch_by_username(username, connection=connection)

        if user is None or not verify_password(password, user.password_hash):
            raise InvalidCredentials("Invalid username or password")
        return create_access_token(str(user.id), user.role.value)
