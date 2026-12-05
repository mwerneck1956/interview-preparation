from threading import Lock

from shortener.schemas import Link


class InMemoryLinkRepository:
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

    async def get_original_url(self, short_code: str) -> str | None:
        link = await self.get_by_short_code(short_code)
        return link.original_url if link is not None else None
