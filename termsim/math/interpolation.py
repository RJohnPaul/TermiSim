"""Scalar interpolation and range utilities.

These are the *primitives* (clamp, lerp, remap, smoothstep, angle helpers) that
the animation easing library and many subsystems build on. The full easing
catalogue (elastic, bounce, back, ...) lives in ``termsim.animation`` so the math
layer stays free of animation policy.
"""

from __future__ import annotations

import math

from .constants import EPSILON, TAU


def clamp(value: float, minimum: float, maximum: float) -> float:
    """Constrain ``value`` to the inclusive range ``[minimum, maximum]``."""
    if value < minimum:
        return minimum
    if value > maximum:
        return maximum
    return value


def clamp01(value: float) -> float:
    """Constrain ``value`` to ``[0, 1]``."""
    return clamp(value, 0.0, 1.0)


def lerp(a: float, b: float, t: float) -> float:
    """Linear interpolation from ``a`` to ``b`` by ``t`` (``t`` is not clamped)."""
    return a + (b - a) * t


def lerp_clamped(a: float, b: float, t: float) -> float:
    """Linear interpolation with ``t`` clamped to ``[0, 1]``."""
    return a + (b - a) * clamp01(t)


def inverse_lerp(a: float, b: float, value: float) -> float:
    """Return the ``t`` such that ``lerp(a, b, t) == value``; 0 if degenerate."""
    denom = b - a
    if abs(denom) < EPSILON:
        return 0.0
    return (value - a) / denom


def remap(
    value: float,
    in_min: float,
    in_max: float,
    out_min: float,
    out_max: float,
) -> float:
    """Linearly map ``value`` from one range to another."""
    return lerp(out_min, out_max, inverse_lerp(in_min, in_max, value))


def smoothstep(edge0: float, edge1: float, x: float) -> float:
    """Hermite smoothstep: 0 below ``edge0``, 1 above ``edge1``, eased between."""
    t = clamp01(inverse_lerp(edge0, edge1, x))
    return t * t * (3.0 - 2.0 * t)


def smootherstep(edge0: float, edge1: float, x: float) -> float:
    """Ken Perlin's smootherstep (zero 1st and 2nd derivatives at the edges)."""
    t = clamp01(inverse_lerp(edge0, edge1, x))
    return t * t * t * (t * (t * 6.0 - 15.0) + 10.0)


def move_toward(current: float, target: float, max_delta: float) -> float:
    """Step ``current`` toward ``target`` by at most ``max_delta``."""
    if abs(target - current) <= max_delta:
        return target
    return current + math.copysign(max_delta, target - current)


def sign(value: float) -> float:
    """Return -1, 0, or +1 matching the sign of ``value``."""
    if value > 0.0:
        return 1.0
    if value < 0.0:
        return -1.0
    return 0.0


def approx_eq(a: float, b: float, tol: float = EPSILON) -> bool:
    """True if ``a`` and ``b`` are within ``tol``."""
    return abs(a - b) < tol


def wrap(value: float, minimum: float, maximum: float) -> float:
    """Wrap ``value`` into the half-open range ``[minimum, maximum)``."""
    span = maximum - minimum
    if span <= 0.0:
        return minimum
    return minimum + (value - minimum) % span


def ping_pong(value: float, length: float) -> float:
    """Bounce ``value`` back and forth within ``[0, length]``."""
    if length <= 0.0:
        return 0.0
    t = wrap(value, 0.0, 2.0 * length)
    return length - abs(t - length)


def wrap_angle(radians: float) -> float:
    """Wrap an angle into ``(-pi, pi]``."""
    wrapped = (radians + math.pi) % TAU - math.pi
    # ``%`` can yield -pi for exact multiples; normalize to +pi.
    return math.pi if wrapped == -math.pi else wrapped


def lerp_angle(a: float, b: float, t: float) -> float:
    """Interpolate angles along the shortest arc."""
    delta = wrap_angle(b - a)
    return a + delta * t


__all__ = [
    "approx_eq",
    "clamp",
    "clamp01",
    "inverse_lerp",
    "lerp",
    "lerp_angle",
    "lerp_clamped",
    "move_toward",
    "ping_pong",
    "remap",
    "sign",
    "smootherstep",
    "smoothstep",
    "wrap",
    "wrap_angle",
]
