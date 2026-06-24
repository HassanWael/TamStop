from fastapi import APIRouter

from game_store_api.application.auth_service import AuthService
from game_store_api.presentation.models.auth import LoginRequest, TokenResponse

auth_router = APIRouter(prefix="/api/auth", tags=["auth"])

auth_service = AuthService()


@auth_router.post("/login", response_model=TokenResponse)
async def login(body: LoginRequest) -> TokenResponse:
    token = await auth_service.login(body.username, body.password)
    return TokenResponse(access_token=token)
