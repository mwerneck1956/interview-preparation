from functools import lru_cache
from typing import Annotated

from fastapi import Depends

from database.session import get_engine
from health.services import DatabaseHealthChecker, SqlAlchemyDatabaseHealthChecker


@lru_cache
def get_database_health_checker() -> DatabaseHealthChecker:
    return SqlAlchemyDatabaseHealthChecker(get_engine())


DatabaseHealthCheckerDep = Annotated[
    DatabaseHealthChecker, Depends(get_database_health_checker)
]
