import asyncio
import unittest
from concurrent.futures import ThreadPoolExecutor
from itertools import chain, repeat
from threading import Event
from unittest.mock import Mock, patch
from uuid import UUID

from shortener.encoding import ALPHABET, to_base62
from shortener.id_generator import (
    DEFAULT_EPOCH_MS,
    MAX_SEQUENCE,
    MAX_WORKER_ID,
    TIMESTAMP_BITS,
    ClockMovedBackwardsError,
    SnowflakeIdGenerator,
)
from shortener.repository import LinkRepository
from shortener.schemas import Link
from shortener.services import ShortenerService


class InMemoryLinkRepository(LinkRepository):
    def __init__(self) -> None:
        self.links: list[Link] = []

    async def save(self, link: Link) -> None:
        self.links.append(link)

    async def get_original_url(self, short_code: str) -> str | None:
        for link in self.links:
            if link.short_code == str(short_code):
                return link.original_url
        return None


class FixedIdGenerator:
    def next_id(self) -> int:
        return 62


class Base62Tests(unittest.TestCase):
    def test_known_values(self) -> None:
        cases = (
            (0, "0"),
            (9, "9"),
            (10, "a"),
            (35, "z"),
            (36, "A"),
            (61, "Z"),
            (62, "10"),
            (3844, "100"),
        )
        for value, expected in cases:
            with self.subTest(value=value):
                self.assertEqual(to_base62(value), expected)

    def test_negative_ids_are_rejected(self) -> None:
        with self.assertRaises(ValueError):
            to_base62(-1)

    def test_full_snowflake_id_is_preserved(self) -> None:
        value = (1 << 63) - 1
        encoded = to_base62(value)
        decoded = 0
        for char in encoded:
            decoded = decoded * 62 + ALPHABET.index(char)
        self.assertEqual(decoded, value)
        self.assertEqual(len(encoded), 11)


class SnowflakeTests(unittest.TestCase):
    def test_unique_ids_in_the_same_millisecond(self) -> None:
        generator = SnowflakeIdGenerator(7, clock_ms=lambda: DEFAULT_EPOCH_MS + 1)
        ids = [generator.next_id() for _ in range(MAX_SEQUENCE + 1)]
        self.assertEqual(len(set(ids)), MAX_SEQUENCE + 1)
        self.assertEqual(ids, sorted(ids))
        self.assertEqual(ids[0] >> 22, 1)
        self.assertEqual((ids[0] >> 12) & MAX_WORKER_ID, 7)

    def test_workers_do_not_collide(self) -> None:
        ids = {
            SnowflakeIdGenerator(worker, clock_ms=lambda: DEFAULT_EPOCH_MS).next_id()
            for worker in range(MAX_WORKER_ID + 1)
        }
        self.assertEqual(len(ids), MAX_WORKER_ID + 1)

    def test_sequence_resets_in_the_next_millisecond(self) -> None:
        ticks = iter([DEFAULT_EPOCH_MS, DEFAULT_EPOCH_MS, DEFAULT_EPOCH_MS + 1])
        generator = SnowflakeIdGenerator(1, clock_ms=lambda: next(ticks))
        first, second, third = [generator.next_id() for _ in range(3)]
        self.assertLess(first, second)
        self.assertLess(second, third)
        self.assertEqual(second & MAX_SEQUENCE, 1)
        self.assertEqual(third & MAX_SEQUENCE, 0)

    @patch("shortener.id_generator.sleep")
    def test_sequence_exhaustion_waits_for_the_next_millisecond(self, sleep) -> None:
        ticks = iter(chain(repeat(DEFAULT_EPOCH_MS, 4097), [DEFAULT_EPOCH_MS + 1]))
        generator = SnowflakeIdGenerator(1, clock_ms=lambda: next(ticks))
        ids = [generator.next_id() for _ in range(4097)]
        self.assertEqual(len(set(ids)), 4097)
        self.assertEqual(ids[-1] >> 22, 1)
        self.assertEqual(ids[-1] & MAX_SEQUENCE, 0)
        sleep.assert_called_once()

    def test_clock_rollback_rejects_ids_and_recovers_without_duplicates(self) -> None:
        ticks = iter(
            [
                DEFAULT_EPOCH_MS + 10,
                DEFAULT_EPOCH_MS + 9,
                DEFAULT_EPOCH_MS + 10,
            ]
        )
        generator = SnowflakeIdGenerator(1, clock_ms=lambda: next(ticks))
        first = generator.next_id()
        with self.assertRaises(ClockMovedBackwardsError):
            generator.next_id()
        self.assertEqual(generator.next_id(), first + 1)

    @patch("shortener.id_generator.sleep")
    def test_clock_rollback_while_waiting_does_not_reset_sequence(self, sleep) -> None:
        ticks = iter(
            chain(
                repeat(DEFAULT_EPOCH_MS + 10, 4097),
                [DEFAULT_EPOCH_MS + 9, DEFAULT_EPOCH_MS + 11],
            )
        )
        generator = SnowflakeIdGenerator(1, clock_ms=lambda: next(ticks))
        ids = [generator.next_id() for _ in range(4096)]
        with self.assertRaises(ClockMovedBackwardsError):
            generator.next_id()
        self.assertGreater(generator.next_id(), ids[-1])
        sleep.assert_called_once()

    def test_concurrent_calls_share_sequence_safely(self) -> None:
        generator = SnowflakeIdGenerator(1, clock_ms=lambda: DEFAULT_EPOCH_MS)
        with ThreadPoolExecutor(max_workers=8) as executor:
            ids = list(executor.map(lambda _: generator.next_id(), range(2000)))
        self.assertEqual(len(set(ids)), 2000)

    def test_invalid_worker_ids_are_rejected(self) -> None:
        for worker in (-1, MAX_WORKER_ID + 1):
            with self.subTest(worker=worker), self.assertRaises(ValueError):
                SnowflakeIdGenerator(worker)

    def test_negative_epoch_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            SnowflakeIdGenerator(0, epoch_ms=-1)

    def test_time_before_epoch_is_rejected(self) -> None:
        generator = SnowflakeIdGenerator(0, clock_ms=lambda: DEFAULT_EPOCH_MS - 1)
        with self.assertRaises(ValueError):
            generator.next_id()

    def test_timestamp_overflow_is_rejected(self) -> None:
        generator = SnowflakeIdGenerator(
            0, clock_ms=lambda: DEFAULT_EPOCH_MS + (1 << TIMESTAMP_BITS)
        )
        with self.assertRaises(OverflowError):
            generator.next_id()

    def test_maximum_id_fits_in_signed_64_bits(self) -> None:
        generator = SnowflakeIdGenerator(
            MAX_WORKER_ID,
            clock_ms=lambda: DEFAULT_EPOCH_MS + (1 << TIMESTAMP_BITS) - 1,
        )
        for _ in range(MAX_SEQUENCE + 1):
            value = generator.next_id()
        self.assertEqual(value, (1 << 63) - 1)


