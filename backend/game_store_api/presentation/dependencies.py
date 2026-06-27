from starlette.requests import Request

from game_store_api.domain.entities.user import Role
from game_store_api.errors.exceptions import NotAuthorized


def require_admin(request: Request) -> None:
    """FastAPI dependency: allow only admins (role set by AuthMiddleware)."""
    if getattr(request.state, "role", None) != Role.ADMIN.value:
        raise NotAuthorized("Admin role required")
