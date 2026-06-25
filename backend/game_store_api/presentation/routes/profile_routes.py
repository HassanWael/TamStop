from fastapi import APIRouter
from starlette.requests import Request

from game_store_api.application.profile_service import ProfileService
from game_store_api.presentation.models.profile import ProfileResponse

profile_router = APIRouter(prefix="/api/profile", tags=["profile"])

profile_service = ProfileService()


@profile_router.get("", response_model=ProfileResponse)
async def get_profile(request: Request) -> ProfileResponse:
    """The signed-in account plus a small spend summary."""
    user, stats = await profile_service.get_profile(user_id=request.state.user_id)
    return ProfileResponse.from_data(user, stats)
