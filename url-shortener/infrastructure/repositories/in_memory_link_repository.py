from threading import Lock

from domain.entities.link import Link
from domain.repositories.link_repository import LinkRepository
from domain.value_objects.short_code import ShortCode
from domain.value_objects.url import URL


class InMemoryLinkRepository(LinkRepository):
    def __init__(self) -> None:
        self._links: dict[str, Link] = {}
        self._lock = Lock()

    async def save(self, link: Link) -> None:
        with self._lock:
            if link.short_code in self._links:
                raise ValueError("A link with this short_code already exists")
            self._links[link.short_code] = link

    async def get_by_short_code(self, short_code: str) -> Link | None:
        with self._lock:
            return self._links.get(short_code)

    async def get_original_url(self, short_code: ShortCode) -> URL | None:
        link = await self.get_by_short_code(str(short_code))
        return URL(link.original_url) if link is not None else None
