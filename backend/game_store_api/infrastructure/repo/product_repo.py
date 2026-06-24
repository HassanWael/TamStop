from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncConnection

from game_store_api.domain.entities.product import Location, Product
from game_store_api.infrastructure.db.connection import products_table
from game_store_api.infrastructure.repo.base_repo import BaseRepo


class ProductRepo(BaseRepo[Product]):
    def __init__(self) -> None:
        super().__init__(table=products_table, entity=Product)

    async def fetch_all(  # type: ignore[override]
        self,
        connection: AsyncConnection,
        limit: int = 10,
        offset: int = 0,
        location: Location | None = None,
    ) -> tuple[list[Product], int]:
        """Return one page of products plus the total matching the location filter."""
        stmt = select(self.table)
        count_stmt = select(func.count()).select_from(self.table)
        if location is not None:
            stmt = stmt.where(self.table.c.location == location)
            count_stmt = count_stmt.where(self.table.c.location == location)
        stmt = stmt.order_by(self.table.c.id).limit(limit).offset(offset)

        rows = (await connection.execute(stmt)).fetchall()
        total = (await connection.execute(count_stmt)).scalar_one()
        return [Product(**row._mapping) for row in rows], total
