"""The ``Visual`` component: how an entity should be drawn.

A small, renderer-agnostic description (shape + size + color) that the built-in
render bridge turns into canvas draw calls. Subsystems that want richer drawing
can ignore this and draw to the canvas directly.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto

from termsim.renderer import Color


class VisualKind(Enum):
    """The shape a :class:`Visual` draws."""

    CIRCLE = auto()
    BOX = auto()
    POINT = auto()


@dataclass(slots=True)
class Visual:
    """A drawable description attached to an entity (sized in world units)."""

    kind: VisualKind = VisualKind.CIRCLE
    radius: float = 0.5
    size: tuple[float, float] = (1.0, 1.0)
    color: Color | None = None
    filled: bool = True


__all__ = ["Visual", "VisualKind"]
