from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Any

from game_store_api.domain.entities.base_entity import BaseEntity


class Location(str, Enum):
    JO = "JO"
    SA = "SA"


@dataclass
class Product(BaseEntity):
    title: str
    description: str
    price: Decimal
    location: Location

    def __init__(
        self,
        title: str,
        description: str,
        price: Decimal,
        location: Location,
        id: int | None = None,
        created_at: datetime | None = None,
    ) -> None:
        self.title = title
        self.description = description
        self.price = price
        self.location = location
        super().__init__(id, created_at)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "price": self.price,
            "location": self.location,
        }
