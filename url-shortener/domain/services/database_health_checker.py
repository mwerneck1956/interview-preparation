from typing import Protocol


class DatabaseHealthChecker(Protocol):
    def is_healthy(self) -> bool:
        """Check whether the database can execute a query."""
        ...
