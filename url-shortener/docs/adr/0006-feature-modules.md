# ADR 0006: Organize the application by feature modules

Status: Accepted

## Context

The shortener is a small study project. Splitting every operation across domain,
application, infrastructure and presentation directories requires navigating many
files to follow a single request. The application needs a simpler organization
while retaining its asynchronous persistence and existing HTTP behavior.

## Decision

Organize features in top-level packages:

- `shortener`: router, schemas, ORM models, services, repository, dependencies,
  in-memory repository, Base62 encoding and Snowflake ID generation.
- `health`: router, health checker and dependencies.
- `database`: connection configuration, async session factory and declarative base.
- `common`: exceptions, HTTP error schemas and exception handlers.

Replace the separate create-link and lookup use cases with `ShortenerService`.
Replace URL and short-code value objects with ordinary strings. Keep URL
validation in Pydantic schemas and validate service input before consuming an ID.
Preserve input URLs exactly rather than normalizing them.

Keep a small repository Protocol next to its PostgreSQL implementation so services
can receive an in-memory repository or a mock. Keep driver calls and error
translation in repositories. This provides testable boundaries without separate
DDD layers, abstract base classes or compatibility facades.

Preserve all route paths, HTTP status codes, response fields, error codes,
Snowflake/Base62 behavior and async resource management. Keep the `links` table,
constraints and Alembic migration history unchanged. Alembic loads feature models
into the shared Base metadata, so existing databases need no schema migration.

## Alternatives considered

- Move the existing layers below `shortener`: keeps the same navigation overhead
  and does not simplify the abstractions.
- Put the whole application in one file: initially short, but mixes HTTP,
  persistence, ID generation and shared error handling.
- Call SQLAlchemy directly from services: removes the injectable persistence
  boundary and makes isolated tests depend on database details.

## Consequences

- A feature's behavior can be followed within its module.
- `main.py` only assembles routers, global handlers, lifespan and the root route.
- Internal Python import paths and service APIs change; HTTP clients and stored
  links retain the same behavior.
- ADRs 0004 and 0005 remain historical records; their old layer paths are replaced
  by the organization described here, while their error and async policies remain.
