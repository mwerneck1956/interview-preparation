import asyncio
import os
import unittest
from pathlib import Path
from uuid import uuid4

from alembic import command
from alembic.config import Config
from httpx import ASGITransport, AsyncClient
from sqlalchemy import inspect, make_url
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.schema import CreateSchema, DropSchema

from domain.entities.link import Link
from domain.repositories.link_repository import LinkRepositoryError
from domain.value_objects.short_code import ShortCode
from domain.value_objects.url import URL
from infrastructure.database.health import SqlAlchemyDatabaseHealthChecker
from infrastructure.id_generators.snowflake import (
    DEFAULT_EPOCH_MS,
    SnowflakeIdGenerator,
)
from infrastructure.repositories.postgres_link_repository import PostgresLinkRepository
from main import app
from presentation.dependencies import (
    get_database_health_checker,
    get_id_generator,
    get_link_repository,
)


@unittest.skipUnless(
    os.getenv("TEST_DATABASE_URL"), "Set TEST_DATABASE_URL for PostgreSQL tests"
)
class PostgresIntegrationTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        url = make_url(os.environ["TEST_DATABASE_URL"])
        if url.get_backend_name() != "postgresql":
            raise ValueError("TEST_DATABASE_URL must point to PostgreSQL")
        url = url.set(drivername="postgresql+psycopg")
        admin_engine = create_async_engine(url, connect_args={"connect_timeout": 3})
        self.addAsyncCleanup(admin_engine.dispose)
        schema = f"test_url_shortener_{uuid4().hex}"
        async with admin_engine.begin() as connection:
            await connection.execute(CreateSchema(schema))

        async def drop_test_schema() -> None:
            async with admin_engine.begin() as connection:
                await connection.execute(DropSchema(schema, cascade=True))

        self.addAsyncCleanup(drop_test_schema)
        self.engine = create_async_engine(
            url,
            connect_args={"connect_timeout": 3, "options": f"-csearch_path={schema}"},
        )
        self.addAsyncCleanup(self.engine.dispose)
        self.session_factory = async_sessionmaker(
            bind=self.engine, expire_on_commit=False
        )
        self.repository = PostgresLinkRepository(self.session_factory)
        self.config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
        async with self.engine.begin() as connection:
            await connection.run_sync(self.upgrade_schema)

    def upgrade_schema(self, connection) -> None:
        self.config.attributes["connection"] = connection
        command.upgrade(self.config, "head")

    async def test_link_survives_new_repository_and_connection_pool(self) -> None:
        link = Link(original_url="https://example.com/path", short_code="saved")
        await self.repository.save(link)
        await self.engine.dispose()
        other = PostgresLinkRepository(async_sessionmaker(bind=self.engine))
        self.assertEqual(await other.get_by_short_code("saved"), link)

    async def test_missing_code_returns_none(self) -> None:
        self.assertIsNone(await self.repository.get_by_short_code("missing"))
        self.assertIsNone(await self.repository.get_original_url(ShortCode("missing")))

    async def test_original_url_is_looked_up_using_the_short_code_value(self) -> None:
        link = Link(original_url="https://example.com/path?q=1", short_code="abc")
        await self.repository.save(link)
        self.assertEqual(
            await self.repository.get_original_url(ShortCode("abc")),
            URL(link.original_url),
        )

    async def test_duplicate_code_rolls_back_without_overwriting_original(self) -> None:
        original = Link(original_url="https://example.com", short_code="same")
        await self.repository.save(original)
        with self.assertRaises(LinkRepositoryError):
            await self.repository.save(
                Link(original_url="https://other.example.com", short_code="same")
            )
        self.assertEqual(await self.repository.get_by_short_code("same"), original)
        # A failed save must not poison subsequent transactions.
        another = Link(original_url="https://example.com", short_code="next")
        await self.repository.save(another)
        self.assertEqual(await self.repository.get_by_short_code("next"), another)

    async def test_unique_short_codes_are_case_sensitive(self) -> None:
        lower = Link(original_url="https://example.com", short_code="abc")
        upper = Link(original_url="https://example.com", short_code="ABC")
        await self.repository.save(lower)
        await self.repository.save(upper)
        self.assertEqual(await self.repository.get_by_short_code("abc"), lower)
        self.assertEqual(await self.repository.get_by_short_code("ABC"), upper)

    async def test_short_code_length_is_enforced(self) -> None:
        link = Link(original_url="https://example.com", short_code="a" * 11)
        await self.repository.save(link)
        with self.assertRaises(LinkRepositoryError):
            await self.repository.save(
                Link(original_url="https://example.com", short_code="a" * 12)
            )
        self.assertEqual(await self.repository.get_by_short_code(link.short_code), link)

    async def test_concurrent_operations_use_independent_sessions(self) -> None:
        links = [
            Link(original_url=f"https://example.com/{i}", short_code=f"code{i}")
            for i in range(20)
        ]
        await asyncio.gather(*(self.repository.save(link) for link in links))
        saved = await asyncio.gather(
            *(self.repository.get_by_short_code(link.short_code) for link in links)
        )
        self.assertEqual(saved, links)
        self.assertEqual(self.engine.pool.checkedout(), 0)

    async def test_migrations_round_trip_and_match_models(self) -> None:
        def round_trip(connection) -> None:
            self.config.attributes["connection"] = connection
            command.downgrade(self.config, "base")
            self.assertFalse(inspect(connection).has_table("links"))
            command.upgrade(self.config, "head")
            self.assertTrue(inspect(connection).has_table("links"))
            command.check(self.config)

        async with self.engine.begin() as connection:
            await connection.run_sync(round_trip)

    async def test_routes_create_links_and_query_database(self) -> None:
        previous_overrides = app.dependency_overrides.copy()

        def restore_overrides() -> None:
            app.dependency_overrides.clear()
            app.dependency_overrides.update(previous_overrides)

        self.addCleanup(restore_overrides)
        generator = SnowflakeIdGenerator(0, clock_ms=lambda: DEFAULT_EPOCH_MS + 1)
        app.dependency_overrides[get_link_repository] = lambda: self.repository
        app.dependency_overrides[get_id_generator] = lambda: generator
        app.dependency_overrides[get_database_health_checker] = lambda: (
            SqlAlchemyDatabaseHealthChecker(self.engine)
        )
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            response = await client.post(
                "/short", json={"original_url": "https://example.com"}
            )
            self.assertEqual(response.status_code, 201)
            payload = response.json()
            saved = await self.repository.get_by_short_code(payload["short_code"])
            self.assertIsNotNone(saved)
            self.assertEqual(saved.model_dump(mode="json"), payload)
            redirect = await client.get(f"/get_original_url/{payload['short_code']}")
            self.assertEqual(redirect.status_code, 302)
            self.assertEqual(redirect.headers["location"], payload["original_url"])
            health = await client.get("/health")
            self.assertEqual(health.status_code, 200)
            self.assertEqual(health.json(), {"status": "ok", "database": "up"})


if __name__ == "__main__":
    unittest.main()
