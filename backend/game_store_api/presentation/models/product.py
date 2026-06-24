from datetime import datetime

from pydantic import BaseModel

from game_store_api.domain.entities.product import Location, Product


class ProductResponse(BaseModel):
    id: int
    title: str
    description: str
    price: float
    location: Location
    created_at: datetime

    @classmethod
    def from_entity(cls, product: Product) -> "ProductResponse":
        # Persisted products always have id and created_at populated.
        assert product.id is not None and product.created_at is not None
        return cls(
            id=product.id,
            title=product.title,
            description=product.description,
            price=float(product.price),
            location=product.location,
            created_at=product.created_at,
        )


class ProductPageResponse(BaseModel):
    items: list[ProductResponse]
    page: int
    page_size: int
    total: int
