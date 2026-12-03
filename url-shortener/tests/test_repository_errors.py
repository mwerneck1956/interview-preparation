import unittest
from unittest.mock import MagicMock

from sqlalchemy.exc import (
    DBAPIError,
    IntegrityError,
    OperationalError,
    ProgrammingError,
)
from sqlalchemy.exc import TimeoutError as PoolTimeoutError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from domain.entities.link import Link
from domain.exceptions import DatabaseUnavailableError, LinkRepositoryError
from domain.value_objects.short_code import ShortCode
from infrastructure.repositories.postgres_link_repository import PostgresLinkRepository


class DriverFailure(Exception):
    def __init__(self, sqlstate: str | None = None) -> None:
        super().__init__("private driver details")
        self.sqlstate = sqlstate


class RepositoryErrorTests(unittest.IsolatedAsyncioTestCase):
    def error_cases(self):
        return (
            (OperationalError(None, None, DriverFailure()), DatabaseUnavailableError),
            (
                OperationalError(None, None, DriverFailure("08006")),
                DatabaseUnavailableError,
            ),
            (
                OperationalError(None, None, DriverFailure("57P01")),
                DatabaseUnavailableError,
            ),
            (
                OperationalError(None, None, DriverFailure("53300")),
                DatabaseUnavailableError,
            ),
            (PoolTimeoutError("private pool details"), DatabaseUnavailableError),
            (
                DBAPIError(None, None, DriverFailure(), connection_invalidated=True),
                DatabaseUnavailableError,
            ),
            (IntegrityError(None, None, DriverFailure("23505")), LinkRepositoryError),
            (ProgrammingError(None, None, DriverFailure("42P01")), LinkRepositoryError),
            (OperationalError(None, None, DriverFailure("40P01")), LinkRepositoryError),
        )

    async def test_save_translates_driver_failures_and_preserves_the_cause(
        self,
    ) -> None:
        for error, expected_type in self.error_cases():
            with self.subTest(
                error=type(error).__name__, expected=expected_type.__name__
            ):
                factory = MagicMock(spec=async_sessionmaker)
                factory.begin.return_value.__aenter__.side_effect = error
                repository = PostgresLinkRepository(factory)
                with self.assertRaises(expected_type) as raised:
                    await repository.save(
                        Link(original_url="https://example.com", short_code="abc")
                    )
                self.assertIs(type(raised.exception), expected_type)
                self.assertIs(raised.exception.__cause__, error)
                self.assertNotIn("private", str(raised.exception))

    async def test_lookup_translates_driver_failures_and_preserves_the_cause(
        self,
    ) -> None:
        for error, expected_type in self.error_cases():
            with self.subTest(
                error=type(error).__name__, expected=expected_type.__name__
            ):
                factory = MagicMock(spec=async_sessionmaker)
                factory.return_value.__aenter__.side_effect = error
                repository = PostgresLinkRepository(factory)
                with self.assertRaises(expected_type) as raised:
                    await repository.get_by_short_code("abc")
                self.assertIs(type(raised.exception), expected_type)
                self.assertIs(raised.exception.__cause__, error)
                self.assertNotIn("private", str(raised.exception))

    async def test_original_url_query_failure_is_translated_and_session_is_closed(
        self,
    ) -> None:
        for error, expected_type in self.error_cases():
            with self.subTest(
                error=type(error).__name__, expected=expected_type.__name__
            ):
                factory = MagicMock(spec=async_sessionmaker)
                session = MagicMock(spec=AsyncSession)
                factory.return_value.__aenter__.return_value = session
                session.scalar.side_effect = error
                repository = PostgresLinkRepository(factory)

                with self.assertRaises(expected_type) as raised:
                    await repository.get_original_url(ShortCode("abc"))

                self.assertIs(type(raised.exception), expected_type)
                self.assertIs(raised.exception.__cause__, error)
                session.scalar.assert_awaited_once()
                factory.return_value.__aexit__.assert_awaited_once()


if __name__ == "__main__":
    unittest.main()
