import logging
import time
from typing import Any

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.utils import get_openapi

from game_store_api.config import Config
from game_store_api.errors.exceptionhandlers import register_exception_handlers
from game_store_api.presentation.middleware.authmiddleware import AuthMiddleware
from game_store_api.presentation.routes.admin_routes import admin_router
from game_store_api.presentation.routes.auth_routes import auth_router
from game_store_api.presentation.routes.payment_routes import payment_router
from game_store_api.presentation.routes.product_routes import product_router
from game_store_api.presentation.routes.profile_routes import profile_router

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s"
)

app = FastAPI(title="Tamatem Game Store API", version="1.0.0")


@app.middleware("http")
async def add_process_time_header(request: Request, call_next: Any) -> Any:
    start = time.perf_counter()
    response = await call_next(request)
    response.headers["X-Process-Time"] = str(time.perf_counter() - start)
    return response


app.include_router(auth_router)
app.include_router(product_router)
app.include_router(payment_router)
app.include_router(profile_router)
app.include_router(admin_router)

# AuthMiddleware is added first so CORS (added last, therefore outermost) can answer
# preflight requests before authentication runs.
app.add_middleware(AuthMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=Config.cors_origins_list(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_exception_handlers(app)


@app.get("/health", tags=["health"])
async def health() -> dict[str, str]:
    return {"status": "ok"}


def custom_openapi() -> Any:
    """Add a Bearer security scheme so /docs shows an Authorize button."""
    if app.openapi_schema:
        return app.openapi_schema
    schema = get_openapi(
        title=app.title,
        version=app.version,
        description="Tamatem Game Store API — JWT Bearer authentication.",
        routes=app.routes,
    )
    schema["components"]["securitySchemes"] = {
        "BearerAuth": {"type": "http", "scheme": "bearer", "bearerFormat": "JWT"}
    }
    for path in schema["paths"].values():
        for method in path.values():
            method["security"] = [{"BearerAuth": []}]
    app.openapi_schema = schema
    return schema


app.openapi = custom_openapi  # type: ignore[method-assign]
