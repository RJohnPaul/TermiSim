"""Built-in event types.

Events are immutable dataclasses. The bus keys handlers by exact event type, so
adding a new event is just defining a new dataclass — no registration. Entity
references are plain ``int`` ids so this module stays independent of the ECS
(both live in Layer 2 and must not import each other).
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class KeyEvent:
    """A keyboard key was pressed (or released when ``pressed`` is False)."""

    key: str
    pressed: bool = True


@dataclass(frozen=True, slots=True)
class MouseEvent:
    """A mouse action at cell coordinates ``(x, y)``."""

    x: int
    y: int
    button: int = 0
    pressed: bool = True


@dataclass(frozen=True, slots=True)
class ResizeEvent:
    """The terminal viewport changed size."""

    width: int
    height: int


@dataclass(frozen=True, slots=True)
class CollisionEvent:
    """Two entities began overlapping (entity ids, not objects)."""

    a: int
    b: int


@dataclass(frozen=True, slots=True)
class TriggerEvent:
    """A sensor/trigger collider was entered by another entity."""

    trigger: int
    other: int


@dataclass(frozen=True, slots=True)
class TimerEvent:
    """A named timer elapsed."""

    name: str
    elapsed: float


@dataclass(frozen=True, slots=True)
class TickEvent:
    """One fixed simulation step completed."""

    dt: float


__all__ = [
    "CollisionEvent",
    "KeyEvent",
    "MouseEvent",
    "ResizeEvent",
    "TickEvent",
    "TimerEvent",
    "TriggerEvent",
]
