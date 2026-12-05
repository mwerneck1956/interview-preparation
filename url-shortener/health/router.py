from fastapi import APIRouter

from common.exceptions import DatabaseUnavailableError
from health.dependencies import DatabaseHealthCheckerDep

router = APIRouter()


@router.get("/health")
async def health(checker: DatabaseHealthCheckerDep) -> dict[str, str]:
    if not await checker.is_healthy():
        raise DatabaseUnavailableError("Database health query failed")
    return {"status": "ok", "database": "up"}
