from dataclasses import dataclass
from datetime import datetime
from typing import Any

from game_store_api.domain.entities.base_entity import BaseEntity


@dataclass
class PaymentEvent(BaseEntity):
    """An immutable audit record of one transition in a payment's lifecycle.

    Together these rows form an append-only history of every payment, which is
    what reconciliation, dispute handling and finance reporting are built on.
    """

    payment_id: int
    event_type: str
    from_status: str | None
    to_status: str | None
    detail: str | None

    def __init__(
        self,
        payment_id: int,
        event_type: str,
        from_status: str | None = None,
        to_status: str | None = None,
        detail: str | None = None,
        id: int | None = None,
        created_at: datetime | None = None,
    ) -> None:
        self.payment_id = payment_id
        self.event_type = event_type
        self.from_status = from_status
        self.to_status = to_status
        self.detail = detail
        super().__init__(id, created_at)

    def to_dict(self) -> dict[str, Any]:
        return {
            "payment_id": self.payment_id,
            "event_type": self.event_type,
            "from_status": self.from_status,
            "to_status": self.to_status,
            "detail": self.detail,
        }
