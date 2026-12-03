from functools import lru_cache
from os import getenv
from typing import Annotated

from fastapi import Depends

from database.session import get_session_factory
from shortener.id_generator import IdGenerator, SnowflakeIdGenerator
from shortener.repository import LinkRepository, PostgresLinkRepository
from shortener.services import ShortenerService


@lru_cache
def get_link_repository() -> LinkRepository:
    return PostgresLinkRepository(get_session_factory())


@lru_cache
def get_id_generator() -> IdGenerator:
    return SnowflakeIdGenerator(worker_id=int(getenv("SNOWFLAKE_WORKER_ID", "0")))


def get_shortener_service(
    repository: Annotated[LinkRepository, Depends(get_link_repository)],
    id_generator: Annotated[IdGenerator, Depends(get_id_generator)],
) -> ShortenerService:
    return ShortenerService(repository, id_generator)


ShortenerServiceDep = Annotated[ShortenerService, Depends(get_shortener_service)]
