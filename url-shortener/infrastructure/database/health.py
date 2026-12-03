from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncEngine


class SqlAlchemyDatabaseHealthChecker:
    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def is_healthy(self) -> bool:
        try:
            async with self._engine.connect() as connection:
                return await connection.scalar(text("SELECT 1")) == 1
        except SQLAlchemyError:
            return False
