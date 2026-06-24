from dataclasses import dataclass
from datetime import datetime
from typing import Any

from game_store_api.domain.entities.base_entity import BaseEntity


@dataclass
class User(BaseEntity):
    username: str
    password_hash: str

    def __init__(
        self,
        username: str,
        password_hash: str,
        id: int | None = None,
        created_at: datetime | None = None,
    ) -> None:
        self.username = username
        self.password_hash = password_hash
        super().__init__(id, created_at)

    def to_dict(self) -> dict[str, Any]:
        return {"username": self.username, "password_hash": self.password_hash}
