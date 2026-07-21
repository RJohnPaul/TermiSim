"""2D vector — the workhorse type of the engine.

Design decision: ``Vector2`` is **mutable** and uses ``__slots__``. It offers two
styles so call sites can choose:

* **Functional** operators (``+``, ``-``, ``*``, ``/``) return *new* vectors and
  read naturally: ``pos = pos + vel * dt``.
* **In-place** methods (suffixed ``_``, e.g. :meth:`add_scaled_`) mutate ``self``
  and return it, for allocation-free hot loops: ``pos.add_scaled_(vel, dt)``.

Because instances are mutable they are intentionally **unhashable** and must be
:meth:`copy`-ed before sharing. This mirrors ``pygame.math.Vector2`` and is the
right trade-off for an engine whose inner loops dominate its cost.
"""

from __future__ import annotations

import math
from typing import Self

from .constants import EPSILON


class Vector2:
    """A mutable 2-component vector of floats."""

    __slots__ = ("x", "y")

    def __init__(self, x: float = 0.0, y: float = 0.0) -> None:
        self.x = float(x)
        self.y = float(y)

    # -- constructors -------------------------------------------------------

    @classmethod
    def zero(cls) -> Vector2:
        """Return a fresh ``(0, 0)`` vector."""
        return cls(0.0, 0.0)

    @classmethod
    def one(cls) -> Vector2:
        """Return a fresh ``(1, 1)`` vector."""
        return cls(1.0, 1.0)

    @classmethod
    def from_angle(cls, radians: float, length: float = 1.0) -> Vector2:
        """Return a vector of ``length`` pointing at ``radians`` (CCW from +x)."""
        return cls(math.cos(radians) * length, math.sin(radians) * length)

    @classmethod
    def from_tuple(cls, pair: tuple[float, float]) -> Vector2:
        """Build a vector from a ``(x, y)`` tuple."""
        return cls(pair[0], pair[1])

    def copy(self) -> Vector2:
        """Return an independent copy."""
        return Vector2(self.x, self.y)

    # -- dunder protocol ----------------------------------------------------

    def __repr__(self) -> str:
        return f"Vector2({self.x!r}, {self.y!r})"

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Vector2):
            return NotImplemented
        return self.x == other.x and self.y == other.y

    # Mutable value types must not be hashable.
    __hash__ = None  # type: ignore[assignment]

    def __len__(self) -> int:
        return 2

    def __iter__(self):  # type: ignore[no-untyped-def]
        yield self.x
        yield self.y

    def __getitem__(self, index: int) -> float:
        if index == 0:
            return self.x
        if index == 1:
            return self.y
        raise IndexError("Vector2 index out of range")

    # -- arithmetic (return new) -------------------------------------------

    def __add__(self, other: Vector2) -> Vector2:
        return Vector2(self.x + other.x, self.y + other.y)

    def __sub__(self, other: Vector2) -> Vector2:
        return Vector2(self.x - other.x, self.y - other.y)

    def __mul__(self, scalar: float) -> Vector2:
        return Vector2(self.x * scalar, self.y * scalar)

    def __rmul__(self, scalar: float) -> Vector2:
        return Vector2(self.x * scalar, self.y * scalar)

    def __truediv__(self, scalar: float) -> Vector2:
        return Vector2(self.x / scalar, self.y / scalar)

    def __neg__(self) -> Vector2:
        return Vector2(-self.x, -self.y)

    # -- arithmetic (in place) ---------------------------------------------

    def __iadd__(self, other: Vector2) -> Self:
        self.x += other.x
        self.y += other.y
        return self

    def __isub__(self, other: Vector2) -> Self:
        self.x -= other.x
        self.y -= other.y
        return self

    def __imul__(self, scalar: float) -> Self:
        self.x *= scalar
        self.y *= scalar
        return self

    def __itruediv__(self, scalar: float) -> Self:
        self.x /= scalar
        self.y /= scalar
        return self

    def set(self, x: float, y: float) -> Self:
        """Overwrite both components in place; return ``self``."""
        self.x = x
        self.y = y
        return self

    def copy_from(self, other: Vector2) -> Self:
        """Copy ``other``'s components into ``self`` in place."""
        self.x = other.x
        self.y = other.y
        return self

    def add_scaled_(self, other: Vector2, scale: float) -> Self:
        """In place ``self += other * scale`` (fused, no allocation)."""
        self.x += other.x * scale
        self.y += other.y * scale
        return self

    def scale_(self, scalar: float) -> Self:
        """In place ``self *= scalar``."""
        self.x *= scalar
        self.y *= scalar
        return self

    # -- geometry -----------------------------------------------------------

    def dot(self, other: Vector2) -> float:
        """Dot product."""
        return self.x * other.x + self.y * other.y

    def cross(self, other: Vector2) -> float:
        """2D cross product (the z-component of the 3D cross)."""
        return self.x * other.y - self.y * other.x

    def length_squared(self) -> float:
        """Squared magnitude (cheap; avoids the ``sqrt``)."""
        return self.x * self.x + self.y * self.y

    def length(self) -> float:
        """Euclidean magnitude."""
        return math.hypot(self.x, self.y)

    def distance_squared_to(self, other: Vector2) -> float:
        """Squared distance to ``other``."""
        dx = self.x - other.x
        dy = self.y - other.y
        return dx * dx + dy * dy

    def distance_to(self, other: Vector2) -> float:
        """Euclidean distance to ``other``."""
        return math.hypot(self.x - other.x, self.y - other.y)

    def normalized(self) -> Vector2:
        """Return a unit vector; a zero vector returns ``(0, 0)``."""
        length = self.length()
        if length < EPSILON:
            return Vector2(0.0, 0.0)
        inv = 1.0 / length
        return Vector2(self.x * inv, self.y * inv)

    def normalize_(self) -> Self:
        """Normalize in place; a zero vector is left unchanged."""
        length = self.length()
        if length >= EPSILON:
            inv = 1.0 / length
            self.x *= inv
            self.y *= inv
        return self

    def is_normalized(self, tol: float = EPSILON) -> bool:
        """True if the magnitude is 1 within ``tol``."""
        return abs(self.length_squared() - 1.0) < tol

    def clamped_length(self, max_length: float) -> Vector2:
        """Return a copy whose length does not exceed ``max_length``."""
        length_sq = self.length_squared()
        if length_sq <= max_length * max_length:
            return self.copy()
        scale = max_length / math.sqrt(length_sq)
        return Vector2(self.x * scale, self.y * scale)

    def with_length(self, length: float) -> Vector2:
        """Return a copy pointing the same way with the given ``length``."""
        return self.normalized() * length

    def rotated(self, radians: float) -> Vector2:
        """Return a copy rotated CCW by ``radians``."""
        cos_a = math.cos(radians)
        sin_a = math.sin(radians)
        return Vector2(
            self.x * cos_a - self.y * sin_a,
            self.x * sin_a + self.y * cos_a,
        )

    def perpendicular(self) -> Vector2:
        """Return the left perpendicular (90 degrees CCW)."""
        return Vector2(-self.y, self.x)

    def angle(self) -> float:
        """Angle in radians from the +x axis, in ``(-pi, pi]``."""
        return math.atan2(self.y, self.x)

    def angle_to(self, other: Vector2) -> float:
        """Signed angle in radians from ``self`` to ``other``."""
        return math.atan2(self.cross(other), self.dot(other))

    def lerp(self, other: Vector2, t: float) -> Vector2:
        """Linear interpolation toward ``other`` by ``t`` in ``[0, 1]``."""
        return Vector2(
            self.x + (other.x - self.x) * t,
            self.y + (other.y - self.y) * t,
        )

    def reflect(self, normal: Vector2) -> Vector2:
        """Reflect across a surface with unit ``normal``."""
        d = 2.0 * self.dot(normal)
        return Vector2(self.x - d * normal.x, self.y - d * normal.y)

    def project(self, onto: Vector2) -> Vector2:
        """Vector projection of ``self`` onto ``onto``."""
        denom = onto.length_squared()
        if denom < EPSILON:
            return Vector2(0.0, 0.0)
        scale = self.dot(onto) / denom
        return Vector2(onto.x * scale, onto.y * scale)

    def reject(self, onto: Vector2) -> Vector2:
        """Component of ``self`` orthogonal to ``onto``."""
        return self - self.project(onto)

    # -- predicates / conversions ------------------------------------------

    def is_zero(self, tol: float = EPSILON) -> bool:
        """True if both components are within ``tol`` of zero."""
        return abs(self.x) < tol and abs(self.y) < tol

    def is_close(self, other: Vector2, tol: float = EPSILON) -> bool:
        """True if ``other`` is within ``tol`` componentwise."""
        return abs(self.x - other.x) < tol and abs(self.y - other.y) < tol

    def as_tuple(self) -> tuple[float, float]:
        """Return ``(x, y)`` as a plain tuple."""
        return (self.x, self.y)


__all__ = ["Vector2"]
