import unittest

from domain.entities.link import Link
from infrastructure.repositories.in_memory_link_repository import InMemoryLinkRepository


class InMemoryLinkRepositoryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.repository = InMemoryLinkRepository()

    def test_saved_link_can_be_retrieved(self) -> None:
        link = Link(original_url="https://example.com", short_code="abc")
        self.repository.save(link)
        self.assertEqual(self.repository.get_by_short_code("abc"), link)

    def test_missing_short_code_returns_none(self) -> None:
        self.assertIsNone(self.repository.get_by_short_code("missing"))

    def test_duplicate_short_code_does_not_overwrite_saved_link(self) -> None:
        original = Link(original_url="https://example.com", short_code="abc")
        duplicate = Link(original_url="https://other.example.com", short_code="abc")
        self.repository.save(original)
        with self.assertRaises(ValueError):
            self.repository.save(duplicate)
        self.assertEqual(self.repository.get_by_short_code("abc"), original)

    def test_codes_are_case_sensitive(self) -> None:
        lower = Link(original_url="https://example.com", short_code="abc")
        upper = Link(original_url="https://example.com", short_code="ABC")
        self.repository.save(lower)
        self.repository.save(upper)
        self.assertEqual(self.repository.get_by_short_code("abc"), lower)
        self.assertEqual(self.repository.get_by_short_code("ABC"), upper)

    def test_repository_instances_have_independent_storage(self) -> None:
        self.repository.save(Link(original_url="https://example.com", short_code="abc"))
        other = InMemoryLinkRepository()
        self.assertIsNone(other.get_by_short_code("abc"))


if __name__ == "__main__":
    unittest.main()
