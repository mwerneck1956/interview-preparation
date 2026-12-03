from sqlalchemy import select
from sqlalchemy.exc import DBAPIError, InterfaceError, OperationalError, SQLAlchemyError
from sqlalchemy.exc import TimeoutError as PoolTimeoutError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from domain.entities.link import Link
from domain.exceptions import DatabaseUnavailableError, LinkRepositoryError
from domain.repositories.link_repository import LinkRepository
from domain.value_objects.short_code import ShortCode
from domain.value_objects.url import URL
from infrastructure.database.models import LinkModel


def _translate_error(error: SQLAlchemyError, message: str) -> LinkRepositoryError:
    if isinstance(error, PoolTimeoutError):
        return DatabaseUnavailableError(message)
    if isinstance(error, DBAPIError):
        sqlstate = getattr(error.orig, "sqlstate", None)
        if (
            error.connection_invalidated
            or (sqlstate is not None and sqlstate.startswith("08"))
            or sqlstate in ("57P01", "57P02", "57P03", "53300")
            or (
                sqlstate is None
                and isinstance(error, (OperationalError, InterfaceError))
            )
        ):
            return DatabaseUnavailableError(message)
    return LinkRepositoryError(message)


class PostgresLinkRepository(LinkRepository):
    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

    async def save(self, link: Link) -> None:
        try:
            # Commits on success and rolls back/closes on failure.
            async with self._session_factory.begin() as session:
                session.add(
                    LinkModel(
                        id=link.id,
                        original_url=link.original_url,
                        short_code=link.short_code,
                    )
                )
        except SQLAlchemyError as error:
            raise _translate_error(error, "Unable to save link") from error

    async def get_original_url(self, short_code: ShortCode) -> URL | None:
        try:
            async with self._session_factory() as session:
                original_url = await session.scalar(
                    select(LinkModel.original_url).where(
                        LinkModel.short_code == str(short_code)
                    )
                )
                if original_url is None:
                    return None

                return URL(original_url)

        except SQLAlchemyError as error:
            raise _translate_error(error, "Unable to retrieve link") from error

    async def get_by_short_code(self, short_code: str) -> Link | None:
        try:
            async with self._session_factory() as session:
                row = await session.scalar(
                    select(LinkModel).where(LinkModel.short_code == short_code)
                )
                if row is None:
                    return None
                return Link(
                    id=row.id,
                    original_url=row.original_url,
                    short_code=row.short_code,
                )
        except SQLAlchemyError as error:
            raise _translate_error(error, "Unable to retrieve link") from error
