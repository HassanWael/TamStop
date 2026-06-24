from datetime import datetime

from pydantic import BaseModel

from game_store_api.domain.entities.order import Order


class CreateOrderRequest(BaseModel):
    product_id: int


class OrderResponse(BaseModel):
    order_id: int
    product_id: int
    price: float
    created_at: datetime

    @classmethod
    def from_entity(cls, order: Order) -> "OrderResponse":
        # Persisted orders always have id and created_at populated.
        assert order.id is not None and order.created_at is not None
        return cls(
            order_id=order.id,
            product_id=order.product_id,
            price=float(order.price),
            created_at=order.created_at,
        )
