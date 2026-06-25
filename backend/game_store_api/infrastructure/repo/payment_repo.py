from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncConnection

from game_store_api.domain.entities.payment import Payment
from game_store_api.infrastructure.db.connection import payments_table
from game_store_api.infrastructure.repo.base_repo import BaseRepo


class PaymentRepo(BaseRepo[Payment]):
    def __init__(self) -> None:
        super().__init__(table=payments_table, entity=Payment)

    async def list_for_user(
        self,
        user_id: int,
        connection: AsyncConnection,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[Payment], int]:
        """One page of a user's payments, newest first, plus the total count."""
        stmt = (
            select(self.table)
            .where(self.table.c.user_id == user_id)
            .order_by(self.table.c.id.desc())
            .limit(limit)
            .offset(offset)
        )
        count_stmt = (
            select(func.count())
            .select_from(self.table)
            .where(self.table.c.user_id == user_id)
        )
        rows = (await connection.execute(stmt)).fetchall()
        total = (await connection.execute(count_stmt)).scalar_one()
        return [Payment(**row._mapping) for row in rows], total

    async def stats_for_user(
        self, user_id: int, connection: AsyncConnection
    ) -> list[dict[str, Any]]:
        """Per-(status, currency) counts and amount totals for a user — the
        aggregation a profile/finance summary is built from."""
        stmt = (
            select(
                self.table.c.status,
                self.table.c.currency,
                func.count().label("count"),
                func.coalesce(func.sum(self.table.c.amount), 0).label("total"),
            )
            .where(self.table.c.user_id == user_id)
            .group_by(self.table.c.status, self.table.c.currency)
        )
        rows = (await connection.execute(stmt)).fetchall()
        return [dict(row._mapping) for row in rows]

    async def fetch_by_idempotency_key(
        self, user_id: int, key: str, connection: AsyncConnection
    ) -> Payment | None:
        """Find a prior payment for this user+key so retries are idempotent."""
        stmt = select(self.table).where(
            self.table.c.user_id == user_id,
            self.table.c.idempotency_key == key,
        )
        result = (await connection.execute(stmt)).fetchone()
        return Payment(**result._mapping) if result is not None else None

    async def fetch_by_provider_ref(
        self, provider_ref: str, connection: AsyncConnection
    ) -> Payment | None:
        """Resolve the payment a gateway webhook refers to."""
        stmt = select(self.table).where(self.table.c.provider_ref == provider_ref)
        result = (await connection.execute(stmt)).fetchone()
        return Payment(**result._mapping) if result is not None else None
