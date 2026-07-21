"""Bezier curves over :class:`~termsim.math.vector2.Vector2`.

Quadratic and cubic curves used for motion paths, camera moves, and custom
animation easing curves. Each curve can be sampled by parameter ``t in [0, 1]``,
gives its tangent, and estimates arc length by subdivision.
"""

from __future__ import annotations

from dataclasses import dataclass

from .interpolation import clamp01
from .vector2 import Vector2

#: Default number of segments used when estimating arc length.
_DEFAULT_LENGTH_SAMPLES = 32


@dataclass(slots=True)
class QuadraticBezier:
    """A quadratic Bezier curve with one control point."""

    p0: Vector2
    p1: Vector2
    p2: Vector2

    def at(self, t: float) -> Vector2:
        """Point on the curve at ``t`` (clamped to ``[0, 1]``)."""
        t = clamp01(t)
        u = 1.0 - t
        a = u * u
        b = 2.0 * u * t
        c = t * t
        return Vector2(
            a * self.p0.x + b * self.p1.x + c * self.p2.x,
            a * self.p0.y + b * self.p1.y + c * self.p2.y,
        )

    def tangent(self, t: float) -> Vector2:
        """Unnormalized derivative (velocity direction) at ``t``."""
        t = clamp01(t)
        u = 1.0 - t
        return (self.p1 - self.p0) * (2.0 * u) + (self.p2 - self.p1) * (2.0 * t)

    def length(self, samples: int = _DEFAULT_LENGTH_SAMPLES) -> float:
        """Estimate arc length by polyline subdivision."""
        return _polyline_length(self.at, samples)


@dataclass(slots=True)
class CubicBezier:
    """A cubic Bezier curve with two control points."""

    p0: Vector2
    p1: Vector2
    p2: Vector2
    p3: Vector2

    def at(self, t: float) -> Vector2:
        """Point on the curve at ``t`` (clamped to ``[0, 1]``)."""
        t = clamp01(t)
        u = 1.0 - t
        uu = u * u
        tt = t * t
        a = uu * u
        b = 3.0 * uu * t
        c = 3.0 * u * tt
        d = tt * t
        return Vector2(
            a * self.p0.x + b * self.p1.x + c * self.p2.x + d * self.p3.x,
            a * self.p0.y + b * self.p1.y + c * self.p2.y + d * self.p3.y,
        )

    def tangent(self, t: float) -> Vector2:
        """Unnormalized derivative (velocity direction) at ``t``."""
        t = clamp01(t)
        u = 1.0 - t
        return (
            (self.p1 - self.p0) * (3.0 * u * u)
            + (self.p2 - self.p1) * (6.0 * u * t)
            + (self.p3 - self.p2) * (3.0 * t * t)
        )

    def length(self, samples: int = _DEFAULT_LENGTH_SAMPLES) -> float:
        """Estimate arc length by polyline subdivision."""
        return _polyline_length(self.at, samples)


def _polyline_length(sample, segments: int) -> float:  # type: ignore[no-untyped-def]
    """Sum the lengths of ``segments`` chords approximating a curve."""
    segments = max(1, segments)
    previous = sample(0.0)
    total = 0.0
    for i in range(1, segments + 1):
        current = sample(i / segments)
        total += current.distance_to(previous)
        previous = current
    return total


__all__ = ["CubicBezier", "QuadraticBezier"]
