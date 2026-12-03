import unittest

from domain.entities.link import Link
from domain.value_objects.short_code import ShortCode
from domain.value_objects.url import URL
from infrastructure.repositories.in_memory_link_repository import InMemoryLinkRepository


class InMemoryLinkRepositoryTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self.repository = InMemoryLinkRepository()

    async def test_original_url_lookup_uses_short_code_value(self) -> None:
        link = Link(original_url="https://example.com/path", short_code="abc")
        await self.repository.save(link)
        self.assertEqual(
            await self.repository.get_original_url(ShortCode("abc")),
            URL(link.original_url),
        )
        self.assertIsNone(await self.repository.get_original_url(ShortCode("ABC")))

    async def test_saved_link_can_be_retrieved(self) -> None:
        link = Link(original_url="https://example.com", short_code="abc")
        await self.repository.save(link)
        self.assertEqual(await self.repository.get_by_short_code("abc"), link)

    async def test_missing_short_code_returns_none(self) -> None:
        self.assertIsNone(await self.repository.get_by_short_code("missing"))

    async def test_duplicate_short_code_does_not_overwrite_saved_link(self) -> None:
        original = Link(original_url="https://example.com", short_code="abc")
        duplicate = Link(original_url="https://other.example.com", short_code="abc")
        await self.repository.save(original)
        with self.assertRaises(ValueError):
            await self.repository.save(duplicate)
        self.assertEqual(await self.repository.get_by_short_code("abc"), original)

    async def test_codes_are_case_sensitive(self) -> None:
        lower = Link(original_url="https://example.com", short_code="abc")
        upper = Link(original_url="https://example.com", short_code="ABC")
        await self.repository.save(lower)
        await self.repository.save(upper)
        self.assertEqual(await self.repository.get_by_short_code("abc"), lower)
        self.assertEqual(await self.repository.get_by_short_code("ABC"), upper)

    async def test_repository_instances_have_independent_storage(self) -> None:
        await self.repository.save(
            Link(original_url="https://example.com", short_code="abc")
        )
        other = InMemoryLinkRepository()
        self.assertIsNone(await other.get_by_short_code("abc"))


if __name__ == "__main__":
    unittest.main()
