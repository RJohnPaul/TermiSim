"""Deterministic pseudo-random number generator.

Determinism is a core promise of the engine, so nothing may use Python's global
``random`` module (which is process-global, hidden state). Instead each ``World``
owns an :class:`Rng`. The generator is splitmix64 — tiny, fast, well-distributed,
and identical across platforms and Python versions for a given seed.

The state is a single 64-bit integer, so a simulation can be snapshotted and
restored exactly via :attr:`state`.
"""

from __future__ import annotations

import math

from .constants import TAU
from .vector2 import Vector2

_MASK64 = (1 << 64) - 1
_GOLDEN_GAMMA = 0x9E3779B97F4A7C15
_MIX_A = 0xBF58476D1CE4E5B9
_MIX_B = 0x94D049BB133111EB
#: 2**-53, used to turn 53 random bits into a float in ``[0, 1)``.
_INV_2_53 = 1.0 / (1 << 53)


class Rng:
    """A seedable, snapshot-able splitmix64 generator (no global state)."""

    __slots__ = ("_state",)

    def __init__(self, seed: int = 0) -> None:
        self._state = seed & _MASK64

    @property
    def state(self) -> int:
        """The raw 64-bit state (read for snapshots, assign to restore)."""
        return self._state

    @state.setter
    def state(self, value: int) -> None:
        self._state = value & _MASK64

    def next_u64(self) -> int:
        """Return the next raw unsigned 64-bit integer."""
        self._state = (self._state + _GOLDEN_GAMMA) & _MASK64
        z = self._state
        z = ((z ^ (z >> 30)) * _MIX_A) & _MASK64
        z = ((z ^ (z >> 27)) * _MIX_B) & _MASK64
        return z ^ (z >> 31)

    def random(self) -> float:
        """Return a float in ``[0.0, 1.0)`` with 53 bits of resolution."""
        return (self.next_u64() >> 11) * _INV_2_53

    def uniform(self, low: float, high: float) -> float:
        """Return a float in ``[low, high)``."""
        return low + (high - low) * self.random()

    def randint(self, low: int, high: int) -> int:
        """Return an integer in the inclusive range ``[low, high]``.

        Raises:
            ValueError: if ``high < low``.
        """
        if high < low:
            raise ValueError("randint requires high >= low")
        span = high - low + 1
        return low + int(self.random() * span)

    def chance(self, probability: float) -> bool:
        """Return ``True`` with the given ``probability`` in ``[0, 1]``."""
        return self.random() < probability

    def sign(self) -> float:
        """Return ``-1.0`` or ``+1.0`` with equal probability."""
        return 1.0 if self.next_u64() & 1 else -1.0

    def pick(self, items):  # type: ignore[no-untyped-def]
        """Return a uniformly random element from a non-empty sequence.

        Raises:
            IndexError: if ``items`` is empty.
        """
        if not items:
            raise IndexError("cannot pick from an empty sequence")
        return items[self.randint(0, len(items) - 1)]

    def unit_vector2(self) -> Vector2:
        """Return a random unit vector with uniform direction."""
        return Vector2.from_angle(self.random() * TAU)

    def in_unit_circle(self) -> Vector2:
        """Return a random point uniformly inside the unit circle."""
        while True:
            x = self.uniform(-1.0, 1.0)
            y = self.uniform(-1.0, 1.0)
            if x * x + y * y <= 1.0:
                return Vector2(x, y)

    def gauss(self, mean: float = 0.0, std_dev: float = 1.0) -> float:
        """Return a normally distributed float (Box-Muller transform)."""
        # ``1 - random()`` keeps the argument to ``log`` strictly positive.
        u1 = 1.0 - self.random()
        u2 = self.random()
        magnitude = math.sqrt(-2.0 * math.log(u1))
        return mean + std_dev * magnitude * math.cos(TAU * u2)

    def fork(self) -> Rng:
        """Return a new independent generator seeded from this one.

        Useful for giving subsystems their own deterministic stream without
        coupling their draw order to the parent's.
        """
        return Rng(self.next_u64())


__all__ = ["Rng"]
