"""A generic object pool for allocation reuse.

Short-lived objects (particles, contacts) churn the allocator and the garbage
collector. A pool recycles instances instead: :meth:`acquire` hands back a free
object (constructing one only when the pool is empty), and :meth:`release`
returns it for reuse after an optional reset.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Generic, TypeVar

T = TypeVar("T")


class ObjectPool(Generic[T]):
    """Recycles instances produced by ``factory`` to avoid churn."""

    __slots__ = ("_created", "_factory", "_free", "_reset")

    def __init__(
        self,
        factory: Callable[[], T],
        reset: Callable[[T], None] | None = None,
        prefill: int = 0,
    ) -> None:
        self._factory = factory
        self._reset = reset
        self._free: list[T] = []
        self._created = 0
        for _ in range(prefill):
            self._free.append(self._make())

    def _make(self) -> T:
        self._created += 1
        return self._factory()

    def acquire(self) -> T:
        """Return a free object, constructing a new one if none are available."""
        if self._free:
            return self._free.pop()
        return self._make()

    def release(self, obj: T) -> None:
        """Return ``obj`` to the pool, resetting it first if a reset was given."""
        if self._reset is not None:
            self._reset(obj)
        self._free.append(obj)

    @property
    def available(self) -> int:
        """Number of objects currently idle in the pool."""
        return len(self._free)

    @property
    def created(self) -> int:
        """Total objects ever constructed by this pool (a churn metric)."""
        return self._created


__all__ = ["ObjectPool"]
