from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from domain.exceptions import DatabaseUnavailableError
from infrastructure.database.session import dispose_engine
from presentation.dependencies import DatabaseHealthCheckerDep
from presentation.exception_handlers import register_exception_handlers
from presentation.http.routers.shortener import router as shortener_router
from presentation.schema import ErrorResponse


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    try:
        yield
    finally:
        await dispose_engine()


app = FastAPI(
    lifespan=lifespan,
    responses={
        422: {"model": ErrorResponse, "description": "Dados da requisição inválidos"},
        500: {"model": ErrorResponse, "description": "Erro interno"},
        503: {"model": ErrorResponse, "description": "Serviço indisponível"},
    },
)

app.include_router(shortener_router)
register_exception_handlers(app)


@app.get("/")
async def root() -> dict[str, str]:
    return {"message": "Hello World"}


@app.get("/health")
async def health(checker: DatabaseHealthCheckerDep) -> dict[str, str]:
    if not await checker.is_healthy():
        raise DatabaseUnavailableError("Database health query failed")
    return {"status": "ok", "database": "up"}
