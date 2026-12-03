import unittest
from unittest.mock import Mock

from common.exceptions import LinkRepositoryError
from shortener.repository import LinkRepository
from shortener.services import ShortenerService


class GetOriginalUrlTests(unittest.IsolatedAsyncioTestCase):
    async def test_awaits_repository_and_returns_original_url(self) -> None:
        for expected in ("https://example.com/path", None):
            with self.subTest(expected=expected):
                repository = Mock(spec=LinkRepository)
                repository.get_original_url.return_value = expected
                service = ShortenerService(repository, Mock())
                code = "abc"

                self.assertEqual(await service.get_original_url(code), expected)
                repository.get_original_url.assert_awaited_once_with(code)

    async def test_repository_failure_is_propagated(self) -> None:
        repository = Mock(spec=LinkRepository)
        repository.get_original_url.side_effect = LinkRepositoryError("Storage failure")
        service = ShortenerService(repository, Mock())

        with self.assertRaises(LinkRepositoryError):
            await service.get_original_url("abc")

    async def test_invalid_stored_url_is_rejected_before_redirecting(self) -> None:
        repository = Mock(spec=LinkRepository)
        repository.get_original_url.return_value = "javascript:alert(1)"
        service = ShortenerService(repository, Mock())

        with self.assertRaises(ValueError):
            await service.get_original_url("abc")


if __name__ == "__main__":
    unittest.main()
