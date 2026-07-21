"""Damped harmonic spring integrators.

These power "springy" motion (the Framer Motion feel): values chase a target
under stiffness and damping rather than along a fixed-duration tween. Used by the
animation engine, physics-aware UI, and camera smoothing.

Integration uses semi-implicit (symplectic) Euler with internal substepping, so
behavior stays stable even when the caller's ``dt`` is large relative to the
spring's stiffness.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from .constants import EPSILON
from .vector2 import Vector2

#: Largest integration substep; larger caller ``dt`` is split into substeps.
_MAX_SUBSTEP = 1.0 / 240.0


def critical_damping(stiffness: float, mass: float = 1.0) -> float:
    """Damping coefficient for critical damping (fastest non-overshooting)."""
    return 2.0 * math.sqrt(stiffness * mass)


@dataclass(slots=True)
class Spring:
    """A scalar damped spring chasing :attr:`target`."""

    stiffness: float = 170.0
    damping: float = 26.0
    mass: float = 1.0
    value: float = 0.0
    velocity: float = 0.0
    target: float = 0.0

    def update(self, dt: float) -> float:
        """Advance the spring by ``dt`` seconds; return the new :attr:`value`."""
        if dt <= 0.0:
            return self.value
        steps = max(1, math.ceil(dt / _MAX_SUBSTEP))
        h = dt / steps
        inv_mass = 1.0 / self.mass
        for _ in range(steps):
            force = -self.stiffness * (self.value - self.target)
            force -= self.damping * self.velocity
            self.velocity += force * inv_mass * h
            self.value += self.velocity * h
        return self.value

    def at_rest(self, tol: float = EPSILON) -> bool:
        """True once the spring has settled near its target and stopped."""
        return abs(self.value - self.target) < tol and abs(self.velocity) < tol

    def snap_to(self, value: float) -> None:
        """Jump to ``value`` and clear velocity (no animation)."""
        self.value = value
        self.velocity = 0.0


@dataclass(slots=True)
class Vector2Spring:
    """A 2D spring: two :class:`Spring`s sharing stiffness/damping/mass."""

    stiffness: float = 170.0
    damping: float = 26.0
    mass: float = 1.0
    value: Vector2 = field(default_factory=Vector2.zero)
    velocity: Vector2 = field(default_factory=Vector2.zero)
    target: Vector2 = field(default_factory=Vector2.zero)

    def update(self, dt: float) -> Vector2:
        """Advance both axes by ``dt``; return the new :attr:`value`."""
        if dt <= 0.0:
            return self.value
        steps = max(1, math.ceil(dt / _MAX_SUBSTEP))
        h = dt / steps
        inv_mass = 1.0 / self.mass
        for _ in range(steps):
            fx = -self.stiffness * (self.value.x - self.target.x)
            fx -= self.damping * self.velocity.x
            fy = -self.stiffness * (self.value.y - self.target.y)
            fy -= self.damping * self.velocity.y
            self.velocity.x += fx * inv_mass * h
            self.velocity.y += fy * inv_mass * h
            self.value.x += self.velocity.x * h
            self.value.y += self.velocity.y * h
        return self.value

    def at_rest(self, tol: float = EPSILON) -> bool:
        """True once both axes have settled near the target and stopped."""
        return (
            self.value.distance_to(self.target) < tol and self.velocity.length() < tol
        )


__all__ = ["Spring", "Vector2Spring", "critical_damping"]
