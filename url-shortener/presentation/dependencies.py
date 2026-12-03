from functools import lru_cache
from os import getenv
from typing import Annotated

from fastapi import Depends

from application.use_cases.create_link import CreateLinkUseCase
from application.use_cases.get_original_url import GetOriginalUrlUseCase
from domain.repositories.link_repository import LinkRepository
from domain.services.database_health_checker import DatabaseHealthChecker
from domain.services.id_generator import IdGenerator
from infrastructure.database.health import SqlAlchemyDatabaseHealthChecker
from infrastructure.database.session import get_engine, get_session_factory
from infrastructure.id_generators.snowflake import SnowflakeIdGenerator
from infrastructure.repositories.postgres_link_repository import PostgresLinkRepository


@lru_cache
def get_link_repository() -> LinkRepository:
    return PostgresLinkRepository(get_session_factory())


@lru_cache
def get_database_health_checker() -> DatabaseHealthChecker:
    return SqlAlchemyDatabaseHealthChecker(get_engine())


@lru_cache
def get_id_generator() -> IdGenerator:
    return SnowflakeIdGenerator(worker_id=int(getenv("SNOWFLAKE_WORKER_ID", "0")))


def get_create_link_use_case(
    repository: Annotated[LinkRepository, Depends(get_link_repository)],
    id_generator: Annotated[IdGenerator, Depends(get_id_generator)],
) -> CreateLinkUseCase:
    return CreateLinkUseCase(repository, id_generator)


CreateLinkUseCaseDep = Annotated[CreateLinkUseCase, Depends(get_create_link_use_case)]
DatabaseHealthCheckerDep = Annotated[
    DatabaseHealthChecker, Depends(get_database_health_checker)
]


def get_get_original_url_use_case(
    repository: Annotated[LinkRepository, Depends(get_link_repository)],
) -> GetOriginalUrlUseCase:
    return GetOriginalUrlUseCase(repository)


GetOriginalUrlUseCaseDep = Annotated[
    GetOriginalUrlUseCase, Depends(get_get_original_url_use_case)
]
