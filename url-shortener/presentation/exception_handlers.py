from http import HTTPStatus
import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from domain.exceptions import (
    DatabaseUnavailableError,
    IdGenerationUnavailableError,
    LinkRepositoryError,
)
from presentation.schema import ErrorDetail, ErrorResponse, ValidationIssue


logger = logging.getLogger(__name__)


def error_response(
    status_code: int,
    code: str,
    message: str,
    *,
    details: list[ValidationIssue] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    payload = ErrorResponse(
        detail=ErrorDetail(code=code, message=message, details=details)
    )
    return JSONResponse(
        status_code=status_code,
        content=payload.model_dump(mode="json", exclude_none=True),
        headers=headers,
    )


def _log_error(request: Request, error: Exception) -> None:
    logger.error(
        "Request failed: %s %s",
        request.method,
        request.url.path,
        exc_info=(type(error), error, error.__traceback__),
    )


async def handle_validation_error(
    request: Request, error: RequestValidationError
) -> JSONResponse:
    # Do not serialize input, ctx or the complete request body.
    issues = [
        ValidationIssue(
            location=list(issue["loc"]),
            code=issue["type"],
            message=issue["msg"],
        )
        for issue in error.errors()
    ]
    return error_response(
        422, "VALIDATION_ERROR", "Dados da requisição inválidos.", details=issues
    )


async def handle_http_error(request: Request, error: HTTPException) -> JSONResponse:
    code = f"HTTP_{error.status_code}"
    try:
        message = HTTPStatus(error.status_code).phrase
    except ValueError:
        message = "Não foi possível concluir a requisição."

    if error.status_code >= 500:
        _log_error(request, error)
        message = "Não foi possível concluir a requisição."
    elif isinstance(error.detail, str):
        message = error.detail
    elif isinstance(error.detail, dict):
        # Accept explicit public codes/messages while discarding arbitrary data.
        if isinstance(error.detail.get("code"), str):
            code = error.detail["code"]
        if isinstance(error.detail.get("message"), str):
            message = error.detail["message"]

    return error_response(error.status_code, code, message, headers=error.headers)


async def handle_database_unavailable(
    request: Request, error: DatabaseUnavailableError
) -> JSONResponse:
    _log_error(request, error)
    return error_response(
        503, "DATABASE_UNAVAILABLE", "Banco de dados temporariamente indisponível."
    )


async def handle_id_generation_unavailable(
    request: Request, error: IdGenerationUnavailableError
) -> JSONResponse:
    _log_error(request, error)
    return error_response(
        503,
        "ID_GENERATION_UNAVAILABLE",
        "Não foi possível gerar o código. Tente novamente.",
    )


async def handle_repository_error(
    request: Request, error: LinkRepositoryError
) -> JSONResponse:
    _log_error(request, error)
    return error_response(
        500, "STORAGE_ERROR", "Não foi possível concluir a operação de armazenamento."
    )


async def handle_unexpected_error(request: Request, error: Exception) -> JSONResponse:
    _log_error(request, error)
    return error_response(500, "INTERNAL_ERROR", "Ocorreu um erro interno.")


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(RequestValidationError, handle_validation_error)
    app.add_exception_handler(HTTPException, handle_http_error)
    app.add_exception_handler(DatabaseUnavailableError, handle_database_unavailable)
    app.add_exception_handler(
        IdGenerationUnavailableError, handle_id_generation_unavailable
    )
    app.add_exception_handler(LinkRepositoryError, handle_repository_error)
    app.add_exception_handler(Exception, handle_unexpected_error)
