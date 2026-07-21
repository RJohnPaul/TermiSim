"""Collider components and collision filtering.

A collider is a shape attached to an entity (via its :class:`Transform`). Two
colliders only interact when their layer/mask bitmasks agree, which lets games
put, say, "player", "enemy", and "scenery" on separate layers cheaply.

A *sensor* collider reports overlaps (as trigger events) without producing a
physical response — useful for pickups, hit zones, and region triggers.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from termsim.math import AABB, Transform, Vector2

#: Default layer (bit 0) and a mask that collides with everything.
DEFAULT_LAYER = 0x0001
ALL_LAYERS = 0xFFFFFFFF


def layers_interact(a: ColliderBase, b: ColliderBase) -> bool:
    """True if two colliders are allowed to interact by their layer masks."""
    return bool(a.layer & b.mask) and bool(b.layer & a.mask)


@dataclass(slots=True)
class ColliderBase:
    """Fields shared by every collider (offset from the entity origin + filters)."""

    offset: Vector2 = field(default_factory=Vector2.zero)
    layer: int = DEFAULT_LAYER
    mask: int = ALL_LAYERS
    is_sensor: bool = False

    def center(self, transform: Transform) -> Vector2:
        """World-space center of the collider for a given transform."""
        return transform.position + self.offset


@dataclass(slots=True)
class CircleCollider(ColliderBase):
    """A circle of ``radius`` centered at the entity position plus ``offset``."""

    radius: float = 0.5

    def aabb(self, transform: Transform) -> AABB:
        """World-space axis-aligned bounds."""
        c = self.center(transform)
        r = Vector2(self.radius, self.radius)
        return AABB(c - r, c + r)


@dataclass(slots=True)
class BoxCollider(ColliderBase):
    """An axis-aligned box with the given ``half_extents`` (rotation ignored)."""

    half_extents: Vector2 = field(default_factory=lambda: Vector2(0.5, 0.5))

    def aabb(self, transform: Transform) -> AABB:
        """World-space axis-aligned bounds."""
        c = self.center(transform)
        return AABB(c - self.half_extents, c + self.half_extents)


__all__ = [
    "ALL_LAYERS",
    "DEFAULT_LAYER",
    "BoxCollider",
    "CircleCollider",
    "ColliderBase",
    "layers_interact",
]
