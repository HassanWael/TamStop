from fastapi import APIRouter, Depends

from game_store_api.application.admin_service import AdminService
from game_store_api.presentation.dependencies import require_admin
from game_store_api.presentation.models.admin import AdminStatsResponse

admin_router = APIRouter(
    prefix="/api/admin", tags=["admin"], dependencies=[Depends(require_admin)]
)

admin_service = AdminService()


@admin_router.get("/stats", response_model=AdminStatsResponse)
async def admin_stats() -> AdminStatsResponse:
    """Platform-wide statistics for the admin dashboard. Admins only."""
    return AdminStatsResponse(**await admin_service.get_stats())
