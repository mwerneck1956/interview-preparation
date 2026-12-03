import unittest
from unittest.mock import Mock

from application.use_cases.get_original_url import GetOriginalUrlUseCase
from domain.exceptions import LinkRepositoryError
from domain.repositories.link_repository import LinkRepository
from domain.value_objects.short_code import ShortCode
from domain.value_objects.url import URL


class GetOriginalUrlTests(unittest.IsolatedAsyncioTestCase):
    async def test_awaits_repository_and_returns_original_url(self) -> None:
        for expected in (URL("https://example.com/path"), None):
            with self.subTest(expected=expected):
                repository = Mock(spec=LinkRepository)
                repository.get_original_url.return_value = expected
                use_case = GetOriginalUrlUseCase(repository)
                code = ShortCode("abc")

                self.assertEqual(await use_case.execute(code), expected)
                repository.get_original_url.assert_awaited_once_with(code)

    async def test_repository_failure_is_propagated(self) -> None:
        repository = Mock(spec=LinkRepository)
        repository.get_original_url.side_effect = LinkRepositoryError("Storage failure")
        use_case = GetOriginalUrlUseCase(repository)

        with self.assertRaises(LinkRepositoryError):
            await use_case.execute(ShortCode("abc"))


if __name__ == "__main__":
    unittest.main()
