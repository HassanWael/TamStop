from sqlalchemy.ext.asyncio import AsyncConnection

from game_store_api.application.base_service import BaseService
from game_store_api.domain.entities.order import Order
from game_store_api.errors.exceptions import ProductNotFound
from game_store_api.infrastructure.repo.order_repo import OrderRepo
from game_store_api.infrastructure.repo.product_repo import ProductRepo
from game_store_api.infrastructure.unit_of_work import uow


class OrderService(BaseService):
    def __init__(self) -> None:
        self.product_repo = ProductRepo()
        self.order_repo = OrderRepo()
        super().__init__()

    @uow
    async def purchase(
        self, user_id: int, product_id: int, *, connection: AsyncConnection
    ) -> Order:
        product = await self.product_repo.fetch(product_id, connection=connection)
        if product is None:
            raise ProductNotFound(f"Product {product_id} not found")

        order = Order(user_id=user_id, product_id=product_id, price=product.price)
        created = await self.order_repo.insert(order, connection=connection)
        assert created is not None
        return created
