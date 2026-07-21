"""2D affine transform matrix (``Matrix3``).

A 2D engine needs affine transforms (translate / rotate / scale / shear), which
fit in a 3x3 matrix whose bottom row is always ``[0, 0, 1]``. We therefore store
only the six meaningful components, which is both faster and clearer than a full
3x3. Full 4x4 / quaternion math is deliberately out of scope (the spec lists
quaternions as optional).

Layout::

    | a  c  tx |
    | b  d  ty |
    | 0  0  1  |

Matrices are **immutable**: every operation returns a new matrix. They are
rebuilt rather than mutated, so immutability costs nothing in the hot path and
removes a class of aliasing bugs.
"""

from __future__ import annotations

import math

from .constants import EPSILON
from .vector2 import Vector2


class Matrix3:
    """An immutable 2D affine transform."""

    __slots__ = ("a", "b", "c", "d", "tx", "ty")

    def __init__(
        self,
        a: float = 1.0,
        b: float = 0.0,
        c: float = 0.0,
        d: float = 1.0,
        tx: float = 0.0,
        ty: float = 0.0,
    ) -> None:
        self.a = a
        self.b = b
        self.c = c
        self.d = d
        self.tx = tx
        self.ty = ty

    # -- constructors -------------------------------------------------------

    @classmethod
    def identity(cls) -> Matrix3:
        """The identity transform."""
        return cls()

    @classmethod
    def translation(cls, tx: float, ty: float) -> Matrix3:
        """Pure translation by ``(tx, ty)``."""
        return cls(1.0, 0.0, 0.0, 1.0, tx, ty)

    @classmethod
    def scaling(cls, sx: float, sy: float) -> Matrix3:
        """Pure scaling by ``(sx, sy)``."""
        return cls(sx, 0.0, 0.0, sy, 0.0, 0.0)

    @classmethod
    def rotation(cls, radians: float) -> Matrix3:
        """Pure rotation (CCW) by ``radians``."""
        cos_a = math.cos(radians)
        sin_a = math.sin(radians)
        return cls(cos_a, sin_a, -sin_a, cos_a, 0.0, 0.0)

    @classmethod
    def from_trs(
        cls,
        position: Vector2,
        radians: float,
        scale: Vector2,
    ) -> Matrix3:
        """Compose translate * rotate * scale (applied scale-first to a point)."""
        cos_a = math.cos(radians)
        sin_a = math.sin(radians)
        return cls(
            a=cos_a * scale.x,
            b=sin_a * scale.x,
            c=-sin_a * scale.y,
            d=cos_a * scale.y,
            tx=position.x,
            ty=position.y,
        )

    # -- operations ---------------------------------------------------------

    def __repr__(self) -> str:
        return (
            f"Matrix3(a={self.a!r}, b={self.b!r}, c={self.c!r}, "
            f"d={self.d!r}, tx={self.tx!r}, ty={self.ty!r})"
        )

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Matrix3):
            return NotImplemented
        return (
            self.a == other.a
            and self.b == other.b
            and self.c == other.c
            and self.d == other.d
            and self.tx == other.tx
            and self.ty == other.ty
        )

    __hash__ = None  # type: ignore[assignment]

    def multiply(self, other: Matrix3) -> Matrix3:
        """Return ``self @ other`` (apply ``other`` first, then ``self``)."""
        return Matrix3(
            a=self.a * other.a + self.c * other.b,
            b=self.b * other.a + self.d * other.b,
            c=self.a * other.c + self.c * other.d,
            d=self.b * other.c + self.d * other.d,
            tx=self.a * other.tx + self.c * other.ty + self.tx,
            ty=self.b * other.tx + self.d * other.ty + self.ty,
        )

    def __matmul__(self, other: Matrix3) -> Matrix3:
        return self.multiply(other)

    def transform_point(self, point: Vector2) -> Vector2:
        """Apply the full affine transform (including translation) to a point."""
        return Vector2(
            self.a * point.x + self.c * point.y + self.tx,
            self.b * point.x + self.d * point.y + self.ty,
        )

    def transform_vector(self, vector: Vector2) -> Vector2:
        """Apply the linear part only (ignores translation) to a direction."""
        return Vector2(
            self.a * vector.x + self.c * vector.y,
            self.b * vector.x + self.d * vector.y,
        )

    def determinant(self) -> float:
        """Determinant of the linear (2x2) part."""
        return self.a * self.d - self.b * self.c

    def inverse(self) -> Matrix3:
        """Return the inverse transform.

        Raises:
            ValueError: if the matrix is singular (non-invertible).
        """
        det = self.determinant()
        if abs(det) < EPSILON:
            raise ValueError("Matrix3 is singular and cannot be inverted")
        inv_det = 1.0 / det
        ia = self.d * inv_det
        ib = -self.b * inv_det
        ic = -self.c * inv_det
        id_ = self.a * inv_det
        return Matrix3(
            a=ia,
            b=ib,
            c=ic,
            d=id_,
            tx=-(ia * self.tx + ic * self.ty),
            ty=-(ib * self.tx + id_ * self.ty),
        )

    def is_close(self, other: Matrix3, tol: float = EPSILON) -> bool:
        """True if every component matches ``other`` within ``tol``."""
        return (
            abs(self.a - other.a) < tol
            and abs(self.b - other.b) < tol
            and abs(self.c - other.c) < tol
            and abs(self.d - other.d) < tol
            and abs(self.tx - other.tx) < tol
            and abs(self.ty - other.ty) < tol
        )


__all__ = ["Matrix3"]
