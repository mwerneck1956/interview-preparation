from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from domain.entities.link import Link
from domain.exceptions import DatabaseUnavailableError
from infrastructure.database.session import dispose_engine
from presentation.dependencies import CreateLinkUseCaseDep, DatabaseHealthCheckerDep
from presentation.exception_handlers import register_exception_handlers
from presentation.schema import CreateLinkRequest, ErrorResponse


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    try:
        yield
    finally:
        dispose_engine()


app = FastAPI(
    lifespan=lifespan,
    responses={
        422: {"model": ErrorResponse, "description": "Dados da requisição inválidos"},
        500: {"model": ErrorResponse, "description": "Erro interno"},
        503: {"model": ErrorResponse, "description": "Serviço indisponível"},
    },
)
register_exception_handlers(app)


@app.get("/")
async def root() -> dict[str, str]:
    return {"message": "Hello World"}


@app.get("/health")
def health(checker: DatabaseHealthCheckerDep) -> dict[str, str]:
    if not checker.is_healthy():
        raise DatabaseUnavailableError("Database health query failed")
    return {"status": "ok", "database": "up"}


@app.post("/short", status_code=201)
def short_url(link: CreateLinkRequest, use_case: CreateLinkUseCaseDep) -> Link:
    return use_case.execute(link.original_url)