class CreateLinkTests(unittest.IsolatedAsyncioTestCase):
    async def test_invalid_url_is_rejected_before_generating_or_saving(self) -> None:
        repository = Mock(spec=LinkRepository)
        generator = Mock()
        service = ShortenerService(repository, generator)
        for url in ("not-a-url", "ftp://example.com", "https://"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                await service.create_link(url)
        generator.next_id.assert_not_called()
        repository.save.assert_not_awaited()

    async def test_waiting_for_an_id_does_not_block_the_event_loop(self) -> None:
        entered = Event()
        release = Event()

        class WaitingIdGenerator:
            def next_id(self) -> int:
                entered.set()
                if not release.wait(timeout=2):
                    raise TimeoutError("The event loop did not release ID generation")
                return 62

        repository = InMemoryLinkRepository()
        service = ShortenerService(repository, WaitingIdGenerator())
        task = asyncio.create_task(service.create_link("https://example.com"))
        try:
            self.assertTrue(await asyncio.to_thread(entered.wait, 1))
            self.assertFalse(task.done())
            self.assertEqual(repository.links, [])
        finally:
            release.set()
            link = await task
        self.assertEqual(repository.links, [link])

    async def test_encodes_saves_and_returns_link(self) -> None:
        repository = InMemoryLinkRepository()
        service = ShortenerService(repository, FixedIdGenerator())
        link = await service.create_link("https://example.com/path")
        self.assertEqual(link.short_code, "10")
        self.assertEqual(link.original_url, "https://example.com/path")
        self.assertIsInstance(link.id, UUID)
        self.assertEqual(repository.links, [link])
        self.assertIs(repository.links[0], link)

    async def test_real_generator_produces_distinct_short_codes(self) -> None:
        repository = InMemoryLinkRepository()
        generator = SnowflakeIdGenerator(0, clock_ms=lambda: DEFAULT_EPOCH_MS + 1)
        service = ShortenerService(repository, generator)
        links = [await service.create_link("https://example.com") for _ in range(2)]
        self.assertNotEqual(links[0].short_code, links[1].short_code)
        self.assertEqual(repository.links, links)

    async def test_generation_error_does_not_save_link(self) -> None:
        repository = InMemoryLinkRepository()
        generator = SnowflakeIdGenerator(0, clock_ms=lambda: DEFAULT_EPOCH_MS - 1)
        service = ShortenerService(repository, generator)
        with self.assertRaises(ValueError):
            await service.create_link("https://example.com")
        self.assertEqual(repository.links, [])

    async def test_repository_errors_are_propagated(self) -> None:
        repository = InMemoryLinkRepository()
        service = ShortenerService(repository, FixedIdGenerator())
        with (
            patch.object(
                repository, "save", side_effect=RuntimeError("Storage unavailable")
            ),
            self.assertRaisesRegex(RuntimeError, "Storage unavailable"),
        ):
            await service.create_link("https://example.com")


if __name__ == "__main__":
    unittest.main()
