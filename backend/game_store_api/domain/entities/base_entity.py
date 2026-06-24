from dataclasses import dataclass
from datetime import datetime
from typing import Any


@dataclass
class BaseEntity:
    id: int | None
    created_at: datetime | None

    def to_dict(self) -> dict[str, Any]:
        return {}
