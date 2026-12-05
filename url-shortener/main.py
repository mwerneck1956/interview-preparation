from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from common.exception_handlers import register_exception_handlers
from common.schemas import ErrorResponse
from database.session import dispose_engine
from health.router import router as health_router
from shortener.router import router as shortener_router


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
app.include_router(health_router)
register_exception_handlers(app)


@app.get("/")
async def root() -> dict[str, str]:
    return {"message": "Hello World"}
