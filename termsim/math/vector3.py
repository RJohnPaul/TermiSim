"""3D vector.

Same conventions as :class:`~termsim.math.vector2.Vector2`: mutable, slotted,
functional operators return new instances, in-place helpers (suffixed ``_``)
mutate. Used where a third axis matters (lighting, depth ordering, future 3D).
"""

from __future__ import annotations

import math
from typing import Self

from .constants import EPSILON


class Vector3:
    """A mutable 3-component vector of floats."""

    __slots__ = ("x", "y", "z")

    def __init__(self, x: float = 0.0, y: float = 0.0, z: float = 0.0) -> None:
        self.x = float(x)
        self.y = float(y)
        self.z = float(z)

    @classmethod
    def zero(cls) -> Vector3:
        """Return a fresh ``(0, 0, 0)`` vector."""
        return cls(0.0, 0.0, 0.0)

    @classmethod
    def one(cls) -> Vector3:
        """Return a fresh ``(1, 1, 1)`` vector."""
        return cls(1.0, 1.0, 1.0)

    def copy(self) -> Vector3:
        """Return an independent copy."""
        return Vector3(self.x, self.y, self.z)

    def __repr__(self) -> str:
        return f"Vector3({self.x!r}, {self.y!r}, {self.z!r})"

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Vector3):
            return NotImplemented
        return self.x == other.x and self.y == other.y and self.z == other.z

    __hash__ = None  # type: ignore[assignment]

    def __len__(self) -> int:
        return 3

    def __iter__(self):  # type: ignore[no-untyped-def]
        yield self.x
        yield self.y
        yield self.z

    def __getitem__(self, index: int) -> float:
        return (self.x, self.y, self.z)[index]

    def __add__(self, other: Vector3) -> Vector3:
        return Vector3(self.x + other.x, self.y + other.y, self.z + other.z)

    def __sub__(self, other: Vector3) -> Vector3:
        return Vector3(self.x - other.x, self.y - other.y, self.z - other.z)

    def __mul__(self, scalar: float) -> Vector3:
        return Vector3(self.x * scalar, self.y * scalar, self.z * scalar)

    def __rmul__(self, scalar: float) -> Vector3:
        return Vector3(self.x * scalar, self.y * scalar, self.z * scalar)

    def __truediv__(self, scalar: float) -> Vector3:
        return Vector3(self.x / scalar, self.y / scalar, self.z / scalar)

    def __neg__(self) -> Vector3:
        return Vector3(-self.x, -self.y, -self.z)

    def __iadd__(self, other: Vector3) -> Self:
        self.x += other.x
        self.y += other.y
        self.z += other.z
        return self

    def __isub__(self, other: Vector3) -> Self:
        self.x -= other.x
        self.y -= other.y
        self.z -= other.z
        return self

    def add_scaled_(self, other: Vector3, scale: float) -> Self:
        """In place ``self += other * scale`` (fused, no allocation)."""
        self.x += other.x * scale
        self.y += other.y * scale
        self.z += other.z * scale
        return self

    def dot(self, other: Vector3) -> float:
        """Dot product."""
        return self.x * other.x + self.y * other.y + self.z * other.z

    def cross(self, other: Vector3) -> Vector3:
        """3D cross product (a new vector orthogonal to both)."""
        return Vector3(
            self.y * other.z - self.z * other.y,
            self.z * other.x - self.x * other.z,
            self.x * other.y - self.y * other.x,
        )

    def length_squared(self) -> float:
        """Squared magnitude."""
        return self.x * self.x + self.y * self.y + self.z * self.z

    def length(self) -> float:
        """Euclidean magnitude."""
        return math.sqrt(self.length_squared())

    def distance_to(self, other: Vector3) -> float:
        """Euclidean distance to ``other``."""
        return math.dist((self.x, self.y, self.z), (other.x, other.y, other.z))

    def normalized(self) -> Vector3:
        """Return a unit vector; a zero vector returns ``(0, 0, 0)``."""
        length = self.length()
        if length < EPSILON:
            return Vector3(0.0, 0.0, 0.0)
        inv = 1.0 / length
        return Vector3(self.x * inv, self.y * inv, self.z * inv)

    def lerp(self, other: Vector3, t: float) -> Vector3:
        """Linear interpolation toward ``other`` by ``t``."""
        return Vector3(
            self.x + (other.x - self.x) * t,
            self.y + (other.y - self.y) * t,
            self.z + (other.z - self.z) * t,
        )

    def is_close(self, other: Vector3, tol: float = EPSILON) -> bool:
        """True if ``other`` is within ``tol`` componentwise."""
        return (
            abs(self.x - other.x) < tol
            and abs(self.y - other.y) < tol
            and abs(self.z - other.z) < tol
        )

    def as_tuple(self) -> tuple[float, float, float]:
        """Return ``(x, y, z)`` as a plain tuple."""
        return (self.x, self.y, self.z)


__all__ = ["Vector3"]
