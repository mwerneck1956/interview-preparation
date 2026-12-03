from typing import Protocol


class DatabaseHealthChecker(Protocol):
    async def is_healthy(self) -> bool:
        """Check whether the database can execute a query."""
        ...
