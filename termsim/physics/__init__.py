"""Rigid-body physics subsystem (Layer 3).

A simulation subsystem among peers. Operates purely on ECS components
(:class:`~termsim.math.Transform` for position, :class:`RigidBody` for dynamics,
colliders from :mod:`termsim.collisions`); it does not draw and does not depend
on other subsystems.

    world.spawn(Transform(position=Vector2(0, 0)), RigidBody.dynamic(), CircleCollider(radius=1))
    world.systems.add(PhysicsSystem(PhysicsConfig(gravity=Vector2(0, 30))))
"""

from __future__ import annotations

from .body import BodyKind, RigidBody
from .config import PhysicsConfig
from .solver import correct_position, resolve_velocity
from .system import PhysicsSystem

__all__ = [
    "BodyKind",
    "PhysicsConfig",
    "PhysicsSystem",
    "RigidBody",
    "correct_position",
    "resolve_velocity",
]
