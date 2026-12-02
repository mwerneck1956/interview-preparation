# ADR 0004: Standardize HTTP errors with global exception handlers

Status: Accepted

## Context

The API needs a consistent error response for request validation, HTTP errors,
known infrastructure failures and unexpected exceptions. Route-local try/except
blocks cannot cover dependency resolution or request/response validation.

## Decision

Register handlers in the presentation layer and return an ErrorResponse with
detail.code and detail.message. Validation errors additionally include a list
of locations, types and messages, without echoing raw input, bodies or ctx.
Document the response models in OpenAPI.

Translate SQLAlchemy errors to domain exception types in the repository adapter.
Connection/pool failures become DatabaseUnavailableError (503); other repository
failures remain LinkRepositoryError (500). Internally generated short-code
collisions are server failures, not user conflicts. Clock rollback raises an
IdGenerationUnavailableError subtype (503).

Preserve HTTP exception status codes and headers. Keep client-facing 4xx messages,
but hide 5xx details. Log server exceptions with their traceback and chained cause.
Use Exception as the last-resort handler, without catching BaseException.
Response validation failures are internal errors (500), not input errors (422).

The /health failure response also uses the standard envelope; its successful
response remains status=ok and database=up.

## Alternatives considered

- Catch Exception inside every route: duplicates policy and misses dependencies.
- Return raw exception strings: leaks internal data and creates an unstable API.
- Return 503 for every database error: misclassifies integrity/programming errors.

## Consequences

- Domain/application code does not depend on FastAPI or HTTP status codes.
- Clients can branch on stable error codes; public messages need not expose causes.
- New known failures need an exception type and an explicit handler when their
  HTTP semantics differ; unknown failures retain the generic 500 fallback.
- Generic 500 tests use TestClient(raise_server_exceptions=False), because
  Starlette re-raises unexpected exceptions after sending the error response.
