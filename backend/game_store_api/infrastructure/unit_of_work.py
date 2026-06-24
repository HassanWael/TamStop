from contextlib import asynccontextmanager
from functools import wraps
from typing import Any, AsyncIterator, Awaitable, Callable

from sqlalchemy.ext.asyncio import AsyncConnection

from game_store_api.infrastructure.db import connection


@asynccontextmanager
async def unit_of_work() -> AsyncIterator[AsyncConnection]:
    """One transaction per call: commit on success, roll back on error."""
    conn: AsyncConnection = await connection.engine.connect()
    transaction = await conn.begin()
    try:
        yield conn
        await transaction.commit()
    except Exception:
        await transaction.rollback()
        raise
    finally:
        await conn.close()


def uow(func: Callable[..., Awaitable[Any]]) -> Callable[..., Awaitable[Any]]:
    """Inject a transactional `connection` into the decorated service method."""

    @wraps(func)
    async def wrapper(*args: Any, **kwargs: Any) -> Any:
        async with unit_of_work() as conn:
            return await func(*args, connection=conn, **kwargs)

    return wrapper
