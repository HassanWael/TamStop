from typing import Any, Generic, Type, TypeVar

from sqlalchemy import Table, insert, select, update
from sqlalchemy.ext.asyncio import AsyncConnection

from game_store_api.domain.entities.base_entity import BaseEntity

E = TypeVar("E", bound=BaseEntity)


class BaseRepo(Generic[E]):
    """Generic SQLAlchemy Core repository mapping table rows to/from domain entities."""

    def __init__(self, table: Table, entity: Type[E]) -> None:
        self.table = table
        self.entity = entity

    async def insert(self, entity: E, connection: AsyncConnection) -> E | None:
        stmt = (
            insert(self.table).returning(*self.table.columns).values(**entity.to_dict())
        )
        result = (await connection.execute(stmt)).fetchone()
        return self.entity(**result._mapping) if result is not None else None

    async def fetch(self, entity_id: int, connection: AsyncConnection) -> E | None:
        stmt = select(self.table).where(self.table.c.id == entity_id)
        result = (await connection.execute(stmt)).fetchone()
        return self.entity(**result._mapping) if result is not None else None

    async def fetch_all(
        self, connection: AsyncConnection, limit: int = 10, offset: int = 0
    ) -> list[E]:
        stmt = select(self.table).order_by(self.table.c.id).limit(limit).offset(offset)
        rows = (await connection.execute(stmt)).fetchall()
        return [self.entity(**row._mapping) for row in rows]

    async def update(
        self, entity_id: int, values: dict[str, Any], connection: AsyncConnection
    ) -> E | None:
        stmt = (
            update(self.table)
            .returning(*self.table.columns)
            .where(self.table.c.id == entity_id)
            .values(**values)
        )
        result = (await connection.execute(stmt)).fetchone()
        return self.entity(**result._mapping) if result is not None else None
