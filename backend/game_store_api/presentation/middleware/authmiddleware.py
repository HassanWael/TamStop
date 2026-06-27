from typing import Awaitable, Callable

from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from game_store_api.infrastructure.security.jwt import decode_claims

# Paths reachable without a Bearer token. The payments webhook is server-to-server
# from the PSP (no user session) and is authenticated by HMAC signature instead.
OPEN_PATHS = {
    "/api/auth/login",
    "/api/payments/webhook",
    "/health",
    "/docs",
    "/redoc",
    "/openapi.json",
}


def _unauthorized() -> JSONResponse:
    return JSONResponse(
        {"detail": "Invalid authentication credentials"},
        status_code=401,
        headers={"WWW-Authenticate": "Bearer"},
    )


class AuthMiddleware(BaseHTTPMiddleware):
    """Validate the JWT and stash the user id on request.state for protected routes."""

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        if request.method == "OPTIONS" or request.url.path in OPEN_PATHS:
            return await call_next(request)

        authorization = request.headers.get("Authorization")
        if not authorization or not authorization.startswith("Bearer "):
            return _unauthorized()

        claims = decode_claims(authorization.split("Bearer ")[-1])
        if claims is None or claims.get("sub") is None:
            return _unauthorized()
        try:
            request.state.user_id = int(claims["sub"])
        except (ValueError, TypeError):
            return _unauthorized()
        # Role drives authorization for admin-only routes; defaults to "user".
        request.state.role = claims.get("role", "user")

        return await call_next(request)
