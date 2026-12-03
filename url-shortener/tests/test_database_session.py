import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from infrastructure.database.session import dispose_engine
from main import app


class DatabaseSessionTests(unittest.IsolatedAsyncioTestCase):
    async def test_dispose_does_not_create_an_unused_engine(self) -> None:
        with patch("infrastructure.database.session.get_engine") as factory:
            factory.cache_info.return_value.currsize = 0
            await dispose_engine()
            factory.assert_not_called()

    async def test_lifespan_awaits_disposal_even_when_application_fails(self) -> None:
        with patch("main.dispose_engine", new_callable=AsyncMock) as dispose:
            with self.assertRaisesRegex(RuntimeError, "Application failure"):
                async with app.router.lifespan_context(app):
                    raise RuntimeError("Application failure")
            dispose.assert_awaited_once()

    async def test_cached_engine_disposal_is_awaited(self) -> None:
        engine = MagicMock()
        engine.dispose = AsyncMock()
        with patch("infrastructure.database.session.get_engine") as factory:
            factory.cache_info.return_value.currsize = 1
            factory.return_value = engine
            await dispose_engine()
            engine.dispose.assert_awaited_once()


if __name__ == "__main__":
    unittest.main()
