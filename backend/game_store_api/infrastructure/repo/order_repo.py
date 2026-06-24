from game_store_api.domain.entities.order import Order
from game_store_api.infrastructure.db.connection import orders_table
from game_store_api.infrastructure.repo.base_repo import BaseRepo


class OrderRepo(BaseRepo[Order]):
    def __init__(self) -> None:
        super().__init__(table=orders_table, entity=Order)
