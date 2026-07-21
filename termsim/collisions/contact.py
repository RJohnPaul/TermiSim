"""The contact manifold produced by narrow-phase detection."""

from __future__ import annotations

from dataclasses import dataclass

from termsim.ecs import Entity
from termsim.math import Vector2


@dataclass(slots=True)
class Contact:
    """A single collision between two entities.

    Attributes:
        a, b: The colliding entities.
        normal: Unit vector pointing from ``a`` toward ``b``.
        penetration: Overlap depth along the normal (always >= 0).
        sensor: True if either collider is a sensor (no physical response).
    """

    a: Entity
    b: Entity
    normal: Vector2
    penetration: float
    sensor: bool = False


__all__ = ["Contact"]
