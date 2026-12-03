import unittest
from uuid import UUID

from httpx import ASGITransport, AsyncClient

from main import app
from shortener.dependencies import get_id_generator, get_link_repository
from shortener.id_generator import (
    DEFAULT_EPOCH_MS,
    SnowflakeIdGenerator,
)
from shortener.in_memory_repository import InMemoryLinkRepository


class CreateLinkRouteTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        self.repository = InMemoryLinkRepository()
        self.generator = SnowflakeIdGenerator(
            worker_id=0, clock_ms=lambda: DEFAULT_EPOCH_MS + 1
        )
        previous_overrides = app.dependency_overrides.copy()

        def restore_overrides() -> None:
            app.dependency_overrides.clear()
            app.dependency_overrides.update(previous_overrides)

        self.addCleanup(restore_overrides)
        app.dependency_overrides[get_link_repository] = lambda: self.repository
        app.dependency_overrides[get_id_generator] = lambda: self.generator
        self.client = await self.enterAsyncContext(
            AsyncClient(transport=ASGITransport(app=app), base_url="http://test")
        )

    async def test_redirect_awaits_lookup_and_uses_saved_original_url(self) -> None:
        created = await self.client.post(
            "/short", json={"original_url": "https://example.com/path?q=1"}
        )
        code = created.json()["short_code"]
        response = await self.client.get(f"/get_original_url/{code}")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers["location"], "https://example.com/path?q=1")

    async def test_redirect_with_unknown_code_returns_404(self) -> None:
        response = await self.client.get("/get_original_url/missing")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["detail"]["code"], "HTTP_404")
        self.assertNotIn("location", response.headers)

    async def test_original_url_is_preserved_without_normalization(self) -> None:
        original_url = "https://Example.com/path%2Ffile?q=some%20value#section"
        created = await self.client.post("/short", json={"original_url": original_url})
        self.assertEqual(created.status_code, 201)
        self.assertEqual(created.json()["original_url"], original_url)
        code = created.json()["short_code"]
        redirect = await self.client.get(f"/get_original_url/{code}")
        self.assertEqual(redirect.status_code, 302)
        self.assertEqual(redirect.headers["location"], original_url)

    async def test_root_response_is_preserved(self) -> None:
        response = await self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"message": "Hello World"})

    async def test_creates_and_persists_link(self) -> None:
        response = await self.client.post(
            "/short", json={"original_url": "https://example.com/path"}
        )
        self.assertEqual(response.status_code, 201)
        payload = response.json()
        self.assertEqual(payload["original_url"], "https://example.com/path")
        self.assertIsInstance(UUID(payload["id"]), UUID)
        self.assertRegex(payload["short_code"], r"^[a-zA-Z0-9]{1,11}$")
        saved = await self.repository.get_by_short_code(payload["short_code"])
        self.assertIsNotNone(saved)
        self.assertEqual(saved.model_dump(mode="json"), payload)

    async def test_repeated_requests_create_distinct_persisted_links(self) -> None:
        payloads = [
            (
                await self.client.post(
                    "/short", json={"original_url": "https://example.com"}
                )
            ).json()
            for _ in range(2)
        ]
        self.assertNotEqual(payloads[0]["id"], payloads[1]["id"])
        self.assertNotEqual(payloads[0]["short_code"], payloads[1]["short_code"])
        for payload in payloads:
            self.assertIsNotNone(
                await self.repository.get_by_short_code(payload["short_code"])
            )

    async def test_invalid_requests_are_rejected_before_generating_an_id(self) -> None:
        bodies = (
            {},
            {"original_url": "not-a-url"},
            {"original_url": "ftp://example.com"},
            {"original_url": "https://"},
        )
        for body in bodies:
            with self.subTest(body=body):
                response = await self.client.post("/short", json=body)
                self.assertEqual(response.status_code, 422)
        # No ID was consumed by requests that failed validation.
        self.assertEqual(self.generator.next_id(), 1 << 22)


if __name__ == "__main__":
    unittest.main()
