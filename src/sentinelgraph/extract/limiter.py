"""Deterministic rate limiter and daily call budget tracker for providers."""

from __future__ import annotations

import time
from collections.abc import Callable


class BudgetExceededError(RuntimeError):
    """Raised when the daily provider call budget is exhausted."""


class TokenBucketLimiter:
    """Rate limiter enforcing a maximum requests-per-second rate.

    Accepts injectable `clock` and `sleeper` functions for deterministic unit testing.
    """

    def __init__(
        self,
        rate_per_sec: float,
        clock: Callable[[], float] = time.monotonic,
        sleeper: Callable[[float], None] = time.sleep,
    ) -> None:
        if rate_per_sec <= 0:
            raise ValueError("rate_per_sec must be positive")
        self.min_interval = 1.0 / rate_per_sec
        self._clock = clock
        self._sleeper = sleeper
        self._last_call: float | None = None

    def acquire(self) -> float:
        """Wait if necessary to respect rate_per_sec. Returns sleep duration in seconds."""
        now = self._clock()
        slept = 0.0
        if self._last_call is not None:
            elapsed = now - self._last_call
            if elapsed < self.min_interval:
                slept = self.min_interval - elapsed
                self._sleeper(slept)
                now = self._clock()
        self._last_call = now
        return slept


class DailyBudgetTracker:
    """Tracks provider API calls against a daily cap."""

    def __init__(self, max_calls: int) -> None:
        if max_calls <= 0:
            raise ValueError("max_calls must be positive")
        self.max_calls = max_calls
        self.used = 0

    def consume(self, count: int = 1) -> None:
        """Consume `count` calls from the daily budget or raise BudgetExceededError."""
        if self.used + count > self.max_calls:
            raise BudgetExceededError(
                f"Daily provider call budget exhausted ({self.used}/{self.max_calls})"
            )
        self.used += count
