from typing import Any

from sqlalchemy.ext.asyncio import AsyncConnection

from game_store_api.application.base_service import BaseService
from game_store_api.domain.entities.payment import PaymentStatus
from game_store_api.infrastructure.db.connection import (
    orders_table,
    payments_table,
    products_table,
)
from game_store_api.infrastructure.repo.admin_repo import AdminStatsRepo
from game_store_api.infrastructure.unit_of_work import uow


class AdminService(BaseService):
    def __init__(self) -> None:
        self.repo = AdminStatsRepo()
        super().__init__()

    @uow
    async def get_stats(self, *, connection: AsyncConnection) -> dict[str, Any]:
        repo = self.repo
        roles = await repo.user_counts_by_role(connection)
        by_status = await repo.payment_counts(payments_table.c.status, connection)
        by_method = await repo.payment_counts(payments_table.c.method, connection)

        captured = by_status.get(PaymentStatus.CAPTURED.value, 0)
        failed = by_status.get(PaymentStatus.FAILED.value, 0)
        decided = captured + failed
        success_rate = round(captured / decided, 4) if decided else 0.0

        return {
            "users": {
                "total": sum(roles.values()),
                "admins": roles.get("admin", 0),
                "regular": roles.get("user", 0),
            },
            "products": await repo.count(products_table, connection),
            "orders": await repo.count(orders_table, connection),
            "payments_total": await repo.count(payments_table, connection),
            "by_status": by_status,
            "by_method": by_method,
            "success_rate": success_rate,
            "captured_total": await repo.amount_totals_by_currency(
                PaymentStatus.CAPTURED.value, connection
            ),
            "refunded_total": await repo.amount_totals_by_currency(
                PaymentStatus.REFUNDED.value, connection
            ),
            "recent_payments": await repo.recent_payments(connection, limit=10),
        }
