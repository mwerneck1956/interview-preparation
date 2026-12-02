import os
from pathlib import Path
import unittest
from uuid import uuid4

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, delete, inspect, make_url
from sqlalchemy.orm import sessionmaker
from sqlalchemy.schema import CreateSchema, DropSchema

from domain.entities.link import Link
from domain.repositories.link_repository import LinkRepositoryError
from infrastructure.database.health import SqlAlchemyDatabaseHealthChecker
from infrastructure.database.models import LinkModel
from infrastructure.id_generators.snowflake import DEFAULT_EPOCH_MS, SnowflakeIdGenerator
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
class PostgresIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        url = make_url(os.environ["TEST_DATABASE_URL"])
        if url.get_backend_name() != "postgresql":
            raise ValueError("TEST_DATABASE_URL must point to PostgreSQL")
        url = url.set(drivername="postgresql+psycopg")
        admin_engine = create_engine(url, connect_args={"connect_timeout": 3})
        cls.addClassCleanup(admin_engine.dispose)
        schema = f"test_url_shortener_{uuid4().hex}"
        with admin_engine.begin() as connection:
            connection.execute(CreateSchema(schema))

        def drop_test_schema() -> None:
            with admin_engine.begin() as connection:
                connection.execute(DropSchema(schema, cascade=True))

        cls.addClassCleanup(drop_test_schema)
        cls.engine = create_engine(
            url,
            connect_args={"connect_timeout": 3, "options": f"-csearch_path={schema}"},
        )
        cls.addClassCleanup(cls.engine.dispose)
        cls.session_factory = sessionmaker(bind=cls.engine)
        cls.config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
        with cls.engine.begin() as connection:
            cls.config.attributes["connection"] = connection
            command.upgrade(cls.config, "head")

    def setUp(self) -> None:
        with self.engine.begin() as connection:
            connection.execute(delete(LinkModel))
        self.repository = PostgresLinkRepository(self.session_factory)

    def test_link_survives_new_repository_and_connection_pool(self) -> None:
        link = Link(original_url="https://example.com/path", short_code="saved")
        self.repository.save(link)
        self.engine.dispose()
        other = PostgresLinkRepository(sessionmaker(bind=self.engine))
        self.assertEqual(other.get_by_short_code("saved"), link)

    def test_missing_code_returns_none(self) -> None:
        self.assertIsNone(self.repository.get_by_short_code("missing"))

    def test_duplicate_code_rolls_back_without_overwriting_original(self) -> None:
        original = Link(original_url="https://example.com", short_code="same")
        self.repository.save(original)
        with self.assertRaises(LinkRepositoryError):
            self.repository.save(
                Link(original_url="https://other.example.com", short_code="same")
            )
        self.assertEqual(self.repository.get_by_short_code("same"), original)
        # A failed save must not poison subsequent transactions.
        another = Link(original_url="https://example.com", short_code="next")
        self.repository.save(another)
        self.assertEqual(self.repository.get_by_short_code("next"), another)

    def test_unique_short_codes_are_case_sensitive(self) -> None:
        lower = Link(original_url="https://example.com", short_code="abc")
        upper = Link(original_url="https://example.com", short_code="ABC")
        self.repository.save(lower)
        self.repository.save(upper)
        self.assertEqual(self.repository.get_by_short_code("abc"), lower)
        self.assertEqual(self.repository.get_by_short_code("ABC"), upper)

    def test_short_code_length_is_enforced(self) -> None:
        link = Link(original_url="https://example.com", short_code="a" * 11)
        self.repository.save(link)
        with self.assertRaises(LinkRepositoryError):
            self.repository.save(
                Link(original_url="https://example.com", short_code="a" * 12)
            )
        self.assertEqual(self.repository.get_by_short_code(link.short_code), link)

    def test_migrations_round_trip_and_match_models(self) -> None:
        with self.engine.begin() as connection:
            self.config.attributes["connection"] = connection
            command.downgrade(self.config, "base")
            self.assertFalse(inspect(connection).has_table("links"))
            command.upgrade(self.config, "head")
            self.assertTrue(inspect(connection).has_table("links"))
            command.check(self.config)

    def test_routes_create_links_and_query_database(self) -> None:
        previous_overrides = app.dependency_overrides.copy()

        def restore_overrides() -> None:
            app.dependency_overrides.clear()
            app.dependency_overrides.update(previous_overrides)

        self.addCleanup(restore_overrides)
        generator = SnowflakeIdGenerator(0, clock_ms=lambda: DEFAULT_EPOCH_MS + 1)
        app.dependency_overrides[get_link_repository] = lambda: self.repository
        app.dependency_overrides[get_id_generator] = lambda: generator
        app.dependency_overrides[get_database_health_checker] = (
            lambda: SqlAlchemyDatabaseHealthChecker(self.engine)
        )
        with TestClient(app) as client:
            response = client.post(
                "/short", json={"original_url": "https://example.com"}
            )
            self.assertEqual(response.status_code, 201)
            payload = response.json()
            saved = self.repository.get_by_short_code(payload["short_code"])
            self.assertIsNotNone(saved)
            self.assertEqual(saved.model_dump(mode="json"), payload)
            health = client.get("/health")
            self.assertEqual(health.status_code, 200)
            self.assertEqual(health.json(), {"status": "ok", "database": "up"})


if __name__ == "__main__":
    unittest.main()
