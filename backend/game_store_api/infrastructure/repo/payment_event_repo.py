from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncConnection

from game_store_api.domain.entities.payment_event import PaymentEvent
from game_store_api.infrastructure.db.connection import payment_events_table
from game_store_api.infrastructure.repo.base_repo import BaseRepo


class PaymentEventRepo(BaseRepo[PaymentEvent]):
    def __init__(self) -> None:
        super().__init__(table=payment_events_table, entity=PaymentEvent)

    async def list_for_payment(
        self, payment_id: int, connection: AsyncConnection
    ) -> list[PaymentEvent]:
        stmt = (
            select(self.table)
            .where(self.table.c.payment_id == payment_id)
            .order_by(self.table.c.id)
        )
        rows = (await connection.execute(stmt)).fetchall()
        return [PaymentEvent(**row._mapping) for row in rows]
