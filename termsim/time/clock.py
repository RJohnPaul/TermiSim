"""Clocks.

Time is injected, never read from a global, so the fixed-timestep loop is
deterministic and testable: production uses :class:`RealClock`, tests use
:class:`ManualClock` and advance time by hand.
"""

from __future__ import annotations

import time
from typing import Protocol, runtime_checkable


@runtime_checkable
class Clock(Protocol):
    """Anything that can report a monotonically increasing time in seconds."""

    def now(self) -> float: ...


class RealClock:
    """A wall-clock based on :func:`time.perf_counter` (monotonic)."""

    __slots__ = ()

    def now(self) -> float:
        return time.perf_counter()


class ManualClock:
    """A clock you advance by hand — the basis of deterministic tests."""

    __slots__ = ("_now",)

    def __init__(self, start: float = 0.0) -> None:
        self._now = start

    def now(self) -> float:
        return self._now

    def advance(self, seconds: float) -> float:
        """Move the clock forward by ``seconds`` and return the new time."""
        if seconds < 0.0:
            raise ValueError("cannot advance time backwards")
        self._now += seconds
        return self._now


__all__ = ["Clock", "ManualClock", "RealClock"]
