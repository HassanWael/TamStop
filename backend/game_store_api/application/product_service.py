from sqlalchemy.ext.asyncio import AsyncConnection

from game_store_api.application.base_service import BaseService
from game_store_api.domain.entities.product import Location, Product
from game_store_api.errors.exceptions import ProductNotFound
from game_store_api.infrastructure.repo.product_repo import ProductRepo
from game_store_api.infrastructure.unit_of_work import uow


class ProductService(BaseService):
    def __init__(self) -> None:
        self.product_repo = ProductRepo()
        super().__init__()

    @uow
    async def list(
        self,
        page: int = 1,
        page_size: int = 10,
        location: Location | None = None,
        *,
        connection: AsyncConnection,
    ) -> tuple[list[Product], int]:
        offset = (page - 1) * page_size
        return await self.product_repo.fetch_all(
            connection=connection, limit=page_size, offset=offset, location=location
        )

    @uow
    async def fetch(self, product_id: int, *, connection: AsyncConnection) -> Product:
        product = await self.product_repo.fetch(product_id, connection=connection)
        if product is None:
            raise ProductNotFound(f"Product {product_id} not found")
        return product
