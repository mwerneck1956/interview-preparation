import unittest
from unittest.mock import MagicMock

from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from infrastructure.database.health import SqlAlchemyDatabaseHealthChecker
from main import app
from presentation.dependencies import get_database_health_checker


class DatabaseHealthTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = MagicMock(spec=AsyncEngine)
        self.connection = MagicMock(spec=AsyncConnection)
        self.engine.connect.return_value.__aenter__.return_value = self.connection
        self.checker = SqlAlchemyDatabaseHealthChecker(self.engine)
        previous_overrides = app.dependency_overrides.copy()

        def restore_overrides() -> None:
            app.dependency_overrides.clear()
            app.dependency_overrides.update(previous_overrides)

        self.addCleanup(restore_overrides)
        app.dependency_overrides[get_database_health_checker] = lambda: self.checker
        self.client = self.enterContext(TestClient(app))

    def test_health_executes_query_and_returns_200(self) -> None:
        self.connection.scalar.return_value = 1
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok", "database": "up"})
        self.connection.scalar.assert_awaited_once()
        query = self.connection.scalar.call_args.args[0]
        self.assertEqual(str(query), "SELECT 1")
        self.engine.connect.return_value.__aexit__.assert_awaited_once()

    def test_connection_failure_returns_503_without_driver_details(self) -> None:
        self.engine.connect.side_effect = OperationalError(
            None, None, Exception("connection password should not be exposed")
        )
        with self.assertLogs("presentation.exception_handlers", level="ERROR"):
            response = self.client.get("/health")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.json(),
            {
                "detail": {
                    "code": "DATABASE_UNAVAILABLE",
                    "message": "Banco de dados temporariamente indisponível.",
                }
            },
        )
        self.assertNotIn("password", response.text)

    def test_query_failure_returns_503(self) -> None:
        self.connection.scalar.side_effect = OperationalError(
            None, None, Exception("connection lost during query")
        )
        with self.assertLogs("presentation.exception_handlers", level="ERROR"):
            response = self.client.get("/health")
        self.assertEqual(response.status_code, 503)
        self.engine.connect.return_value.__aexit__.assert_awaited_once()

    def test_unexpected_query_result_returns_503(self) -> None:
        self.connection.scalar.return_value = None
        with self.assertLogs("presentation.exception_handlers", level="ERROR"):
            response = self.client.get("/health")
        self.assertEqual(response.status_code, 503)


if __name__ == "__main__":
    unittest.main()
