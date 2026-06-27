from datetime import datetime
from typing import Any

from pydantic import BaseModel

from game_store_api.domain.entities.user import User


def _val(value: Any) -> str:
    """Enum member or raw string -> its string value."""
    return value.value if hasattr(value, "value") else str(value)


class ProfileStats(BaseModel):
    total_payments: int
    # status value -> number of payments (e.g. {"captured": 3, "failed": 1}).
    by_status: dict[str, int]
    # currency -> total amount captured (e.g. {"SAR": 270.0}).
    captured_total: dict[str, float]


class ProfileResponse(BaseModel):
    id: int
    username: str
    role: str
    created_at: datetime
    stats: ProfileStats

    @classmethod
    def from_data(cls, user: User, stat_rows: list[dict[str, Any]]) -> "ProfileResponse":
        assert user.id is not None and user.created_at is not None
        by_status: dict[str, int] = {}
        captured_total: dict[str, float] = {}
        total = 0
        for row in stat_rows:
            status = _val(row["status"])
            currency = _val(row["currency"])
            count = int(row["count"])
            total += count
            by_status[status] = by_status.get(status, 0) + count
            if status == "captured":
                captured_total[currency] = captured_total.get(currency, 0.0) + float(
                    row["total"]
                )
        return cls(
            id=user.id,
            username=user.username,
            role=user.role.value,
            created_at=user.created_at,
            stats=ProfileStats(
                total_payments=total,
                by_status=by_status,
                captured_total=captured_total,
            ),
        )
