from asyncio import to_thread

from shortener.encoding import to_base62
from shortener.id_generator import IdGenerator
from shortener.repository import LinkRepository
from shortener.schemas import Link, validate_url


class ShortenerService:
    def __init__(self, repository: LinkRepository, id_generator: IdGenerator) -> None:
        self.repository = repository
        self.id_generator = id_generator

    async def create_link(self, original_url: str) -> Link:
        # Validate before consuming an ID, including calls outside HTTP routes.
        original_url = validate_url(original_url)
        # Snowflake can wait for the clock while holding a thread lock.
        identifier = await to_thread(self.id_generator.next_id)
        link = Link(original_url=original_url, short_code=to_base62(identifier))
        await self.repository.save(link)
        return link

    async def get_original_url(self, short_code: str) -> str | None:
        original_url = await self.repository.get_original_url(short_code)
        return validate_url(original_url) if original_url is not None else None
