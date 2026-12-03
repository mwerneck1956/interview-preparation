from domain.repositories.link_repository import LinkRepository
from domain.value_objects.short_code import ShortCode
from domain.value_objects.url import URL


class GetOriginalUrlUseCase:
    def __init__(
        self,
        repository: LinkRepository,
    ) -> None:
        self.repository = repository

    async def execute(self, short_code: ShortCode) -> URL | None:
        original_url = await self.repository.get_original_url(short_code)
        return original_url
