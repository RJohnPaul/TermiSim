"""Translation/rotation/scale convenience over :class:`Matrix3`.

``Transform`` is the human-friendly representation (position, rotation, scale)
that the scene graph and camera build on; :meth:`to_matrix` lowers it to the
affine matrix used by rendering and queries.

It is kept deliberately free of caching: caching world matrices is the scene
graph's job (it knows the parent/child dirtiness), and baking a stale-prone cache
into the leaf value-type would be a correctness hazard.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .matrix import Matrix3
from .vector2 import Vector2


@dataclass(slots=True)
class Transform:
    """A 2D transform expressed as position, rotation (radians), and scale."""

    position: Vector2 = field(default_factory=Vector2.zero)
    rotation: float = 0.0
    scale: Vector2 = field(default_factory=Vector2.one)

    def to_matrix(self) -> Matrix3:
        """Build the affine matrix for this transform (T * R * S)."""
        return Matrix3.from_trs(self.position, self.rotation, self.scale)

    def transform_point(self, point: Vector2) -> Vector2:
        """Map a local-space point into the space this transform describes."""
        return self.to_matrix().transform_point(point)

    def inverse_transform_point(self, point: Vector2) -> Vector2:
        """Map a point from the transform's space back into local space."""
        return self.to_matrix().inverse().transform_point(point)

    def translated(self, offset: Vector2) -> Transform:
        """Return a copy moved by ``offset``."""
        return Transform(self.position + offset, self.rotation, self.scale.copy())

    def rotated(self, delta_radians: float) -> Transform:
        """Return a copy rotated by ``delta_radians``."""
        return Transform(
            self.position.copy(), self.rotation + delta_radians, self.scale.copy()
        )

    def copy(self) -> Transform:
        """Return an independent copy (vectors are copied too)."""
        return Transform(self.position.copy(), self.rotation, self.scale.copy())


__all__ = ["Transform"]
