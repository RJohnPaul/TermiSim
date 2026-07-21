"""Uniform spatial hash for broad-phase collision culling.

A naive all-pairs check is O(n^2); this buckets each item's AABB into a uniform
grid and only proposes pairs that share a bucket, which is close to O(n) for
evenly distributed scenes. Candidate pairs are returned in a deterministic
(sorted) order so the downstream solver stays reproducible.

The hash is generic over an integer id type (``SpatialHash[Entity]`` in physics),
so this module stays in the foundation layer with no dependency on the ECS.
"""

from __future__ import annotations

import math
from typing import Generic, TypeVar

from termsim.math import AABB

ID = TypeVar("ID", bound=int)


class SpatialHash(Generic[ID]):
    """Buckets AABBs into a uniform grid and proposes overlapping pairs."""

    __slots__ = ("_buckets", "cell_size")

    def __init__(self, cell_size: float = 8.0) -> None:
        if cell_size <= 0.0:
            raise ValueError("cell_size must be positive")
        self.cell_size = cell_size
        self._buckets: dict[tuple[int, int], list[ID]] = {}

    def clear(self) -> None:
        """Drop all inserted items."""
        self._buckets.clear()

    def _cell_range(self, box: AABB) -> tuple[int, int, int, int]:
        inv = 1.0 / self.cell_size
        return (
            math.floor(box.min.x * inv),
            math.floor(box.min.y * inv),
            math.floor(box.max.x * inv),
            math.floor(box.max.y * inv),
        )

    def insert(self, item: ID, box: AABB) -> None:
        """Register ``item`` under every grid cell its ``box`` touches."""
        x0, y0, x1, y1 = self._cell_range(box)
        for cx in range(x0, x1 + 1):
            for cy in range(y0, y1 + 1):
                self._buckets.setdefault((cx, cy), []).append(item)

    def candidate_pairs(self) -> list[tuple[ID, ID]]:
        """Return unique ``(a, b)`` pairs (a < b) that share at least one cell."""
        pairs: set[tuple[ID, ID]] = set()
        for occupants in self._buckets.values():
            count = len(occupants)
            if count < 2:
                continue
            for i in range(count):
                for j in range(i + 1, count):
                    a, b = occupants[i], occupants[j]
                    if a == b:
                        continue
                    pairs.add((a, b) if a < b else (b, a))
        return sorted(pairs)


__all__ = ["SpatialHash"]
