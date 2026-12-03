from asyncio import to_thread

from application.encoding.base62 import to_base62
from domain.entities.link import Link
from domain.repositories.link_repository import LinkRepository
from domain.services.id_generator import IdGenerator
from domain.value_objects.url import URL


class CreateLinkUseCase:
    def __init__(
        self,
        repository: LinkRepository,
        id_generator: IdGenerator,
    ) -> None:
        self.repository = repository
        self.id_generator = id_generator

    async def execute(self, original_url: URL) -> Link:
        # Snowflake can wait for the next millisecond while holding a thread lock.
        identifier = await to_thread(self.id_generator.next_id)
        link = Link(
            original_url=str(original_url),
            short_code=to_base62(identifier),
        )
        await self.repository.save(link)
        return link
