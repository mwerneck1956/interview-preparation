from collections.abc import Callable
from threading import Lock
from time import sleep, time_ns
from typing import Protocol

from common.exceptions import IdGenerationUnavailableError

# 2025-01-01T00:00:00Z. All generators must use the same epoch.
DEFAULT_EPOCH_MS = 1735689600000
TIMESTAMP_BITS = 41
WORKER_BITS = 10
SEQUENCE_BITS = 12
MAX_WORKER_ID = (1 << WORKER_BITS) - 1
MAX_SEQUENCE = (1 << SEQUENCE_BITS) - 1


class IdGenerator(Protocol):
    def next_id(self) -> int:
        """Return a unique, non-negative integer."""
        ...


class ClockMovedBackwardsError(IdGenerationUnavailableError):
    pass


def _current_time_ms() -> int:
    return time_ns() // 1_000_000


class SnowflakeIdGenerator:
    """Generate IDs with 41 timestamp, 10 worker, and 12 sequence bits.

    Share one instance between threads. Each generating process needs an
    exclusive worker_id; worker allocation and restart safety are external.
    """

    def __init__(
        self,
        worker_id: int,
        *,
        epoch_ms: int = DEFAULT_EPOCH_MS,
        clock_ms: Callable[[], int] | None = None,
    ) -> None:
        if not 0 <= worker_id <= MAX_WORKER_ID:
            raise ValueError(f"worker_id must be between 0 and {MAX_WORKER_ID}")
        if epoch_ms < 0:
            raise ValueError("epoch_ms must be non-negative")

        self._worker_id = worker_id
        self._epoch_ms = epoch_ms
        self._clock_ms = clock_ms if clock_ms is not None else _current_time_ms
        self._last_timestamp = -1
        self._sequence = 0
        self._lock = Lock()

    def next_id(self) -> int:
        with self._lock:
            timestamp = self._timestamp()

            if timestamp == self._last_timestamp:
                if self._sequence == MAX_SEQUENCE:
                    # Sleep briefly instead of spinning while holding the CPU.
                    while timestamp == self._last_timestamp:
                        sleep(0.0001)
                        timestamp = self._timestamp()
                    self._sequence = 0
                else:
                    self._sequence += 1
            else:
                self._sequence = 0

            self._last_timestamp = timestamp
            return (
                (timestamp << (WORKER_BITS + SEQUENCE_BITS))
                | (self._worker_id << SEQUENCE_BITS)
                | self._sequence
            )

    def _timestamp(self) -> int:
        timestamp = self._clock_ms() - self._epoch_ms
        if timestamp < 0:
            raise ValueError("The current time is before the Snowflake epoch")
        if timestamp < self._last_timestamp:
            raise ClockMovedBackwardsError(
                "Clock moved backwards; refusing to generate a duplicate ID"
            )
        if timestamp >= 1 << TIMESTAMP_BITS:
            raise OverflowError("The Snowflake timestamp exceeds 41 bits")
        return timestamp
