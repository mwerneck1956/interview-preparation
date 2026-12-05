# ADR 0005: Use asynchronous database access

Status: Accepted

## Context

Async FastAPI routes currently call synchronous SQLAlchemy operations. Database
queries and health checks block the event loop while waiting for PostgreSQL.
The Snowflake generator can also block when its sequence is exhausted.

## Decision

Use SQLAlchemy AsyncEngine, async_sessionmaker and AsyncSession with psycopg 3's
async dialect. Keep the existing PostgreSQL URLs and enable SQLAlchemy's asyncio
extra. Await repository operations through the domain interfaces, application
use cases and routes. Give every operation its own session/transaction; never
share an AsyncSession between concurrent tasks. Await engine disposal at shutdown.

Keep the thread-safe Snowflake interface synchronous and call it with
asyncio.to_thread from the create-link use case, so its lock and clock waits do
not block the event loop. Pure validation, encoding and object factories remain
synchronous. The in-memory adapter exposes the same asynchronous repository API.

Run Alembic with an async engine and adapt its synchronous migration callbacks
through AsyncConnection.run_sync. Existing migration files and schemas stay the
same. Use isolated async tests and an async HTTP client when tests also access
the database, keeping pooled connections on the same event loop.

## Alternatives considered

- Keep synchronous repositories and use sync routes: valid, but each database
  wait occupies a worker thread.
- Offload every database operation to threads: avoids blocking the event loop,
  but retains the synchronous connection/session stack.
- Switch to asyncpg: unnecessary because the current psycopg driver supports
  asynchronous SQLAlchemy engines.

## Consequences

- Repository methods and use cases must be awaited by every caller, including
  tests and standalone scripts.
- Transaction rollback and infrastructure error translation are preserved.
- Async improves concurrency during I/O waits; it does not make SQL queries
  inherently faster or remove database and pool limits.
- The redirect route awaits URL lookup, extracts the URL string from the value
  object and returns 404 for unknown short codes. Existing route paths are retained.
