from abc import ABC, abstractmethod

from domain.entities.link import Link
from domain.exceptions import LinkRepositoryError
from domain.value_objects.short_code import ShortCode
from domain.value_objects.url import URL

__all__ = ["LinkRepository", "LinkRepositoryError"]


class LinkRepository(ABC):
    @abstractmethod
    async def save(self, link: Link) -> None:
        pass

    @abstractmethod
    async def get_original_url(self, short_code: ShortCode) -> URL | None:
        pass
