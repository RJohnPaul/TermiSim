"""Systems and the scheduler that runs them.

A system is any callable ``(world, dt) -> None`` *or* an object with a matching
``update`` method. The :class:`Scheduler` runs registered systems in a declared,
stable order every step — order is part of the determinism contract, so it is
never reordered implicitly.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from .world import World

#: A bare system function.
SystemFn = Callable[["World", float], None]


@runtime_checkable
class System(Protocol):
    """An object-style system with an ``update`` method."""

    def update(self, world: World, dt: float) -> None: ...


def _as_fn(system: SystemFn | System) -> SystemFn:
    """Normalize a system (object or function) to a plain callable."""
    update = getattr(system, "update", None)
    if callable(update):
        return update  # type: ignore[no-any-return]
    if callable(system):
        return system
    raise TypeError("system must be callable or have an update(world, dt) method")


class Scheduler:
    """Runs an ordered list of systems each simulation step."""

    __slots__ = ("_systems",)

    def __init__(self) -> None:
        self._systems: list[tuple[str, SystemFn]] = []

    def add(self, system: SystemFn | System, *, name: str | None = None) -> None:
        """Append a system to the end of the run order."""
        fn = _as_fn(system)
        if name is not None:
            label = name
        else:
            label = str(getattr(system, "__name__", type(system).__name__))
        self._systems.append((label, fn))

    def names(self) -> list[str]:
        """Return the system names in execution order."""
        return [name for name, _ in self._systems]

    def update(self, world: World, dt: float) -> None:
        """Run every system once, in order."""
        for _, fn in self._systems:
            fn(world, dt)

    def __len__(self) -> int:
        return len(self._systems)


__all__ = ["Scheduler", "System", "SystemFn"]
