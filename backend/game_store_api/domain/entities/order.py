from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Any

from game_store_api.domain.entities.base_entity import BaseEntity
from game_store_api.domain.entities.payment import Currency


@dataclass
class Order(BaseEntity):
    user_id: int
    product_id: int
    price: Decimal
    currency: Currency | None

    def __init__(
        self,
        user_id: int,
        product_id: int,
        price: Decimal,
        currency: Currency | None = None,
        id: int | None = None,
        created_at: datetime | None = None,
    ) -> None:
        self.user_id = user_id
        self.product_id = product_id
        self.price = price
        self.currency = currency
        super().__init__(id, created_at)

    def to_dict(self) -> dict[str, Any]:
        return {
            "user_id": self.user_id,
            "product_id": self.product_id,
            "price": self.price,
            "currency": self.currency,
        }
