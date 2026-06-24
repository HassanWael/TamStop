from fastapi import APIRouter, Query

from game_store_api.application.product_service import ProductService
from game_store_api.domain.entities.product import Location
from game_store_api.presentation.models.product import (
    ProductPageResponse,
    ProductResponse,
)

product_router = APIRouter(prefix="/api/products", tags=["products"])

product_service = ProductService()


@product_router.get("", response_model=ProductPageResponse)
async def list_products(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    location: Location | None = Query(None),
) -> ProductPageResponse:
    items, total = await product_service.list(
        page=page, page_size=page_size, location=location
    )
    return ProductPageResponse(
        items=[ProductResponse.from_entity(p) for p in items],
        page=page,
        page_size=page_size,
        total=total,
    )


@product_router.get("/{product_id}", response_model=ProductResponse)
async def get_product(product_id: int) -> ProductResponse:
    product = await product_service.fetch(product_id)
    return ProductResponse.from_entity(product)
