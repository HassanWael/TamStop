from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncConnection

from game_store_api.infrastructure.db.connection import payments_table, users_table


class AdminStatsRepo:
    """Read-only, platform-wide aggregations for the admin dashboard."""

    async def count(self, table: Any, connection: AsyncConnection) -> int:
        stmt = select(func.count()).select_from(table)
        return int((await connection.execute(stmt)).scalar_one())

    async def user_counts_by_role(
        self, connection: AsyncConnection
    ) -> dict[str, int]:
        stmt = select(users_table.c.role, func.count()).group_by(users_table.c.role)
        rows = (await connection.execute(stmt)).fetchall()
        return {_val(role): int(n) for role, n in rows}

    async def payment_counts(
        self, column: Any, connection: AsyncConnection
    ) -> dict[str, int]:
        """Count payments grouped by a column (e.g. status or method)."""
        stmt = select(column, func.count()).group_by(column)
        rows = (await connection.execute(stmt)).fetchall()
        return {_val(key): int(n) for key, n in rows}

    async def amount_totals_by_currency(
        self, status_value: str, connection: AsyncConnection
    ) -> dict[str, float]:
        stmt = (
            select(
                payments_table.c.currency,
                func.coalesce(func.sum(payments_table.c.amount), 0),
            )
            .where(payments_table.c.status == status_value)
            .group_by(payments_table.c.currency)
        )
        rows = (await connection.execute(stmt)).fetchall()
        return {_val(currency): float(total) for currency, total in rows}

    async def recent_payments(
        self, connection: AsyncConnection, limit: int = 10
    ) -> list[dict[str, Any]]:
        stmt = (
            select(
                payments_table.c.id,
                users_table.c.username,
                payments_table.c.method,
                payments_table.c.amount,
                payments_table.c.currency,
                payments_table.c.status,
                payments_table.c.created_at,
            )
            .select_from(
                payments_table.join(
                    users_table, payments_table.c.user_id == users_table.c.id
                )
            )
            .order_by(payments_table.c.id.desc())
            .limit(limit)
        )
        rows = (await connection.execute(stmt)).fetchall()
        return [
            {
                "payment_id": r.id,
                "username": r.username,
                "method": _val(r.method),
                "amount": float(r.amount),
                "currency": _val(r.currency),
                "status": _val(r.status),
                "created_at": r.created_at,
            }
            for r in rows
        ]


def _val(value: Any) -> str:
    return value.value if hasattr(value, "value") else str(value)
