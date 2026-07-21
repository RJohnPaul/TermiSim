"""Axis-aligned bounding box.

Used everywhere coarse spatial reasoning is needed: broad-phase collision
culling, dirty-rectangle rendering, quadtree bucketing, and viewport clipping.
Represented by its ``min`` and ``max`` corners.
"""

from __future__ import annotations

from collections.abc import Iterable

from .vector2 import Vector2


class AABB:
    """An axis-aligned bounding box defined by min/max corners."""

    __slots__ = ("max", "min")

    def __init__(self, minimum: Vector2, maximum: Vector2) -> None:
        self.min = minimum
        self.max = maximum

    @classmethod
    def from_center_size(cls, center: Vector2, size: Vector2) -> AABB:
        """Build from a center point and full ``(width, height)`` size."""
        half = size * 0.5
        return cls(center - half, center + half)

    @classmethod
    def from_points(cls, points: Iterable[Vector2]) -> AABB:
        """Build the tightest box enclosing all ``points``.

        Raises:
            ValueError: if ``points`` is empty.
        """
        iterator = iter(points)
        try:
            first = next(iterator)
        except StopIteration:
            raise ValueError("from_points requires at least one point") from None
        min_x = max_x = first.x
        min_y = max_y = first.y
        for p in iterator:
            min_x = min(min_x, p.x)
            min_y = min(min_y, p.y)
            max_x = max(max_x, p.x)
            max_y = max(max_y, p.y)
        return cls(Vector2(min_x, min_y), Vector2(max_x, max_y))

    def __repr__(self) -> str:
        return f"AABB(min={self.min!r}, max={self.max!r})"

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, AABB):
            return NotImplemented
        return self.min == other.min and self.max == other.max

    __hash__ = None  # type: ignore[assignment]

    @property
    def width(self) -> float:
        """Extent along x."""
        return self.max.x - self.min.x

    @property
    def height(self) -> float:
        """Extent along y."""
        return self.max.y - self.min.y

    def center(self) -> Vector2:
        """Center point."""
        return Vector2(
            (self.min.x + self.max.x) * 0.5,
            (self.min.y + self.max.y) * 0.5,
        )

    def size(self) -> Vector2:
        """Full ``(width, height)`` size."""
        return Vector2(self.width, self.height)

    def area(self) -> float:
        """Area of the box."""
        return self.width * self.height

    def contains_point(self, point: Vector2) -> bool:
        """True if ``point`` lies within the box (inclusive)."""
        return (
            self.min.x <= point.x <= self.max.x and self.min.y <= point.y <= self.max.y
        )

    def intersects(self, other: AABB) -> bool:
        """True if this box overlaps ``other`` (touching edges count)."""
        return (
            self.min.x <= other.max.x
            and self.max.x >= other.min.x
            and self.min.y <= other.max.y
            and self.max.y >= other.min.y
        )

    def merged(self, other: AABB) -> AABB:
        """Return the smallest box containing both this box and ``other``."""
        return AABB(
            Vector2(min(self.min.x, other.min.x), min(self.min.y, other.min.y)),
            Vector2(max(self.max.x, other.max.x), max(self.max.y, other.max.y)),
        )

    def expanded(self, margin: float) -> AABB:
        """Return a copy grown by ``margin`` on every side."""
        delta = Vector2(margin, margin)
        return AABB(self.min - delta, self.max + delta)

    def translated(self, offset: Vector2) -> AABB:
        """Return a copy shifted by ``offset``."""
        return AABB(self.min + offset, self.max + offset)


__all__ = ["AABB"]
