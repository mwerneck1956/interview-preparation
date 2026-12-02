from concurrent.futures import ThreadPoolExecutor
from itertools import chain, repeat
import unittest
from unittest.mock import patch
from uuid import UUID

from application.encoding.base62 import ALPHABET, to_base62
from application.use_cases.create_link import CreateLinkUseCase
from domain.entities.link import Link
from domain.repositories.link_repository import LinkRepository
from domain.value_objects.url import URL
from infrastructure.id_generators.snowflake import (
    ClockMovedBackwardsError,
    DEFAULT_EPOCH_MS,
    MAX_SEQUENCE,
    MAX_WORKER_ID,
    SnowflakeIdGenerator,
    TIMESTAMP_BITS,
)


class InMemoryLinkRepository(LinkRepository):
    def __init__(self) -> None:
        self.links: list[Link] = []

    def save(self, link: Link) -> None:
        self.links.append(link)


class FixedIdGenerator:
    def next_id(self) -> int:
        return 62


class Base62Tests(unittest.TestCase):
    def test_known_values(self) -> None:
        cases = (
            (0, "0"), (9, "9"), (10, "a"), (35, "z"),
            (36, "A"), (61, "Z"), (62, "10"), (3844, "100"),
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

    @patch("infrastructure.id_generators.snowflake.sleep")
    def test_sequence_exhaustion_waits_for_the_next_millisecond(self, sleep) -> None:
        ticks = iter(chain(repeat(DEFAULT_EPOCH_MS, 4097), [DEFAULT_EPOCH_MS + 1]))
        generator = SnowflakeIdGenerator(1, clock_ms=lambda: next(ticks))
        ids = [generator.next_id() for _ in range(4097)]
        self.assertEqual(len(set(ids)), 4097)
        self.assertEqual(ids[-1] >> 22, 1)
        self.assertEqual(ids[-1] & MAX_SEQUENCE, 0)
        sleep.assert_called_once()

    def test_clock_rollback_rejects_ids_and_recovers_without_duplicates(self) -> None:
        ticks = iter([
            DEFAULT_EPOCH_MS + 10,
            DEFAULT_EPOCH_MS + 9,
            DEFAULT_EPOCH_MS + 10,
        ])
        generator = SnowflakeIdGenerator(1, clock_ms=lambda: next(ticks))
        first = generator.next_id()
        with self.assertRaises(ClockMovedBackwardsError):
            generator.next_id()
        self.assertEqual(generator.next_id(), first + 1)

    @patch("infrastructure.id_generators.snowflake.sleep")
    def test_clock_rollback_while_waiting_does_not_reset_sequence(self, sleep) -> None:
        ticks = iter(chain(
            repeat(DEFAULT_EPOCH_MS + 10, 4097),
            [DEFAULT_EPOCH_MS + 9, DEFAULT_EPOCH_MS + 11],
        ))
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


class CreateLinkTests(unittest.TestCase):
    def test_encodes_saves_and_returns_link(self) -> None:
        repository = InMemoryLinkRepository()
        use_case = CreateLinkUseCase(repository, FixedIdGenerator())
        link = use_case.execute(URL("https://example.com/path"))
        self.assertEqual(link.short_code, "10")
        self.assertEqual(link.original_url, "https://example.com/path")
        self.assertIsInstance(link.id, UUID)
        self.assertEqual(repository.links, [link])
        self.assertIs(repository.links[0], link)

    def test_real_generator_produces_distinct_short_codes(self) -> None:
        repository = InMemoryLinkRepository()
        generator = SnowflakeIdGenerator(0, clock_ms=lambda: DEFAULT_EPOCH_MS + 1)
        use_case = CreateLinkUseCase(repository, generator)
        links = [use_case.execute(URL("https://example.com")) for _ in range(2)]
        self.assertNotEqual(links[0].short_code, links[1].short_code)
        self.assertEqual(repository.links, links)

    def test_generation_error_does_not_save_link(self) -> None:
        repository = InMemoryLinkRepository()
        generator = SnowflakeIdGenerator(0, clock_ms=lambda: DEFAULT_EPOCH_MS - 1)
        use_case = CreateLinkUseCase(repository, generator)
        with self.assertRaises(ValueError):
            use_case.execute(URL("https://example.com"))
        self.assertEqual(repository.links, [])

    def test_repository_errors_are_propagated(self) -> None:
        repository = InMemoryLinkRepository()
        use_case = CreateLinkUseCase(repository, FixedIdGenerator())
        with patch.object(
            repository, "save", side_effect=RuntimeError("Storage unavailable")
        ):
            with self.assertRaisesRegex(RuntimeError, "Storage unavailable"):
                use_case.execute(URL("https://example.com"))


if __name__ == "__main__":
    unittest.main()
